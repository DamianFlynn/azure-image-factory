# Reference

## Catalogue and adapter contracts

The spec schema is [image.schema.json](../schemas/image.schema.json), the manifest schema is [manifest.schema.json](../schemas/manifest.schema.json). `catalog.py list/show/validate/definitions/parameters/select/definition/tag/verify-manifest` exposes common policy. `scripts/build.py --image <id> --version <version>` dispatches no-auth preparation: NixOS produces its VHD, Ubuntu produces `packer-inputs-v1` data after offline validation. Only protected publication executes Ubuntu's connected Packer VM/image build. See [adding images](adding-images.md) and [builders/licensing](builders.md).

## NixOS modules and defaults

| Setting | Default / contract |
| --- | --- |
| Flake package | `packages.x86_64-linux.default`, OS-only fixed VHD |
| Image configuration | `nixosConfigurations.azure` |
| Exported modules | `nixosModules.default` (guest policy); `.azure` (public Azure image builder + guest policy + site overlay) |
| `imageFactory.stateLabel` | `factory-state`, ext4, 1–16 ASCII alphanumeric/underscore/hyphen characters |
| `imageFactory.tailscale.enable` | false; optional module is conditional and no private flake is referenced |
| `imageFactory.docker.enable` | false; root-equivalent admin group and overlay-only forwarded ingress when enabled |
| Administrator | fallback `sysadmin`, Azure default-user mapping, public-key only; passwordless sudo |
| SSH/firewall | default guest TCP22; adopter must restrict Azure NSG. Tailscale profile allows TCP22 only on tailscale0. |
| State mount | optional `/srv/state`, label-based, nofail, 5-second device timeout, never formats |
| Identity | persistent state if mounted at selection, otherwise OS fallback; root-only runtime links |
| Generation/security | x86_64, Linux Generalized, V2, Standard (not Trusted Launch) |
| OS disk | `images/nixos/image.json` → `osDiskGiB`, default 32; flake and verifier require this exact size plus a 512-byte footer. Shared schema bound is 1–4095 GiB, not a promise of builder capacity/support. |
| Login | fastfetch on interactive terminal SSH login only; Starship ASCII-safe with optional Nerd Font config |
| Extra Azure guest agents | none beyond public nixpkgs cloud-init/waagent; optional future module integration intentionally not supplied |

## Bootstrap inputs and outputs

`infra/gallery.bicep` is **resource-group scoped**. Mandatory: `location`, `galleryName`, nonempty `imageDefinitions`, `publishIdentityName`, `githubOidcSubject`. Optional: `tags={}`, `existingGallery=false`, `manageDiskPublisher=true`. Definitions-only append stacks set the latter flags true/false respectively and do not touch an existing gallery or fixed-VHD publisher. Generate the definition array with `python3 scripts/catalog.py parameters`; each object has name/publisher/offer/SKU, OS type/state, architecture, generation, security type and `diskUploader`. No default subscription, tenant, region, group or gallery points to any existing estate. Parent group is created by the adopter.

Outputs: `identityClientId`, `identityPrincipalId`, `identityResourceId`, `imageDefinitionIds`, `versionRoleIds`, `galleryId`. Legacy `imageDefinitionId` means the first definition only. Each definition gets a stable version-writer role; only disk-upload definitions receive this publisher's assignment. Upload assignment is group-scoped. The three version actions are definition read, version read and version write; five disk actions are read, write, delete, beginGetAccess/action and endGetAccess/action. Registry pins: gallery **0.9.5**, image **0.1.0**, user-assigned identity **0.6.0**, all `br/public:avm/res/...` with telemetry disabled. Native ARM role definitions/assignment are not disguised as AVM modules. No storage account or snapshot is part of bootstrap.

## GitHub configuration

| Repository variable | Meaning |
| --- | --- |
| `IMAGE_FACTORY_PUBLISH_ENABLED` | Must equal `true`; absent/false makes publish inert |
| `AZURE_CLIENT_ID` | Adopter publisher UAMI client ID |
| `AZURE_TENANT_ID` | Adopter identity tenant |
| `AZURE_SUBSCRIPTION_ID` | Adopter target subscription |
| `IMAGE_RESOURCE_GROUP` | Dedicated factory group |
| `IMAGE_GALLERY_NAME` | Adopter gallery |
| `IMAGE_LOCATION` | One replication region |
| `PACKER_AZURE_CLIENT_ID` | Separate Ubuntu build UAMI, never falls back to the NixOS client |
| `PACKER_BUILD_RESOURCE_GROUP` | Exclusive initially empty temporary Packer group, separate from gallery/identity group |

Environment: `image-publish`, main-only, reviewer protection where available. No repository secrets required. Both workflows accept `image` (default `nixos`). CI input `version`: three canonical numeric components, each ≤2147483647 (PR builds use `0.0.<run_number>` and are never publishable). Publication inputs also include `enablePublish` default false plus successful current-main `buildRunId`, and Ubuntu-only `exerciseFailure=false` for an intentional post-SSH/pre-capture failure. Publications are globally serialized per adopter to protect the exclusive build group. The definition is derived from the selected spec. CI's default token is read-only; publication's privileged job alone receives contents write/actions read/id-token write.

## Tags and enrollment

Bootstrap resource `tags` are adopter-supplied. Temporary upload disks use `image-factory-temporary=true` and `publish-run=<workflow run ID>`; these are code ownership conventions, not a cloud access boundary. Change conventions only with cleanup tests.

Optional VM tags `factory-tailscale-secret-uri` and `factory-tailscale-identity-client-id` select the guest's own Key Vault secret and attached UAMI. They do not refer to the GitHub identity. No Tailscale auth key, tailnet name, address, email or endpoint is baked in. Endpoint restrictions and bounded enrollment are in `tailscale-enroll.py`.

## Artifact and release contract

`image-<id>` (three days; currently `image-nixos`) contains adapter output and JSON manifest. Schema 2 shares image/version, source repository/commit/build run, spec SHA-256, builder, architecture, generation/security/state and disk contract. `builderDetails` holds Nix's state label, flake-lock SHA-256, nixpkgs revision and Nix version; other adapters need their own metadata. A `fixed-vhd` artifact has per-disk name/LUN/size/virtual size/SHA-256; an Ubuntu `azure-gallery-version` capture has no fabricated local disk/hash. `os.vhd` has `lun=null`; arbitrary paths/archives are never extracted. Decompression is bounded by the disk size contract and content hashes are checked before Azure login.

Publication adds exact `galleryImageVersionId`, region, replication result/profile, source disk IDs, build/publish run links and import route. GitHub release tag is `<image>/<version>`, targeted at the trusted source commit; only the manifest is attached. Source disks are deleted after completed replication and confirmed ownership. `publication-status` artifact (seven days) holds sanitized status/manifest, not credentials. The build VHD is not automatically distributed as a release asset. Ubuntu's CI artifact contains `request.json`, not a disk/manifest or built image. Its publisher revalidates exact source/spec/tool/script hashes, uses the scoped Packer identity and records a cloud-capture manifest only after real replication. See [the full Ubuntu build/cleanup contract](images/ubuntu.md).
