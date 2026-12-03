# Reference

## Image modules and defaults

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
| OS disk | 32 GiB; max accepted upload contract 64 GiB plus 512-byte footer |
| Login | fastfetch on interactive terminal SSH login only; Starship ASCII-safe with optional Nerd Font config |
| Extra Azure guest agents | none beyond public nixpkgs cloud-init/waagent; optional future module integration intentionally not supplied |

## Bootstrap inputs and outputs

`infra/gallery.bicep` is **resource-group scoped**. Mandatory: `location`, `galleryName`, `imageDefinitionName`, `publishIdentityName`, `githubOidcSubject`, `imagePublisher`. Optional: `imageOffer=nixos`, `imageSku=gen2`, `tags={}`. No default subscription, tenant, region, group or gallery points to any existing estate. Parent group is created by the adopter.

Outputs: `identityClientId`, `identityPrincipalId`, `identityResourceId`, `imageDefinitionId`, `galleryId`. Version-role assignment is definition-scoped; upload assignment is group-scoped. Registry pins: gallery **0.9.5**, image **0.1.0**, user-assigned identity **0.6.0**, all `br/public:avm/res/...` with telemetry disabled. Native ARM role definitions/assignment are not disguised as AVM modules. No storage account or snapshot is part of bootstrap.

## GitHub configuration

| Repository variable | Meaning |
| --- | --- |
| `IMAGE_FACTORY_PUBLISH_ENABLED` | Must equal `true`; absent/false makes publish inert |
| `AZURE_CLIENT_ID` | Adopter publisher UAMI client ID |
| `AZURE_TENANT_ID` | Adopter identity tenant |
| `AZURE_SUBSCRIPTION_ID` | Adopter target subscription |
| `IMAGE_RESOURCE_GROUP` | Dedicated factory group |
| `IMAGE_GALLERY_NAME` | Adopter gallery |
| `IMAGE_DEFINITION_NAME` | Matching Linux V2 generalized definition |
| `IMAGE_LOCATION` | One replication region |

Environment: `image-publish`, main-only, reviewer protection where available. No repository secrets required. CI input `version`: three numeric components (PR builds use `0.0.<run_number>` and are never publishable). Publication inputs: `enablePublish` default false plus successful current-main `buildRunId`. CI's default token is read-only; publication's privileged job alone receives contents write/actions read/id-token write.

## Tags and enrollment

Bootstrap resource `tags` are adopter-supplied. Temporary upload disks use `image-factory-temporary=true` and `publish-run=<workflow run ID>`; these are code ownership conventions, not a cloud access boundary. Change conventions only with cleanup tests.

Optional VM tags `factory-tailscale-secret-uri` and `factory-tailscale-identity-client-id` select the guest's own Key Vault secret and attached UAMI. They do not refer to the GitHub identity. No Tailscale auth key, tailnet name, address, email or endpoint is baked in. Endpoint restrictions and bounded enrollment are in `tailscale-enroll.py`.

## Artifact and release contract

`nixos-image` (three days) contains `os.vhd.gz` and JSON manifest. Manifest schema 1 records version, source repository/commit/build run, architecture, generation/security/osState, no data disk, state label, flake-lock SHA256, nixpkgs revision, Nix version and per-disk name/LUN/size/virtual size/SHA256. `os.vhd` has `lun=null`; arbitrary paths/archives are never extracted. Decompression is bounded by the disk size contract and content hashes are checked before Azure login.

Publication adds exact `galleryImageVersionId`, region, replication result/profile, source disk IDs, build/publish run links and import route. GitHub release tag is `nixos/<version>`, targeted at the trusted source commit; only the manifest is attached. Source disks are deleted after completed replication and confirmed ownership. `publication-status` artifact (seven days) holds sanitized status/manifest, not credentials. The build VHD is not automatically distributed as a release asset.
