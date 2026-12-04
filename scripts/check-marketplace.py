#!/usr/bin/env python3
"""Read-only pre-deployment spec/base validation; never creates Azure resources."""
import argparse
import json
from pathlib import Path
import subprocess
import factory
import packer

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--image', default='ubuntu', choices=['ubuntu', 'windows'])
parser.add_argument('--subscription', required=True)
parser.add_argument('--location', required=True)
parser.add_argument('--metadata', type=Path, help='Offline captured metadata/fixture; no Azure call')
args = parser.parse_args()
spec = factory.load_spec(args.image)
if args.metadata:
    base = json.loads(args.metadata.read_text())
else:
    base = json.loads(subprocess.check_output(['az', 'vm', 'image', 'show',
        '--subscription', args.subscription, '--location', args.location,
        '--urn', packer.details(spec)['baseImageUrn'], '-o', 'json'], text=True))
packer.check_base(spec, base)
print('Pinned Marketplace version/architecture/generation and spec capability flags match; selected security policy checked; safe to preview definition creation, not deployment approval')
