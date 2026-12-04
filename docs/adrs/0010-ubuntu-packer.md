# ADR 0010: a bounded Ubuntu Packer adapter

- Status: accepted
- Date: 2026-12-04

## Context

Ubuntu is a supported Azure distribution with a maintained Marketplace base. Unlike NixOS, its Packer builder needs a connected privileged VM before a gallery image exists. No-auth PR validation must not become an authenticated build or pretend that validated input data is an image.

## Decision

Pin/checksum Packer and its Azure plugin, pin an x64 Gen2 Ubuntu 24.04 LTS base and keep the HCL/provisioners with its image spec. CI executes the literal offline guide and retains all NixOS regressions, producing a strict source/run/spec/tool/script input request. Only the manual current-main/two-opt-in/protected-environment path executes Packer with a separate OIDC UAMI.

Use a dedicated initially empty build group and explicit compute/network/deployment lifecycle role there, plus version rights on Ubuntu's definition only. No subscription grant, role management or inherited NixOS publisher fallback. On hosted runners use one discovered global IPv4 `/32` for temporary SSH, never unrestricted ingress. This is public-IP restricted networking, not a private build plane.

Bound runtime, inventory resources, let Packer clean normally and independently remove only known run-prefixed resources. Refuse unrelated resources/ambiguous deletion replay. Record success and intentional pre-capture failure separately; a lost host still requires external operator recovery. A retained gallery version is an intentional artifact, not proof of guest/workload acceptance.

## Consequences

The connected builder role is necessarily broader than a VHD uploader. Operator Bicep previews do not claim to preview Packer's internal deployment. Definitions-only append stacks can add Ubuntu without modifying an existing NixOS gallery/publisher stack. Rolling apt updates are not immutable despite the base pin; the guest retains actual package inventory.

Real Azure qualification remains pending until explicitly recorded. Windows/AVD are not authorized or implemented by this decision. Tool licences remain separate from the project's MIT licence.
