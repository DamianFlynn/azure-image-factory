# Consume an immutable image version

## Authorization and prerequisites

Read `galleryImageVersionId` from a reviewed release manifest and independently confirm version provisioning and regional replication. Give the consumer deployment principal **Reader** on that version (or its definition if it needs discovery), plus its ordinary VM/disk/NIC deployment rights in the **target** group and permission to use the existing NIC. It needs no publisher/upload/storage role. Microsoft recommends gallery-level RBAC for discovery UX; narrower explicit-ID access needs validation for your deployment tool. Cross-tenant identities need a separately tested authorization flow; do not assume target-tenant credentials can read a source-tenant gallery.

Use a new disposable VM, a compatible x64 Gen2 size, Standard security, an existing NIC with an NSG allowing SSH only from a trusted source/private route, and working DHCP/outbound access to required Azure and package endpoints. Password/root SSH is disabled. Do not select Trusted Launch or enable Secure Boot as a shortcut.

```mermaid
sequenceDiagram
  participant Deploy as Consumer deployment principal
  participant Gallery as Source private gallery
  participant VM as New VM in target group
  participant State as Optional retained labelled disk
  Deploy->>Gallery: read exact version with Reader
  Deploy->>VM: imageReference.id + admin public key + NIC
  VM->>VM: Azure cloud-init provisioning
  VM->>State: attempt labelled mount, never format
  VM->>VM: select identity and start SSH/agent
  Note over VM: this public image needs its own Azure acceptance run
```

[examples/consumer.bicep](../examples/consumer.bicep) creates only a VM and its OS disk, detaching the OS/NIC on VM deletion. Supply `imageVersionId`, `networkInterfaceId`, `name`, `location`, `vmSize` and `sshPublicKey` from your own deployment parameters. Do not use `latest`; do not commit your estate's filled-in parameter files upstream.

## Optional state

The example intentionally attaches no data disk. To retain identity across OS replacement, attach your consumer-owned preformatted ext4 disk (conventionally LUN 0) labelled `factory-state`. The label, not a Linux device letter, selects `/srv/state`. Format **only a separately confirmed new empty consumer disk**, in your reviewed storage provisioning process; this repository never runs that destructive operation on Azure. Ensure there is only one matching filesystem label. Set data disk deletion behavior to retain/detach.

Existing hosts must stop SSH/overlay/container writers and take a backup before moving identity or Docker state. Copy the complete selected directories with ownership and restrictive permissions, confirm the mount is the expected persistent disk, and reboot under a recovery channel. Do not clone a live overlay identity, copy only a public SSH host key, or assume mounting a blank disk migrates identity automatically. A new empty labelled disk on a subsequent boot will select a new identity unless deliberately preseeded.

## Acceptance checklist (not already performed for you)

- Azure VM provisioning reaches `Succeeded`; agent is Ready, reports correct guest name and no repeated wait-for-host-key errors.
- Cloud-init maps your requested administrator and public key; key-only SSH works and root/password login fails. Check trusted fingerprint out-of-band before accepting SSH.
- Hostname matches VM provisioning metadata, `systemctl --failed` is empty, DNS/outbound HTTPS work, noninteractive SSH/SCP emits no fastfetch banner.
- Without state, boot succeeds and fallback survives reboot. With labelled state, keys are selected there, survive reboot and survive OS replacement with the same retained disk.
- If enabled, Tailscale joins only the intended tailnet, then reuses existing state without a new key; Azure/VNet SSH ingress is denied as designed. Exercise bad/missing bootstrap tags without leaking secrets.
- If enabled, Docker uses the expected backend, persistent volumes survive replacement, and published ports remain inaccessible on ordinary interfaces, including after firewall reload/restart.
- Record source/lock/VHD hashes, exact version, region, measured timings and limitations in your private acceptance record. Deallocate/delete the disposable test resources under your normal approval process; retained disks continue billing.
