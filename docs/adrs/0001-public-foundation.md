# 0001 — A fresh public foundation

Date: 2026-12-03
Status: Accepted

## Context

Publication needs a generic, clearly owned implementation with no private third-party code or environment history. A related deployment's successful boot cannot qualify a different build graph.

## Decision

Author the foundation and build contract for publication using public NixOS/nixpkgs interfaces and documentation. Choose an independent maintained NixOS 26.05 revision and lock it. Reuse only independently authored project helpers after per-file provenance review. Keep a short public provenance statement and distinguish hosted testing from Azure qualification.

## Consequences

MIT can cover this project's own code without asserting rights to third-party private code. Public package/module licences remain separate. Earlier related Azure image results are design evidence only; this edition needs its own real provisioning, reboot and replacement tests. No private Git history is imported.
