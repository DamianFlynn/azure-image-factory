"""Validate API run metadata before downloading an artifact or requesting OIDC."""
import json
import os
import sys


def trusted(run, repository, commit):
    return (run.get('repository', {}).get('full_name') == repository
            and run.get('head_repository', {}).get('full_name') == repository
            and run.get('head_branch') == 'main'
            and run.get('head_sha') == commit
            and run.get('event') in ('push', 'workflow_dispatch')
            and run.get('path') == '.github/workflows/ci.yml'
            and run.get('status') == 'completed' and run.get('conclusion') == 'success')


if __name__ == '__main__':
    run = json.load(open(sys.argv[1]))
    if str(run.get('id')) != os.environ['BUILD_RUN_ID'] or not trusted(run, os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_SHA']):
        raise SystemExit('Refusing untrusted or stale build')
