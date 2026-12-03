# Azure Image Factory

Build a locked NixOS x86_64 Gen2 image on a GitHub-hosted runner, then explicitly publish an immutable version to **your** Azure Compute Gallery using OIDC. Infrastructure, image modules, provenance and operating guides live together; deployment code consumes an exact image-version ID and never builds an image.

![A conceptual assembly line producing generic disk images, drawn in navy and teal on cream](docs/assets/hero.png)

*Concept illustration, not a deployment diagram. No vendor affiliation is implied.*

## Status and support

Experimental, community maintained, no SLA. **NixOS is not a Microsoft-supported Azure distribution.** Gen2 here means Standard security with Secure Boot off, not Trusted Launch. The image is OS-only; optional persistent storage belongs to the consumer.

| Capability | Evidence boundary |
| --- | --- |
| Locked evaluation, Python contracts, Bicep compilation, hosted QEMU tests and VHD artifact | Executed by [CI](../../actions/workflows/ci.yml); see [validation scope](docs/06-operations.md) |
| Managed-disk import, first Azure boot and guest-agent readiness | **Qualified on Azure for OS-only Gen2 Standard import, first boot and guest-agent Ready on 2026-12-03; Azure login-level acceptance remains unverified.** See the [exact evidence boundary](docs/06-operations.md#azure-qualification--2026-12-03). |
| Azure SSH/admin/sudo/banner/Docker/state-volume/reboot/Tailscale acceptance | **Unverified on Azure**; hosted tests are not a substitute for these acceptance checks in your subscription |
| Design lineage | Earlier related image versions 0.1.7–0.1.11 were published; 0.1.11 boot/redeploy proved persistent SSH identity and agent readiness. This edition has a new foundation and nixpkgs pin, so those results do not qualify its binary. |
| Additional monitoring/security agents | Not included; see the [separate community project](docs/05-how-to.md#community-agent-project-separate-and-optional), not an input or bundled integration |

## Quick start

This is the public source project, not a shared gallery image or a preconfigured Azure publisher. The maintainer's isolated qualification is an evidence record, not a downloadable public image release; build and qualify your own exact version. No upstream Azure identity or environment is supplied to forks.

1. Fork this repository and enable Actions in your fork; use a private import with an upstream remote instead if your overlay or publication metadata must remain confidential. No Azure credentials are needed to run CI.
2. Open **Actions → CI → Run workflow**, choose `main` and version `0.1.0`. Review all four green jobs and download `nixos-image` within three days.
3. Follow [Getting started](docs/01-getting-started.md) to create a dedicated gallery and publishing identity in your own subscription, verify the OIDC subject, configure the protected environment and variables, then publish that exact reviewed build.
4. [Deploy by immutable image-version ID](docs/04-consuming.md), inject an SSH public key, and qualify provisioning and reboot before using real workloads.

```mermaid
flowchart LR
  S[Locked source] --> C[No-auth hosted CI]
  C --> A[VHD and provenance artifact]
  A --> G{Manual main-only gate}
  G --> O[OIDC managed identity]
  O --> D[Temporary managed-disk upload]
  D --> V[Private gallery version]
  V --> R[GitHub provenance release]
  V --> VM[Consumer deployment by exact ID]
```

## Documentation

Start with the [numbered documentation index](docs/00-index.md):
[quick start](docs/01-getting-started.md) · [concepts](docs/02-concepts.md) · [architecture](docs/03-architecture.md) · [consume](docs/04-consuming.md) · [how-to](docs/05-how-to.md) · [operations](docs/06-operations.md) · [reference](docs/07-reference.md) · [contributing](docs/08-contributing.md) · [security](docs/09-security.md) · [decisions](docs/adrs/00-index.md).

[MIT licence](LICENSE) covers this project's own code, not the software assembled into an image. Read [PROVENANCE](PROVENANCE.md), [CONTRIBUTING](CONTRIBUTING.md), [SECURITY](SECURITY.md) and the [Code of Conduct](CODE_OF_CONDUCT.md).
