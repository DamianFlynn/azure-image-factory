#!/usr/bin/env bash
set -euo pipefail
# Canonical's cloud-init and Azure agent configuration are retained, not replaced.
sudo cloud-init clean --logs --machine-id --seed
sudo rm -f /etc/ssh/ssh_host_*
# Last privileged command: it removes this account, so no later sudo lookup.
sudo /usr/sbin/waagent -deprovision+user -force
sync
