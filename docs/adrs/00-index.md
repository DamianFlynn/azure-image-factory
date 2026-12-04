# Architecture decisions

| ADR | Decision |
| --- | --- |
| [0001](0001-public-foundation.md) | Fresh public foundation and honest qualification |
| [0002](0002-native-vhd.md) | Build fixed VHDs from locked NixOS on hosted runners |
| [0003](0003-keyless-publication.md) | Protected OIDC and managed-disk import |
| [0004](0004-persistent-identity.md) | OS-only images and optional consumer-owned identity state |
| [0005](0005-upstream-overlays.md) | Public source of truth with adopter overlays |
| [0006](0006-optional-integrations.md) | Optional overlay access/containers and deferred extra agents |
| [0007](0007-documentation.md) | Numbered architecture, diagrams as code and ADRs |
| [0008](0008-previewable-bootstrap.md) | Preview-evaluable assignment names and explicit nondeleting stack inventory |
| [0009](0009-multi-image-contract.md) | Per-image specs, typed manifests, builder adapters and many-definition gallery |
| [0010](0010-ubuntu-packer.md) | Pinned Ubuntu Packer inputs, scoped connected build plane and bounded cleanup |
| [0011](0011-windows-packer.md) | Windows Server servicing/Sysprep, HTTPS runner-only bootstrap without Key Vault |

Use the [template](template.md); do not renumber or erase accepted decisions. Supersede them with a new record.
