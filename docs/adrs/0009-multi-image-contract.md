# ADR 0009: image specifications and builder adapters

- Status: accepted
- Date: 2026-12-04

## Context

The working NixOS factory conflated one image's 32-GiB disk, gallery identity, Nix-specific manifest and release name with factory policy. Ubuntu and Windows need different inputs and cloud build mechanics without weakening its no-auth CI, protected publisher or evidence boundary.

## Decision

Use `images/<id>/image.json` plus image-owned build inputs, validated against a small strict schema. Keep common catalogue selection, canonical Azure numeric versions, source/run/spec binding and `<image>/<version>` releases. Manifest schema 2 separates common identity/contract from `builderDetails`, with distinct fixed-VHD and future direct-gallery artifact types. Do not invent file hashes for cloud-only captures.

Generate one gallery bootstrap's many typed definitions from the catalogue. Preserve stable per-definition role/assignment identity and first nested-deployment name for migration; assign the managed-disk publisher only to disk-upload definitions. Direct cloud builders need separate connected-build identities and reviewed permissions, not a widened VHD uploader.

Retain NixOS's flake/default output, site modules, hosted fixture/VHD checks and literal executable tutorial. Its spec drives disk sizing. Select Packer azure-arm for future Ubuntu/Windows adapters, with licence/pin checks and separate runtime acceptance; do not pretend those adapters exist in this foundation change.

## Consequences

Existing adopters replace singular bootstrap parameters with generated `imageDefinitions`, match their prior identifiers exactly, remove the repository definition variable and rebuild schema-2 artifacts. Old releases are not rewritten. Azure what-if and acceptance remain required before applying: source compatibility/compilation is not live qualification.

This supersedes only the single-image coupling in the earlier VHD/publication decisions, not their security or ownership rules. Independent builder-specific validation and acceptance are mandatory; a new spec/enum alone creates no support claim.
