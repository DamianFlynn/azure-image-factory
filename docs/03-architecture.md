# Architecture

## 1. Goals, context and scope

Manage editable per-image specifications with shared catalogue, numeric versioning, typed provenance and protected publication to an adopter's private gallery. The implemented NixOS adapter produces inspectable VHDs without Azure access; future cloud builders have a separate privileged execution boundary. Keep environment configuration outside reusable code. Consumers deploy immutable IDs; they do not compile Nix during VM deployment. This factory is not a fleet manager, compliance certification, Marketplace offer, VM agent-support guarantee or general-purpose Azure landing zone.

```mermaid
flowchart LR
  Dev[Contributor] -->|PR, no Azure| CI[Hosted CI]
  Upstream[Public locked nixpkgs] --> CI
  Admin[Adopter bootstrap operator] -->|reviewed Bicep| Infra[Gallery, UAMI, FIC, RBAC]
  CI --> Artifact[VHD + manifest]
  Maintainer[Repository writer] -->|main dispatch + opt-in| Publish[Protected publish job]
  Artifact --> Publish
  Infra --> Publish
  Publish --> Version[Immutable private gallery version]
  Version --> Consumer[Adopter VM deployment]
```

## 2. Constraints

NixOS and Ubuntu x86_64 Linux Gen2 generalized/Standard-security adapters are implemented; Ubuntu runtime Azure acceptance is pending. Windows is not implemented. Its spec defaults to 32 GiB and drives the flake/verifier; that size is not a factory-wide constant. The shared gallery/spec contract represents other OS/security/architecture combinations without claiming their builders or acceptance. Secure Boot/Trusted Launch and accelerated networking are not qualified. The pin is a specific NixOS 26.05 revision chosen from its public maintained branch at publication preparation, not inherited from a prior binary. GitHub-hosted Linux runners must support KVM and have enough space. Package outputs are fetched from the public Nix cache or built; reproducible **inputs** are claimed, not byte-identical independently built VHD filesystems.

NixOS is not on Microsoft's supported Azure Linux distribution list. Standard upstream cloud-init and Azure Linux agent are present; extra community monitoring/security agents are intentionally not integrated. A [separate public community project](05-how-to.md#community-agent-project-separate-and-optional) is available for independent evaluation, not included in this dependency graph.

## 3. Solution strategy

Use nixpkgs' public Azure image builder for partitioning/Hyper-V drivers/fixed-VHD conversion; newly authored factory configuration selects cloud-init admin defaults, one identity generator and optional persistent data. Separate no-auth builds from privileged publication. Compose versioned public AVM modules for gallery/definition/identity, with native narrowly scoped role resources where appropriate.

## 4. Building blocks

| Path | Responsibility |
| --- | --- |
| `images/*/image.json`, `schemas/` | Per-image contract and typed provenance schemas |
| `scripts/factory.py`, `catalog.py`, `build.py`, `release.py` | Catalogue/validation, safe adapter selection and common version/release policy |
| `flake.nix`, `flake.lock` | NixOS locked build graph and exported image modules |
| `images/nixos/modules/` | Access, identity, login and optional Tailscale/Docker |
| `images/nixos/site.nix` | Adopter-only overlay |
| `images/nixos/build.sh`, `scripts/artifact.py` | Build and fixed-VHD/hash contract |
| `.github/workflows/ci.yml` | Offline guard, Bicep compile, Nix evaluation, hosted VM and VHD artifact |
| `infra/gallery.bicep` | One gallery, many typed definitions, uploader UAMI/FIC, stable per-definition version roles and disk role |
| `scripts/trust-build.py`, `publish.yml` | Main/source/run trust checks and OIDC gate |
| `scripts/publish-managed-disks.py` | Upload, revoke, immutable import, replication and guarded cleanup |

## 5. Runtime view: implemented NixOS build and publication

This fixed-VHD sequence is one adapter, not a requirement that every future builder upload a local disk. A direct-gallery builder must supply its own resource/tool provenance, identity and acceptance. See [builder selection](builders.md) and [adding images](adding-images.md).

