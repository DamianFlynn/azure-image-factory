"""Optional Azure IMDS -> Key Vault -> Tailscale bootstrap; no custom data.

Tokens and auth keys stay in memory or a root-only /run tmpfs file. Only static
status events are output: never exception details, token/key argv/env or URIs.
"""
import json
import os
from pathlib import Path
import re
import ssl
import subprocess
import time
import urllib.parse
import urllib.request

IMDS = 'http://169.254.169.254/metadata/'
SECRET_TAG = 'factory-tailscale-secret-uri'
IDENTITY_TAG = 'factory-tailscale-identity-client-id'
BACKOFF = (0, 5, 10, 20, 40, 60)
EVENTS = frozenset({
    'bootstrap-tags-found', 'no-bootstrap-tags', 'invalid-bootstrap-tags',
    'metadata-unavailable', 'identity-token-unavailable', 'token-obtained',
    'vault-secret-unavailable', 'secret-read', 'invalid-auth-key-format',
    'tailnet-join-failed', 'retry-exhausted', 'joined', 'already-joined',
    'authenticated-state-not-running', 'tailscale-state-unavailable', 'internal-error',
})


def emit(event):
    # Never accept arbitrary messages/exception bodies/metadata strings.
    if event not in EVENTS:
        event = 'internal-error'
    print('factory-tailscale-enroll: ' + event, flush=True)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request_json(url, headers, timeout):
    # IMDS explicitly requires bypassing HTTP proxies. Never forward a bearer
    # token via a redirect; TLS validates the fixed public-cloud vault suffix.
    context = ssl.create_default_context(cafile='/etc/ssl/certs/ca-certificates.crt')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
                                        urllib.request.HTTPSHandler(context=context))
    request = urllib.request.Request(url, headers=headers)
    with opener.open(request, timeout=timeout) as response:
        raw = response.read(1024 * 1024 + 1)
        if len(raw) > 1024 * 1024:
            raise ValueError('Response too large')
        return json.loads(raw)


def settings(compute):
    tags = {entry['name']: entry['value'] for entry in compute.get('tagsList', [])}
    uri, client = tags.get(SECRET_TAG), tags.get(IDENTITY_TAG)
    if uri is None and client is None:
        return None
    if not isinstance(uri, str) or not isinstance(client, str):
        raise ValueError('Incomplete bootstrap tags')
    if not re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}', client):
        raise ValueError('Invalid identity selector')
    value = urllib.parse.urlsplit(uri)
    if (value.scheme != 'https' or value.username or value.password or value.port
            or value.query or value.fragment
            or not re.fullmatch(r'[a-zA-Z0-9-]{3,24}\.vault\.azure\.net', value.hostname or '')
            or not re.fullmatch(r'/secrets/[a-zA-Z0-9-]{1,127}(?:/[0-9a-fA-F]{32})?', value.path)):
        raise ValueError('Invalid public-cloud secret URI')
    name = compute.get('name')
    if not isinstance(name, str) or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,62}', name):
        raise ValueError('Invalid VM hostname')
    return uri, client, name


def enroll(root=Path('/'), fetch=request_json, run=subprocess.run,
           sleep=time.sleep, now=time.monotonic):
    state = root / 'var/lib/factory-tailscale'
    runtime = root / 'run/factory-tailscale'
    key_file = runtime / 'join-key'
    state.mkdir(parents=True, exist_ok=True, mode=0o700)
    state.chmod(0o700)
    result = 'retry-exhausted'
    deadline = now() + 240

    def remaining():
        return max(0.0, deadline - now())

    def get(url, headers):
        if remaining() < 1:
            raise TimeoutError('Bootstrap budget exhausted')
        return fetch(url, headers, min(5, remaining()))

    try:
        for delay in BACKOFF:
            if remaining() <= delay + 1:
                break
            if delay:
                sleep(delay)
            try:
                # Query the daemon BEFORE IMDS, independent of OS-disk markers.
                # Starting/stopped/approval-pending nodes must not be re-enrolled.
                result = 'tailscale-state-unavailable'
                status = run(['tailscale', 'status', '--json'], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=min(5, remaining()), check=False)
                backend = json.loads(status.stdout).get('BackendState')
                if backend == 'Running':
                    result = 'already-joined'
                    return 0
                if backend in ('Starting', 'Stopped', 'NeedsMachineAuth'):
                    result = 'authenticated-state-not-running'
                    return 0
                if backend != 'NeedsLogin':
                    raise ValueError('Daemon state not ready')
                result = 'metadata-unavailable'
                compute = get(IMDS + 'instance/compute?api-version=2021-02-01', {'Metadata': 'true'})
                try:
                    selected = settings(compute)
                except ValueError:
                    result = 'invalid-bootstrap-tags'
                    return 0
                if selected is None:
                    result = 'no-bootstrap-tags'
                    return 0
                uri, client, hostname = selected
                emit('bootstrap-tags-found')
                result = 'identity-token-unavailable'
                query = urllib.parse.urlencode({'api-version': '2018-02-01',
                                                'resource': 'https://vault.azure.net', 'client_id': client})
                token = get(IMDS + 'identity/oauth2/token?' + query, {'Metadata': 'true'})['access_token']
                if not isinstance(token, str) or not token:
                    raise ValueError('No identity token')
                emit('token-obtained')
                result = 'vault-secret-unavailable'
                response = get(uri + '?api-version=7.4', {'Authorization': 'Bearer ' + token})
                del token
                emit('secret-read')
                secret = response['value'].strip()
                if not isinstance(secret, str) or not re.fullmatch(r'tskey-auth-[A-Za-z0-9_-]+', secret) or len(secret) > 1024:
                    result = 'invalid-auth-key-format'
                    return 0
                if remaining() < 2:
                    break
                runtime.mkdir(parents=True, exist_ok=True, mode=0o700)
                runtime.chmod(0o700)
                fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
                with os.fdopen(fd, 'w') as stream:
                    stream.write(secret)
                del secret, response
                result = 'tailnet-join-failed'
                seconds = max(1, min(30, int(remaining()) - 1))
                value = run(['tailscale', 'up', '--auth-key=file:' + str(key_file),
                             '--hostname=' + hostname, '--ssh=false', '--accept-routes=false',
                             '--accept-dns=false', '--netfilter-mode=off', f'--timeout={seconds}s'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            timeout=min(35, remaining()), check=False)
                if value.returncode == 0:
                    result = 'joined'
                    return 0
            except Exception:
                # Never log exception bodies: HTTP/CLI errors may contain secrets.
                emit(result)
            finally:
                key_file.unlink(missing_ok=True)
        return 0
    finally:
        key_file.unlink(missing_ok=True)
        status = state / 'result'
        status.write_text(result + '\n')
        status.chmod(0o600)
        emit(result)


if __name__ == '__main__':
    try:
        enroll()
    except Exception:
        # Failure/absence cannot fail host boot or reveal credentials.
        emit('internal-error')
