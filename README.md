# Azure Image Factory

Build your own NixOS Linux image, then publish it to your Azure Compute Gallery. You describe packages and settings in a small configuration file; GitHub Actions builds the disk and Azure deploys VMs from an exact image version.

![A conceptual assembly line producing generic disk images, drawn in navy and teal on cream](docs/assets/hero.png)

*Concept illustration, not a deployment diagram.*

## What you get

- A **32-GiB, x86_64, Gen2 OS disk** with NixOS, UEFI boot and Standard Azure security.
- Cloud-init and the Azure Linux agent for Azure provisioning; key-only SSH and a `sysadmin` administrator with sudo.
- Git, curl, jq, Vim, tmux, htop, ripgrep, rsync and DNS tools; interactive login conveniences that stay quiet for automation.
- A single place to add your packages and settings: [`images/nixos/site.nix`](images/nixos/site.nix).
- Optional Tailscale, Docker and a consumer-owned labelled state disk, all off/absent by default.
- Pinned inputs, hosted VM tests and a build manifest recording source, lock and disk hashes.

> **Status:** experimental, community maintained, no SLA. NixOS is not a Microsoft-supported Azure distribution. Gen2 here is **Standard security, Secure Boot off**, not Trusted Launch. OS-only import, first boot and guest-agent Ready were qualified on Azure on 2026-12-03; Azure login-level acceptance remains unverified. [Exact scope and known limitations](docs/06-operations.md#azure-qualification--2026-12-03).

## Build your first image in 15 minutes

**No Azure account, credentials or local Nix installation needed.**

1. Click **Fork**, open your fork and enable **Actions** if GitHub asks.
2. Open **Actions → CI → Run workflow**. Choose `main`, set version to `0.1.0`, then run it.
3. Open the run. The `nix (vhd)` job builds the disk, usually in about 10–15 minutes. Wait for all five CI jobs to pass; the local-tutorial rehearsal may take longer, especially with cold downloads.
4. At the bottom of the run, download **nixos-image** within three days. Unzip it: you get `os.vhd.gz` and `manifest.json`.
5. Open the manifest. Check your repository, the run's source commit and version `0.1.0`. You now have a built image—nothing has been created in Azure.

Want to build on your own Linux machine, inspect the VHD or boot the test VM? Follow [Build your first image](docs/01-getting-started.md), with exact commands and expected output. New to Nix? The [one-page primer](docs/02-concepts.md) explains the few terms you need.

## Make it yours

Follow the [worked site.nix examples](docs/tutorial/02-customize.md) to add packages, a user and SSH public key, time zone/locale or your own module, and to toggle Tailscale/Docker or change the state label. The tutorial is executed in Linux CI, including a combined customized VHD build. Keep secrets out of the image.

## Publish it to your gallery

1. [Create a dedicated gallery and publishing identity](docs/tutorial/03-publish.md). You run the Bicep bootstrap once in your own subscription.
2. Configure your fork's `image-publish` environment and the listed repository variables. Verify your repository's exact OIDC subject; no client secret is needed.
3. Build your final **main** commit in Actions. Run **Publish image** with that successful CI run ID and the explicit publish opt-in.
4. Expect a replicated, immutable gallery version and a GitHub release named `nixos/<version>` containing its published manifest.

This is public source, not a shared gallery service. Your fork does not inherit an Azure identity or a preconfigured publisher. If your overlay/publication metadata must be confidential, use a private import rather than expecting a private fork of a public repository.

## Deploy a VM from it

Use [the VM walkthrough](docs/04-consuming.md) and [`examples/consumer.bicep`](examples/consumer.bicep). You supply your exact image-version ID, an existing NIC, VM size and your public SSH key; the guide shows the preview, deployment, agent/boot checks and login command. Keep a disposable VM until you have completed your own acceptance tests.

## How the pieces fit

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

## Where to go next

| You want to… | Read |
| --- | --- |
| Build and inspect your first image | [Build tutorial](docs/01-getting-started.md) |
| Learn flake, lock, closure and generation | [Nix primer](docs/02-concepts.md) |
| Add your packages, users and services | [Customization tutorial](docs/tutorial/02-customize.md) |
| Publish your first gallery version | [Publishing tutorial](docs/tutorial/03-publish.md) |
| Deploy and connect to a VM | [VM tutorial](docs/04-consuming.md) |
| Release, roll back or remove resources | [Day-two recipes](docs/05-how-to.md) |
| Diagnose a failure | [Troubleshooting](docs/06-operations.md#troubleshooting-symptom--cause--fix) |
| Understand the design or exact settings | [Architecture](docs/03-architecture.md), [reference](docs/07-reference.md), [security](docs/09-security.md), [decisions](docs/adrs/00-index.md) |

Additional monitoring/security agents are not included. There is a [separate, optional community project](docs/05-how-to.md#community-agent-project-separate-and-optional), not a flake input or a bundled integration.

[Full documentation index](docs/00-index.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT licence](LICENSE) · [Provenance](PROVENANCE.md) · [Code of Conduct](CODE_OF_CONDUCT.md). The licence covers this project's code, not every package assembled into an image.