```mermaid
sequenceDiagram
  actor Writer
  participant CI as No-auth CI
  participant GH as GitHub artifacts
  participant Gate as Publish verification
  participant ARM as Azure with UAMI
  participant Disk as Temporary upload disk
  Writer->>CI: reviewed main version build
  CI->>CI: evaluate, offline tests, QEMU, fixed VHD
  CI->>GH: compressed VHD and provenance (3 days)
  Writer->>Gate: dispatch + enabled variable
  Gate->>GH: validate same repository, main SHA, workflow, success
  Note over Gate,ARM: protected image-publish environment, only this job requests OIDC
  Gate->>GH: download and verify VHD hashes/lock
  Gate->>ARM: exchange OIDC token
  ARM->>Disk: create and grant 1-hour write access
  Gate->>Disk: AzCopy page-blob upload (URI masked)
  ARM->>Disk: revoke write access
  Gate->>ARM: create gallery version, excluded from latest
  ARM-->>Gate: provisioning + regional replication complete
  Gate->>Disk: delete only confirmed owned unattached source
  Gate->>GH: release with published manifest
```

Failure after data upload retains the source disk after attempting revocation; logs record resource IDs and static/redacted status, not SAS. Failed blank disks are removed only if ownership is confirmed. An ambiguous create timeout is never an authorization to delete an existing disk. Import cannot overwrite versions. A release failure after import does not roll back the gallery version.

## 6. Boot-time identity selection

```mermaid
flowchart TD
  Boot[Boot] --> Mount[Try labelled state mount, no formatting]
  Mount --> Choice{Mounted at selection time?}
  Choice -->|yes| State[State disk identity directory]
  Choice -->|no| OS[OS disk fallback directory]
  State --> Keys[Validate existing keys or generate missing keys once]
  OS --> Keys
  Keys --> Runtime[Root-only runtime links]
  Runtime --> SSH[sshd]
  Runtime --> Agent[waagent uses selected RSA public key]
  Runtime --> TS[Optional tailscaled namespace bind]
  Runtime --> Docker[Optional Docker backend selection]
```

## 7. Deployment view and role model

```mermaid
flowchart TB
  GitHub[GitHub protected environment] -->|OIDC FIC| UAMI[Publisher UAMI]
  subgraph Dedicated resource group
    UAMI -->|disk upload custom role at group scope| Disks[Temporary disks only]
    UAMI -->|version writer at definition scope| Def[Gallery image definition]
    Def --> Ver[Version in one selected region]
  end
  Reader[Consumer principal] -->|Reader on approved version or definition| Ver
  Reader -->|own target deployment permissions| VM[VM, NIC and disks in consumer group]
```

Bootstrap operator, publisher and consumer are different roles. Neither CI publisher nor consumer receives role-assignment rights. The disk role necessarily covers all disks in the dedicated group; tags are cleanup checks, not an Azure authorization boundary. Gallery RBAC is private by default. Cross-tenant use is not established by a source-side Reader role alone; identity recognition/token flow and target region require explicit validation.

## 8. Cross-cutting concepts and quality

Immutable source/run/hash binding, lock integrity, short artifact retention, bounded secret handling, no credential in the Nix store, default-off privileged flow, least privilege and sensitive persistent identity are common concerns. See [security](09-security.md), [reference](07-reference.md) and [operating procedures](06-operations.md).

Quality gates: untrusted/stale runs rejected; fixed-VHD shape/hash verified; no generated local files tracked; reboot preserves fallback and seeded state identity in QEMU; Bicep compiles without authentication. Actual provisioning, regional replication, agent readiness and network ingress on Azure require an adopter acceptance run.

## 9. Decisions

The [ADR index](adrs/00-index.md) records the source-of-truth model, fresh public foundation, native VHD build, managed-disk publication, persistent identity and optional integrations.

## 10. Risks and technical debt

The [bounded Azure qualification](06-operations.md#azure-qualification--2026-12-03) proved managed-disk import, one first boot and guest-agent Ready for its recorded exact source; it did not prove Azure login-level, reboot/replacement or optional-profile acceptance. Hosted VM tests do not emulate Azure IMDS/OVF/agent readiness, live Key Vault enrollment, NSG behavior or gallery service authorization. Optional profile combinations need further hosted/end-to-end coverage. GitHub runner/tool versions and public AVM modules are external dependencies. The release step is not transactionally coupled to Azure import. Cleanup on process cancellation or a lost create response may need an operator. No automated fleet upgrades, backup or teardown is supplied.

## 11. Glossary

**VHD**: fixed virtual disk format accepted for Azure import. **UAMI**: user-assigned managed identity. **FIC**: federated identity credential matching OIDC issuer/audience/subject. **IMDS**: Azure instance metadata service. **Generalized**: deployment-time provisioning rather than captured machine credentials. **State disk**: consumer-owned optional persistent filesystem. **Host key**: machine SSH identity, distinct from an administrator's login public key.
