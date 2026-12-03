# Consume an immutable image version

## Authorization and prerequisites

Read `galleryImageVersionId` from a reviewed release manifest and independently confirm version provisioning and regional replication. Give the consumer deployment principal **Reader** on that version (or its definition if it needs discovery), plus its ordinary VM/disk/NIC deployment rights in the **target** group and permission to use the existing NIC. It needs no publisher/upload/storage role. Microsoft recommends gallery-level RBAC for discovery UX; narrower explicit-ID access needs validation for your deployment tool. Cross-tenant identities need a separately tested authorization flow; do not assume target-tenant credentials can read a source-tenant gallery.

Use a new disposable VM, a compatible x64 Gen2 size, Standard security, an existing NIC and working DHCP/outbound access to required Azure and package endpoints. For a first **no-login** proof, deny all unsolicited inbound; do not open SSH just to collect boot evidence. A later login test needs SSH only from a trusted source/private route or a separately qualified overlay. Keep extensions off, patch/assessment mode `ImageDefault`, and encryption-at-host off unless that subscription capability is already enabled and approved. Password/root SSH is disabled. Do not select Trusted Launch or enable Secure Boot as a shortcut.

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
  Note over VM: each adopter/binary needs its own acceptance run
```

[examples/consumer.bicep](../examples/consumer.bicep) creates only a VM and its OS disk, detaching the OS/NIC on VM deletion. Supply `imageVersionId`, `networkInterfaceId`, `name`, `location`, `vmSize` and `sshPublicKey` from your own deployment parameters. Do not use `latest`; do not commit your estate's filled-in parameter files upstream.

## Optional state

The example intentionally attaches no data disk. To retain identity across OS replacement, attach your consumer-owned preformatted ext4 disk (conventionally LUN 0) labelled `factory-state`. The label, not a Linux device letter, selects `/srv/state`. Format **only a separately confirmed new empty consumer disk**, in your reviewed storage provisioning process; this repository never runs that destructive operation on Azure. Ensure there is only one matching filesystem label. Set data disk deletion behavior to retain/detach.

Existing hosts must stop SSH/overlay/container writers and take a backup before moving identity or Docker state. Copy the complete selected directories with ownership and restrictive permissions, confirm the mount is the expected persistent disk, and reboot under a recovery channel. Do not clone a live overlay identity, copy only a public SSH host key, or assume mounting a blank disk migrates identity automatically. A new empty labelled disk on a subsequent boot will select a new identity unless deliberately preseeded.

## No-login first-boot evidence

Enable managed boot diagnostics (the native example does so). Preview the consumer deployment: only intended Creates in its dedicated group, with existing unrelated resources left untouched, no unexpected Modify/Delete/Unsupported and no unsolicited inbound Allow. Deploy once, then use control-plane reads with an explicit subscription and your approved isolated CLI context:

```sh
az vm get-instance-view --subscription <subscription-id> --resource-group <test-group> --name <test-vm>
az vm boot-diagnostics get-boot-log --subscription <subscription-id> --resource-group <test-group> --name <test-vm>
```

Bound collection to fifteen minutes; record provisioning state, guest-agent status/time, guest OS/version/computer name, static identity readiness and any failed/dependency messages. Keep raw logs private: serial output can contain identifiers and public-key fingerprints. Some CLI versions render serial bytes as a literal; see [troubleshooting](06-operations.md#troubleshooting-symptom--cause--fix). Use a separate reviewed shutdown schedule with notifications disabled as a cost backstop, then explicitly deallocate and verify `PowerState/deallocated` after evidence. Retained disks, gallery replicas and public IPs still bill; leave teardown to an approved operator action. These reads establish no login-level acceptance.

The [first maintainer qualification](06-operations.md#azure-qualification--2026-12-03) used an adopter-managed consumer deployment with the same exact-version contract. `examples/consumer.bicep` is compiled in CI; that proof does not claim an Azure apply of every consumer implementation.

## Acceptance checklist (not already performed for you)

- Azure VM provisioning reaches `Succeeded`; agent is Ready, reports correct guest name and no repeated wait-for-host-key errors.
- Cloud-init maps your requested administrator and public key; key-only SSH works and root/password login fails. Check trusted fingerprint out-of-band before accepting SSH.
- Hostname matches VM provisioning metadata, `systemctl --failed` is empty, DNS/outbound HTTPS work, noninteractive SSH/SCP emits no fastfetch banner.
- Without state, boot succeeds and fallback survives reboot. With labelled state, keys are selected there, survive reboot and survive OS replacement with the same retained disk.
- If enabled, Tailscale joins only the intended tailnet, then reuses existing state without a new key; Azure/VNet SSH ingress is denied as designed. Exercise bad/missing bootstrap tags without leaking secrets.
- If enabled, Docker uses the expected backend, persistent volumes survive replacement, and published ports remain inaccessible on ordinary interfaces, including after firewall reload/restart.
- Record source/lock/VHD hashes, exact version, region, measured timings and limitations in your private acceptance record. Deallocate/delete the disposable test resources under your normal approval process; retained disks continue billing.
