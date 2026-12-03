# 0005 — One upstream, adopter overlays

Date: 2026-12-03
Status: Accepted

## Context

A generic public factory and separately edited private factory would diverge. Adopters still need private parameters, access policy and publication identities.

## Decision

Make public code the source of truth and recommend a maintained fork or private import with upstream remote. Keep site configuration in one empty-by-default overlay; keep environment values in parameters/variables. Update through reviewed upstream merges and full local-repository builds. Export NixOS modules for advanced flake-input consumers, but do not claim reusable workflow APIs that are not supplied.

## Consequences

Generic fixes flow upstream once. Private users own only their overlay/deployment settings and an update process. Upstream pins/workflow changes require review; copying a template once without future merges is not the recommended maintenance model. Private workflows build their own source/artifacts under their own identity.
