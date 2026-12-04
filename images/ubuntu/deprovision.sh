#!/usr/bin/env bash
set -euo pipefail
# Canonical's cloud-init and Azure agent configuration are retained, not replaced.
sudo cloud-init clean --logs --machine-id --seed
sudo /usr/sbin/waagent -deprovision+user -force
sudo rm -f /etc/ssh/ssh_host_*
sudo sync
