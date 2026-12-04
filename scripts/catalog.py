"""Read/validate image specs, generate Bicep parameters and select adapters."""
import argparse
import json
from pathlib import Path
import sys
import factory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['list', 'show', 'definitions', 'parameters', 'validate', 'select', 'definition', 'tag', 'verify-manifest'])
    parser.add_argument('--image', default='nixos')
    parser.add_argument('--version')
    parser.add_argument('--manifest', type=Path)
    args = parser.parse_args()
    if args.command == 'list':
        print(json.dumps([s['id'] for s in factory.catalog()]))
    elif args.command == 'validate':
        for spec in factory.catalog():
            print(f"{spec['id']}: valid ({spec['builder']}, {spec['osDiskGiB']} GiB)")
    elif args.command in ('definitions', 'parameters'):
        value = factory.definitions()
        if args.command == 'parameters':
            value = {'$schema': 'https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#',
                     'contentVersion': '1.0.0.0', 'parameters': {'imageDefinitions': {'value': value}}}
        print(json.dumps(value, indent=2))
    elif args.command == 'tag':
        factory.load_spec(args.image)
        print(factory.release_tag(args.image, args.version or ''))
    elif args.command == 'verify-manifest':
        factory.validate_manifest(json.loads(args.manifest.read_text()), args.image)
        print('Manifest agrees with selected image specification')
    else:
        spec = factory.load_spec(args.image)
        if args.command == 'definition':
            print(spec['gallery']['name'])
        elif args.command == 'select':
            # Fail closed until another adapter is implemented AND tested.
            if spec['builder'] != 'nix':
                raise ValueError(f"Builder {spec['builder']} is not implemented in this stage")
            print(f"image={spec['id']}\nbuilder={spec['builder']}\ndefinition={spec['gallery']['name']}")
        else:
            print(json.dumps(spec, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (ValueError, KeyError, FileNotFoundError) as error:
        sys.exit(str(error))
