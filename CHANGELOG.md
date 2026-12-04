# Changelog

## Unreleased

### Windows Server qualification

- Qualify public source `25ca47c24081076130424f11270925d8ad765183`, Windows Server image 0.1.0: actual updates/restarts/Sysprep, 21m34s direct gallery capture, completed replication and immutable per-image release.
- Prove real HTTPS runner-/32 deliberate exit-42 cleanup, including the bootstrap VM extension, and empty independent inventories after both runs.
- Qualify one inbound-denied no-public-IP Windows first boot and agent Ready via public AVM VM 0.15.0; promptly deallocate. Record the image-host 0.3.0 anti-malware passthrough gap and explicit native encryption-at-host opt-out, not a feature registration.
- Keep no-login, timing, cost and retained-storage limitations explicit; AVD remains a future specification, not an image.

### Windows Server Packer adapter

- Add a pinned Windows Server 2025 Datacenter ordinary PAYG Gen2 spec, 128-GiB disk, base-derived capability flags and explicit TrustedLaunchSupported subset without claiming confidential computing.
- Independently author no-KeyVault Custom Script/IMDS bootstrap with runner-only HTTPS WinRM, minimal baseline, two native update/restart passes, Sysprep and credential-free first-boot cleanup.
- Add Windows-specific adopter identity/group variables without fallback, conditional VM-extension lifecycle in its dedicated group, 90-minute independent builder watchdog and cleanup headroom; leave existing Ubuntu grants unchanged.
- Execute literal Windows tool/fmt/plugin-fixture/PowerShell-parser/metadata/input-request checks in no-auth CI, preserving all NixOS and Ubuntu checks. These are not real Windows capture or first-boot results.
- Document licensing/exposure/acceptance boundaries and a separate unimplemented AVD next spec; no AVD host or entitlement is created or assumed.

### Ubuntu Packer adapter

- Add a pinned Ubuntu 24.04 LTS Gen2 spec, checksum-pinned Linux Packer/Azure plugin installer, minimal update/tool baseline and supported cloud-init/agent deprovisioning.
- Execute literal format/fixture-validation/script-lint/input-attestation instructions without Azure in the existing required offline check; preserve all NixOS jobs and both per-image CI artifacts.
- Add protected main-only OIDC direct-gallery building with a separate scoped identity, one runner-address SSH allow rule, bounded resource inventory, independent prefix/type/scope-checked cleanup and intentional pre-capture failure mode.
- Add definitions-only append bootstrap and an explicit compute/network/deployment lifecycle role at the dedicated build group plus version rights on Ubuntu's definition, with no identity fallback or subscription grant.
- Document input-request versus captured-image provenance, exposure, failure recovery and Packer licensing; Windows/AVD remain separate.
- Qualify one private-adopter Ubuntu0.1.1 from source736d784 on 2026-12-04: actual direct capture/replication/provenance release, real deliberate-failure independent cleanup and inbound-denied no-login first boot (Ubuntu24.04/agent2.16.0.3), then deallocate. No SSH/reboot/workload or public shared image claim.
- Fix deprovision privilege ordering, make gallery capability metadata per-image, and validate both creation-time support flags against the pinned Marketplace base before deployment/build. Keep all NixOS checks/spec/defaults unchanged; destructive empty-definition recovery requires explicit operator authority.

### Multi-image foundation

- Add editable image specs, strict dependency-free schema validation and a common catalogue/build/release interface; the NixOS spec controls disk sizing instead of a factory-wide 32-GiB constant.
- Introduce typed schema-2 manifests with source/run/spec binding and builder-specific metadata, per-image artifacts/dispatch and `<image>/<version>` release policy; retain the main-only protected OIDC opt-in gate and all NixOS verification/guest checks; round-trip the real compressed VHD through the publisher's verifier in no-auth CI.
- Generate many heterogeneous gallery definitions from reviewed specs, preserving deterministic assignment names and restricting uploader assignments to fixed-VHD definitions; compile a mixed Linux/Windows fixture without claiming a Windows builder.
- Migrate the newcomer path to catalogue → per-image tutorial, preserve literal NixOS commands and add an executed 40-GiB configuration evaluation. Document bootstrap/schema migration, adding images and Packer licensing.
- Select but do not implement Ubuntu/Windows Packer adapters in this stage. No new Azure deployment, publisher runtime or broader acceptance is claimed.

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
