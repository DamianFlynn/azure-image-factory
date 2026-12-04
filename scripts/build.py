"""Builder adapter dispatch. NixOS default remains compatible with build.sh."""
import argparse
import os
import subprocess
import factory

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', default='nixos')
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    spec = factory.load_spec(args.image)
    value = factory.version(args.version)
    if spec['builder'] != 'nix':
        raise SystemExit('Selected builder is not implemented; no build or Azure operation attempted')
    subprocess.run(['bash', 'images/nixos/build.sh'], check=True,
                   env=dict(os.environ, IMAGE_ID=args.image, IMAGE_VERSION=value))
