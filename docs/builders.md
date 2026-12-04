# Which builder belongs to which image?

The catalogue and release policy are shared; the mechanism that produces an image is not. A Linux VHD and a direct gallery capture have different evidence. Do not invent a local VHD SHA-256 for an image that exists only as an Azure resource.

## NixOS: Nix and a fixed VHD

The implemented NixOS adapter uses the pinned public nixpkgs Azure image builder. It can evaluate, build and run its fixture without Azure. `images/nixos/image.json` selects the base revision, 32-GiB default and Linux x86_64 Gen2 Standard generalized contract; `site.nix` and modules configure the guest. The publisher verifies every logical byte/footer before Azure access, uploads a temporary managed disk, imports/replicates and cleans up only proven owned sources.

Keep this builder: replacing Nix's declarative closure with imperative provisioning would lose its main advantage. Follow the [complete NixOS tutorial](images/nixos.md). Fixture tests are not Azure VHD boot tests; historical Azure first boot/agent evidence is bounded in [operations](06-operations.md#azure-qualification--2026-12-03).

## Ubuntu and Windows Server: Packer

Packer `azure-arm` is implemented for Ubuntu 24.04 LTS and, separately, [Windows Server 2025 Datacenter](images/windows.md); each tutorial states its actual acceptance boundary. It offers direct Azure Compute Gallery output, explicit base/version/template control and familiar CI-side provisioning/logging. Windows needs its own restart/update/generalization, licensing and guest acceptance rather than an OS string changed in a Linux template. [AVD is a separate next specification](avd-next-spec.md) and is not authorized or qualified by this selection.

The [Ubuntu tutorial](images/ubuntu.md) explains the HCL, pinned/checksummed Linux tools/plugins, pinned Marketplace base, literal offline checks and manual OIDC build. Binaries are downloaded only onto the disposable builder, not bundled in Git or installed on the developer Mac. The connected build identity has an explicit lifecycle role only in its exclusive build group and version rights on its one definition. [One bounded private-adopter qualification](images/ubuntu.md#recorded-qualification-2026-12-04) now records real capture/replication, actual wrapper deletion after deliberate failure and an inbound-denied no-login Ubuntu first boot. This does not qualify every configuration or imply SSH/reboot/workload acceptance. [Windows has its own bounded qualification](images/windows.md#recorded-qualification-2026-12-04): native updates/restarts/Sysprep, direct gallery capture/replication/release, actual HTTPS failure cleanup and a no-login first boot through a native AVM fallback after a rejected pattern preview. The pattern's missing anti-malware disable switch is not proof that all Windows deployments fail. A cloud build is not made safe merely by putting it in the same workflow as no-auth Nix CI.

## Why not make Azure Image Builder the default?

Azure Image Builder (AIB) remains a credible adopter-specific option. Both tools have first-class gallery distribution. AIB has no separate service fee, but build VMs, storage, networking and its controller can cost money; Packer runner cost also matters. There is no measured proof here that Packer is universally faster, much cheaper or easier to troubleshoot. Modern AIB has live/container/blob log paths and failure-retention controls, so historical log complaints are not a current blanket limitation.

Packer was selected for control/configurability and a common non-NixOS toolchain, not because AIB cannot build Windows or publish to a gallery. Security type/encryption, regional support and private networking still need per-image qualification in either tool. Do not split Windows to AIB by habit or add AIB permissions/provider registrations without an adopter's explicit approval.

## Packer licence boundary

The project's own code is MIT. That does **not** make Packer core MIT or OSI open source. The reviewed Packer core release v1.16.3 is **Business Source License 1.1** with HashiCorp's Additional Use Grant; the Azure plugin is **MPL 2.0**. Current community documentation/CI use is within that grant, but do not blanket-clear a paid competitive hosted offering or redistribute bundled tools without reviewing their terms. Future tool pins must re-check the licence shipped with the chosen release.

Primary references:

- [Packer core licence at v1.16.3](https://github.com/hashicorp/packer/blob/v1.16.3/LICENSE)
- [HashiCorp licensing FAQ](https://www.hashicorp.com/en/license-faq)
- [Azure plugin licence at v2.6.5](https://github.com/hashicorp/packer-plugin-azure/blob/v2.6.5/LICENSE)
- [Packer azure-arm builder and direct gallery destination](https://developer.hashicorp.com/packer/integrations/hashicorp/azure/latest/components/builder/arm)
- [Azure Image Builder overview](https://learn.microsoft.com/en-us/azure/virtual-machines/image-builder-overview)

These are tool-selection/licensing notes, not legal advice or runtime acceptance evidence. [Adding an image](adding-images.md) describes the actual implementation obligations.
