"""Atomic iptables-backend Docker ingress guard, before daemon and on reload."""
import subprocess

CHAIN = 'FACTORY-CONTAINER-GUARD'
# No public/VNet NEW DNAT or directly routed bridge ingress. Preserve outbound
# return traffic, container egress/interconnect and tailscale0 ingress only.
RULES = [
    '-m conntrack --ctstate ESTABLISHED,RELATED -j RETURN',
    '-i tailscale0 -j RETURN',
    '-i docker0 -j RETURN',
    '-i br+ -j RETURN',
    '-m conntrack --ctstate DNAT -j DROP',
    '-o docker0 -j DROP',
    '-o br+ -j DROP',
    '-j RETURN',
]


def apply(run=subprocess.run):
    for binary in ('iptables', 'ip6tables'):
        for chain in ('DOCKER-USER', CHAIN):
            run([binary, '-w', '-N', chain], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        # Single table commit: never flush a live guard and add rules piecemeal.
        transaction = '*filter\n-F ' + CHAIN + '\n'
        transaction += ''.join('-A ' + CHAIN + ' ' + rule + '\n' for rule in RULES)
        transaction += 'COMMIT\n'
        run([binary + '-restore', '-w', '--noflush'], input=transaction, text=True, check=True)
        jump = [binary, '-w', '-C', 'DOCKER-USER', '-j', CHAIN]
        if run(jump, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode:
            run([binary, '-w', '-I', 'DOCKER-USER', '1', '-j', CHAIN], check=True)


if __name__ == '__main__':
    apply()
