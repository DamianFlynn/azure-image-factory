"""Create the common immutable <image>/<version> provenance release."""
import json
import os
from pathlib import Path
import subprocess
import factory


def release_arguments(value, path, env):
    spec = factory.validate_manifest(value, env['IMAGE_ID'])
    if (value['repository'], value['commit'], value['buildRunId']) != (
            env['GITHUB_REPOSITORY'], env['GITHUB_SHA'], env['BUILD_RUN_ID']):
        raise ValueError('Release source/run differs')
    target = (f"/subscriptions/{env['AZURE_SUBSCRIPTION_ID']}/resourceGroups/{env['IMAGE_RESOURCE_GROUP']}"
              f"/providers/Microsoft.Compute/galleries/{env['IMAGE_GALLERY_NAME']}"
              f"/images/{spec['gallery']['name']}/versions/{value['version']}")
    if value.get('galleryImageVersionId', '').lower() != target.lower():
        raise ValueError('Missing/mismatched published gallery version')
    if value.get('replication', {}).get('status', {}).get('aggregatedState') != 'Completed':
        raise ValueError('Replication is not complete')
    return ['gh', 'release', 'create', factory.release_tag(value['image'], value['version']),
            '--target', value['commit'], '--title', f"{spec['name']} {value['version']}",
            '--notes', 'Consult attached provenance and per-image acceptance status before deployment.', str(path)]


if __name__ == '__main__':
    path = Path(os.environ['RUNNER_TEMP']) / 'published-manifest.json'
    subprocess.run(release_arguments(json.loads(path.read_text()), path, os.environ), check=True)
