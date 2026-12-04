#!/usr/bin/env bash
set -euo pipefail
# Deliberate failure occurs after SSH connects but before updates/capture.
if [[ "${FACTORY_DELIBERATE_FAILURE:-false}" == true ]]; then
  printf 'FACTORY_EXPECTED_FAILURE_42\n'
  exit 42
fi
sudo timeout 600 cloud-init status --wait
sudo timeout 600 apt-get update -qq
sudo timeout 1800 env DEBIAN_FRONTEND=noninteractive apt-get -y \
  -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold upgrade
sudo timeout 600 env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
  ca-certificates curl jq vim-tiny htop unzip
systemctl is-enabled walinuxagent.service
systemctl is-active walinuxagent.service
systemctl is-enabled cloud-init.service
printf 'image=ubuntu\nversion=%s\nsource=%s\n' "$FACTORY_VERSION" "$FACTORY_COMMIT" | sudo tee /etc/image-factory-release
# Record what rolling security updates actually installed; the base pin is not
# a claim that apt repositories are immutable or independently reproducible.
dpkg-query -W -f='${binary:Package}\t${Version}\n' | sort | sudo tee /etc/image-factory-packages.tsv >/dev/null
sudo apt-get clean
