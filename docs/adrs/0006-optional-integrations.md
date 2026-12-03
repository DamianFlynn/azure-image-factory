# 0006 — Optional integrations, no private dependencies

Date: 2026-12-03
Status: Accepted

## Context

Overlay administration, container workloads and additional Azure monitoring/security agents are useful but have distinct network, licensing and support trade-offs. NixOS is not Microsoft-supported on Azure.

## Decision

Keep ordinary key-only SSH as the default with adopter NSG restrictions. Make Tailscale and Docker explicit disabled-by-default options. Enrollment uses only runtime IMDS/Key Vault credentials, not custom-data keys. Do not include an additional community-agent flake in the first public cut; any later integration must be an optional module referencing a public, reviewed source with separate licensing/support statements.

## Consequences

The first cut has no private URL or vendor binary in Git. Upstream public cloud-init and Azure Linux agent remain part of the baseline. Overlay tailnet ACLs, vault access, container root equivalence and forwarded-port policy are adopter responsibilities. Enabling a profile requires its own qualification; this decision claims neither extra-agent support nor protection.
