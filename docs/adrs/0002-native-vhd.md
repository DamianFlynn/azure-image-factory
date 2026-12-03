# 0002 — Native locked NixOS VHD builds

Date: 2026-12-03
Status: Accepted

## Context

The first image must be bootstrapped from NixOS configuration without Azure credentials. Packer/Image Builder can customize existing images, but that is not itself a NixOS compiler or proof of a first-image bootstrap path.

## Decision

Use the public nixpkgs Azure image module with V2/EFI and fixed-VHD conversion on a GitHub-hosted Linux runner. Pin nixpkgs by full revision and NAR hash. Validate VHD shape and SHA256, then retain only a short-lived compressed artifact and provenance.

## Consequences

Build/test CI works on a public fork with no Azure access. Hosted storage/KVM and Nix cache availability matter. Locked inputs do not promise byte-identical separately created filesystem images. Azure Gen2 Standard is the scope; Trusted Launch/ARM64/Windows remain separate work.
