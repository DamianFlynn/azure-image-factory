# Public implementation sources

The new image/build foundation was authored from public interfaces and documentation rather than a private inherited implementation. Public nixpkgs is pinned to `02c2b5b48355961ddce5bb2b7d5dd1a56449ed65` (NixOS 26.05 branch snapshot selected on 2026-12-03); its NAR hash is in `flake.lock`. This is a separate baseline requiring its own Azure qualification.

- [NixOS manual](https://nixos.org/manual/nixos/stable/): module system, VM tests and configuration.
- [Pinned public Azure image module](https://github.com/NixOS/nixpkgs/blob/02c2b5b48355961ddce5bb2b7d5dd1a56449ed65/nixos/modules/virtualisation/azure-image.nix): V2/EFI, fixed VHD conversion and image disk-size interface.
- [Pinned Azure common module](https://github.com/NixOS/nixpkgs/blob/02c2b5b48355961ddce5bb2b7d5dd1a56449ed65/nixos/modules/virtualisation/azure-common.nix): Hyper-V modules, cloud-init/network and agent integration.
- [cloud-init Azure datasource](https://cloudinit.readthedocs.io/en/latest/reference/datasources/azure.html): Azure provisioning metadata and identity.
- [cloud-init SSH module](https://cloudinit.readthedocs.io/en/latest/reference/modules.html#ssh): host-key generation/deletion settings.
- [Azure Linux agent](https://github.com/Azure/WALinuxAgent): provisioning and host-key path settings; package code is supplied by public nixpkgs, not vendored here.
- [Supported Linux distributions on Azure](https://learn.microsoft.com/en-us/azure/virtual-machines/linux/endorsed-distros): support limits; NixOS is not a supported distribution.
- [Upload a VHD using direct upload](https://learn.microsoft.com/en-us/azure/virtual-machines/linux/disks-upload-vhd-to-managed-disk-cli): temporary disk grant/upload/revoke.
- [Create an image in a gallery](https://learn.microsoft.com/en-us/azure/virtual-machines/image-version): image-definition/version concepts.
- [Gallery sharing](https://learn.microsoft.com/en-us/azure/virtual-machines/share-gallery): private RBAC vs direct/community sharing.
- [GitHub OIDC subject reference](https://docs.github.com/en/actions/reference/security/oidc): environment and immutable subject formats.
- [GitHub OIDC to Azure](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-azure): federated identity exchange.
- [Public AVM gallery](https://github.com/Azure/bicep-registry-modules/tree/avm/res/compute/gallery/0.9.5/avm/res/compute/gallery), [image definition](https://github.com/Azure/bicep-registry-modules/tree/avm/res/compute/gallery/image/0.1.0/avm/res/compute/gallery/image), and [UAMI](https://github.com/Azure/bicep-registry-modules/tree/avm/res/managed-identity/user-assigned-identity/0.6.0/avm/res/managed-identity/user-assigned-identity): referenced public modules, not copied implementation.

Documentation links can evolve; code/lock and pinned module sources define the delivered interfaces. These links do not imply endorsement or an Azure support commitment for this project.
