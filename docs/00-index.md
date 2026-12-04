# Documentation

## Follow the tutorial

Start with the catalogue, then follow an implemented image. NixOS can be built/customized without an Azure login; [Ubuntu](images/ubuntu.md) and [Windows Server](images/windows.md) have executable no-auth Packer validation, but building each VM/image requires the protected adopter action and its scoped Azure identity. [AVD](avd-next-spec.md) remains a separate future spec, not an implemented image.

1. [Choose your image](01-getting-started.md), then [build NixOS](images/nixos.md): Actions or a Linux builder, VHD inspection, interactive fixture and file tour.
2. [Learn the few Nix terms](02-concepts.md): flake, lock file, module, closure and generation.
3. [Make it yours](tutorial/02-customize.md): tested packages, users/public keys, locale, optional services, state label and module examples.
4. [Publish to your gallery](tutorial/03-publish.md): permissions, OIDC, Bicep bootstrap, workflow and independent confirmation.
5. [Deploy and connect to a VM](04-consuming.md): NIC, exact version, preview, agent checks, SSH and deallocation.
6. [Day two](05-how-to.md): new versions, rollback, a second definition and teardown.

## Look something up

| Guide | Purpose |
| --- | --- |
| [Adding images](adding-images.md) | Specification, adapter, tests, many-definition bootstrap and migration |
| [Builders and licensing](builders.md) | Nix, selected Packer route and licence/capability boundaries |
| [Architecture](03-architecture.md) | Context, constraints, building blocks, runtime and deployment diagrams |
| [Operations and troubleshooting](06-operations.md) | Symptom/cause/fix, test coverage and exact Azure evidence boundary |
| [Reference](07-reference.md) | Options, variables, parameters, tags and output contract |
| [Contributing](08-contributing.md) | Change workflow, CI and documentation execution |
| [Security](09-security.md) | Trust boundaries and responsible disclosure |
| [Decisions](adrs/00-index.md) | Why the factory is designed this way |

Precision diagrams are Mermaid source embedded in Markdown. The [hero](assets/hero.png) is illustrative; its [generation record](assets/hero.md) describes the visual direction. [Public sources](sources.md) anchor implementation choices. [Validation](06-operations.md#validation-scope) separates Linux-hosted checks from Azure qualification.
