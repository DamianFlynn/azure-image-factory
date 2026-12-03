# Security model

This experimental factory is not a security certification or supported Azure distribution. Report vulnerabilities privately through the repository's **Security → Report a vulnerability** interface when enabled; if unavailable, open a minimal issue requesting a private channel without disclosing exploit details, logs or credentials. See [SECURITY.md](../SECURITY.md).

## Boundaries

- PRs use `pull_request`, never `pull_request_target`, and receive no Azure identity or repository secrets. No untrusted artifact can trigger publication automatically.
- Publication is workflow-dispatch-only, main-only, repository-opt-in and environment-scoped. Run metadata must identify the same repository/current main commit/successful complete CI workflow before the OIDC job is eligible.
- A single privileged job obtains a short-lived GitHub OIDC token for the adopter's UAMI. Federated trust must match the verified protected-environment subject; environment branch restrictions matter. Only that job gets repository contents write for a release.
- Two explicit roles separate definition-version publication from temporary disk operations. The latter covers **all disks in the factory group**. Name/tag checks protect cleanup from accidents but do not constrain an attacker holding the role. Use a dedicated group and audit inherited access.
- Managed disk direct upload issues a **disk-specific write SAS** for one hour. “Keyless” means no storage account keys or long-lived client secrets, not absence of temporary bearer credentials. The URI is masked and never saved; AzCopy logs/plans stay in a private runtime directory and are deleted. Do not enable debug tracing.
- Nix expressions and the store are not secret storage. Guest enrollment obtains credentials at runtime through its own UAMI and Key Vault, not the publisher identity. A root-only runtime file hands the auth key to Tailscale; subprocess args contain only its path, never the key.
- Persistent identity contains sensitive private SSH keys and overlay state. Retaining state preserves identity; duplicating state duplicates identity. An administrator with sudo/Docker/root access can read it. Encrypt and protect backups and never attach one identity disk to multiple active hosts.

## Operator obligations

A publication release and its manifest include Azure resource IDs, region and repository/run metadata; workflow logs can also show nonsecret client/tenant IDs, target names and other configured variable values. Raw serial logs can contain guest identifiers and public-key fingerprints, and artifact download errors can include expiring signed URLs. Keyless authentication does not make these identifiers private. Capture diagnostic stderr privately and redact signed URLs before sharing. They are intentionally useful to operators, but are not necessarily appropriate for a public repository. If those identifiers must remain private, publish from a private adopter repository; do not enable publication in a public fork with private estate values. Review artifact/log visibility before configuring any environment.

Restrict NSG ingress, protect GitHub workflow changes and environment approvals, rotate/revoke compromised FICs, monitor role assignments, keep upstream dependencies patched and qualify each new binary on Azure. No client-secret fallback, public gallery sharing, broad Contributor workaround, arbitrary extension support or automated cleanup of ambiguous resources is supplied. Removing secrets from HEAD is insufficient if earlier commits/PR refs contained them; rotate exposed credentials and review the complete publication history.
