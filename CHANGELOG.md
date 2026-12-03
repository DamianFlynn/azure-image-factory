# Changelog

## Unreleased

### First-image tutorial

- Replace the audit-first front door with build, customize, publish and deploy paths for Azure engineers new to NixOS.
- Add exact Linux/Nix commands, VHD inspection, headless interactive QEMU guidance, expected output and a short Nix vocabulary primer.
- Add worked site profiles and a clean-runner docs-execution job that runs the marked tutorial commands, evaluates the examples and builds their combined image; check the daemon build users' KVM access, not only the operator's.
- Add a compiled deny-inbound/explicit-outbound sample network, staged VM/login instructions and day-two command recipes; retain the boundary between compiled guidance and actual Azure qualification.

### Public adopter verification

- Clarify that the public repository distributes source, not a shared gallery image, private qualification release or inherited Azure publisher; forks/imports configure their own targets.
- Fix a Mermaid sequence-note parse error caused by a bare semicolon and a broken troubleshooting heading fragment; add focused rendering/anchor regression checks.
- Replace a stale architecture statement denying the completed bounded Azure boot proof with its precise evidence boundary.
- Point to the separate public community Azure agents project without adding a flake input, bundled agent or support/protection claim.

### Qualification evidence

- Private isolated qualification of source `8777c91acda1e7dd117e37d3b45a63b911ec9618`, version 0.1.0, on 2026-12-03: managed-disk import/replication, immutable provenance release, one Azure first boot and guest-agent Ready; VM deallocated after no-login evidence.
- Document the exact evidence boundary, polling-bound timing, optional-state/cloud-init/distro warnings and remaining Azure login/reboot/state/Docker/Tailscale checks; no private infrastructure identifiers or raw evidence are included.
- Enable managed boot diagnostics and explicit extensions-off/image-default patching in the compiled minimal native consumer example; the actual Azure proof used an adopter-managed consumer deployment, not that example.

### Adopter-path corrections

- Send only static identity-selection/readiness events to both journal and serial console, with a configuration assertion.
- Reclaim disposable publish-runner SDK storage, reconstruct zero regions sparsely and budget nonzero allocation with a reserve; preserve full logical fixed-VHD/hash validation and test low-space reconstruction.
- Give role assignments preview-evaluable deterministic names using known resource IDs, not runtime principal IDs.
- Explain the OIDC API's immutable subject prefix and reuse of an already authenticated isolated CLI context.
- Preview the new resource group before creation and document inventory-managed bootstrap with a nondeleting deployment stack.

### Added

- Fresh public NixOS Azure Gen2 foundation with an independently locked NixOS 26.05 input, key-only access, one persistent identity selector and interactive login tools.
- Optional disabled-by-default Tailscale runtime enrollment and state-aware Docker with forwarded-ingress guard.
- No-auth offline/evaluation/hosted-VM/VHD artifact CI and manual current-main-only OIDC publication through managed disks.
- Generic pinned public AVM gallery/definition/UAMI infrastructure, narrow roles, consumer example, numbered architecture/operations guides and ADRs.

### Compatibility and qualification

- This is not a binary continuation of earlier related images; historical results do not qualify it. The private qualification above is limited to this exact binary and first-boot scope; no publicly shared gallery image or production qualification is implied.
- Extra community Azure monitoring/security agents are intentionally absent; standard upstream cloud-init and Azure Linux agent remain included.
- MIT applies to the project's own work, not the entire image closure.
