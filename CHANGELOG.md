# Changelog

## Unreleased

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

- This is not a binary continuation of earlier related images; it requires its own Azure boot/import qualification. No public image version is released by this entry.
- Extra community Azure monitoring/security agents are intentionally absent; standard upstream cloud-init and Azure Linux agent remain included.
- MIT applies to the project's own work, not the entire image closure.
