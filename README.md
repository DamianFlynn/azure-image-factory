# Azure Image Factory

Build and version Azure VM images from **per-image specifications**. Each image chooses its operating system, builder, disk size, generation, security contract and gallery identity; the factory shares catalogue validation, provenance, release naming and a protected publication gate.

![A conceptual assembly line producing generic disk images, drawn in navy and teal on cream](docs/assets/hero.png)

*Concept illustration, not a deployment diagram.*

## Choose your image

| Image | Specification and tutorial | Current evidence |
| --- | --- | --- |
| **NixOS** | [32-GiB default spec](images/nixos/image.json), [build and inspect](docs/images/nixos.md), [customize](docs/tutorial/02-customize.md) | No-auth Actions/local VHD, configuration and QEMU fixture checks; historical OS-only Azure import, first boot and guest-agent Ready on 2026-12-03 |
| **Ubuntu 24.04 LTS** | [Spec](images/ubuntu/image.json), [Packer build/adopter tutorial](docs/images/ubuntu.md) | Pinned-tool CI; [one real adopter capture, replication, failure cleanup and no-login Ubuntu first boot](docs/images/ubuntu.md#recorded-qualification-2026-12-04); no login/reboot/workload claim |
| **Windows Server 2025 Datacenter** | [Spec](images/windows/image.json), [Packer tutorial](docs/images/windows.md) | Pinned-tool CI; [one real capture, replication, HTTPS failure cleanup and no-login Windows first boot](docs/images/windows.md#recorded-qualification-2026-12-04) via native AVM fallback; [AVD remains unbuilt](docs/avd-next-spec.md) |

**32 GiB is NixOS's editable default, not a factory-wide limit.** Its spec drives the flake disk size, artifact verification and generated gallery definition. NixOS's inputs remain in `images/nixos/`; additional images get their own directory and build inputs rather than sharing its overlay.

> **Status:** experimental, community maintained, no SLA. NixOS is not a Microsoft-supported Azure distribution. Its current contract is x86_64, Gen2 **Standard security**, Secure Boot off, OS-only, key-only SSH. Historical Azure qualification does not qualify every new binary or the restructured bootstrap; Azure login-level acceptance remains unverified. [Exact evidence and limitations](docs/06-operations.md#azure-qualification--2026-12-03).

## Build your first image in 15 minutes

For the implemented NixOS image, **no Azure account, credentials or local Nix installation is needed**:

1. Fork the repository, open your fork and enable **Actions** if asked.
2. Open **Actions → CI → Run workflow**, choose `main`, **image `nixos`**, version `0.1.0`.
3. Wait for all five CI jobs. The VHD job usually takes 10–15 minutes; cold downloads and the full tutorial rehearsal can take longer.
4. Download **image-nixos** within three days. It contains `os.vhd.gz` and `manifest.json`.
5. Check schema 2, `image`, `version`, your repository/commit/run, `specSha256`, `builderDetails` and disk digest. Nothing has been created in Azure.

The [newcomer entry point](docs/01-getting-started.md) maps available images. The [complete NixOS tutorial](docs/images/nixos.md) installs Nix, builds/inspects the VHD and boots the interactive test fixture with exact Linux commands. It and the [site customization exercises](docs/tutorial/02-customize.md) run in hosted Linux CI, including a combined customized VHD. The [Nix primer](docs/02-concepts.md) explains the few concepts you need.

## Edit the specification, then its build inputs

Start with [`images/nixos/image.json`](images/nixos/image.json): `osDiskGiB`, base pin and gallery identifier belong to that image. Packages, users, time zone and optional Docker/Tailscale remain in [`site.nix`](images/nixos/site.nix), off by default where applicable. A consumer-owned labelled state disk is not baked into the OS artifact. Keep secrets out of both spec and image.

[Adding your own image](docs/adding-images.md) explains the schema, builder adapter, tests and definition contract. [Choosing a builder](docs/builders.md) explains Nix versus Packer, the Azure execution boundary and Packer's current licence. Ubuntu and Windows Packer adapters build inside separate adopter-owned Azure build groups behind the protected gate; their CI artifacts are verified inputs, not local VHDs. A spec alone is not a working or qualified builder.

## Publish to your gallery

1. Review your specs and [generate the many-definition gallery bootstrap parameters](docs/tutorial/03-publish.md).
2. Configure your fork's `image-publish` environment, exact OIDC subject and listed variables; no client secret is needed for the implemented publisher.
3. Build the final **main** commit for the selected image, then dispatch **Publish image** with that image, successful CI run ID and explicit opt-in.
4. Verification binds source, run, image, spec and builder artifact. NixOS imports a verified VHD; Ubuntu executes Packer with a separate scoped identity. Both require replication and cleanup before a `<image>/<version>` provenance release.

This is public source, not a shared gallery service. Your fork inherits neither Azure identities nor publisher configuration. Existing adopters must read the [bootstrap/schema migration notes](docs/adding-images.md#migrate-an-existing-adopter); updating the repository does not apply or modify Azure resources. Use a private import when overlays, runtime metadata or logs must remain confidential.

## Deploy a VM from an exact version

Follow the [VM walkthrough](docs/04-consuming.md), currently written for the NixOS Linux contract, with [`examples/consumer.bicep`](examples/consumer.bicep). Do not assume the Linux consumer example or its SSH acceptance is already a Windows test. Keep disposable compute until you complete your own image-specific acceptance, then deallocate it.

## How the pieces fit

```mermaid
flowchart LR
  S[Per-image spec and pinned inputs] --> C[No-auth catalogue and adapter CI]
  C --> A[Typed artifact and provenance]
  A --> G{Manual main-only image gate}
  G --> O[Scoped adopter identity]
  O --> B[Builder-specific publication adapter]
  B --> V[Version in that image's gallery definition]
  V --> R[Image/version provenance release]
  V --> VM[Consumer deployment by exact ID]
```

## Where to go next

| You want to… | Read |
| --- | --- |
| Select an image and build it | [Getting started](docs/01-getting-started.md), [NixOS tutorial](docs/images/nixos.md) |
| Learn flake, lock, closure and generation | [Nix primer](docs/02-concepts.md) |
| Change NixOS packages, users and services | [Customization](docs/tutorial/02-customize.md) |
| Add another image or understand the spec | [Adding images](docs/adding-images.md), [builder choice and licensing](docs/builders.md) |
| Publish your first gallery version | [Publishing tutorial](docs/tutorial/03-publish.md) |
| Release, roll back or remove resources | [Day-two recipes](docs/05-how-to.md) |
| Diagnose a failure | [Troubleshooting](docs/06-operations.md#troubleshooting-symptom--cause--fix) |
| Understand architecture and exact contracts | [Architecture](docs/03-architecture.md), [reference](docs/07-reference.md), [security](docs/09-security.md), [decisions](docs/adrs/00-index.md) |

Additional monitoring/security agents are not included. A [separate, optional community project](docs/05-how-to.md#community-agent-project-separate-and-optional) is linked, not bundled or qualified by this factory.

[Documentation index](docs/00-index.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT licence](LICENSE) · [Provenance](PROVENANCE.md) · [Code of Conduct](CODE_OF_CONDUCT.md). The licence covers this project's code, not every package or builder assembled or used by an image.
