"""Build configuration from the locked fastfetch package's own neofetch preset."""
import json
import sys

with open(sys.argv[1]) as source:
    config = json.load(source)
# Preserve upstream neofetch units/formats, adapt the list to a headless server.
modules = {m['type']: m for m in config['modules'] if isinstance(m, dict)}
config['logo'] = {'type': 'builtin', 'source': 'NixOS', 'position': 'left'}
config['display']['showErrors'] = False
config['modules'] = [
    'title', 'separator', 'os', 'host', modules['kernel'], 'uptime',
    modules['packages'], {'type': 'shell', 'format': 'bash ' + sys.argv[2]},
    'terminal', 'cpu', modules['gpu'],
    modules['memory'], {'type': 'disk', 'folders': ['/', '/srv/state']},
    'break', {'type': 'colors', 'symbol': 'block'},
]
# No local/public IP, network query, desktop probe, executable or custom module.
json.dump(config, sys.stdout, indent=2)
sys.stdout.write('\n')
