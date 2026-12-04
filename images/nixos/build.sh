#!/usr/bin/env bash
set -euo pipefail
: "${RUNNER_TEMP:?}" "${IMAGE_VERSION:?}"
export IMAGE_ID="${IMAGE_ID:-nixos}"
# This adapter cannot silently build another image's flake output.
[[ "$IMAGE_ID" == nixos ]]
python3 scripts/catalog.py tag --image "$IMAGE_ID" --version "$IMAGE_VERSION" > /dev/null
out="$RUNNER_TEMP/image"
mkdir -p "$out"
store=$(nix build --no-update-lock-file .#default --no-link --print-out-paths)
mapfile -t disks < <(find "$store" -type f -name '*.vhd')
[[ ${#disks[@]} -eq 1 ]]
cp --sparse=always "${disks[0]}" "$out/os.vhd"
export STATE_LABEL
STATE_LABEL=$(nix eval --raw --no-update-lock-file .#nixosConfigurations.azure.config.imageFactory.stateLabel)
python3 scripts/artifact.py create "$out" "$IMAGE_VERSION"
gzip -1 "$out/os.vhd"
