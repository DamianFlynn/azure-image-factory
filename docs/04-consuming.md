# Deploy a VM from your image

You need the `galleryImageVersionId` from your [published manifest](tutorial/03-publish.md). This walkthrough creates a disposable VM using [examples/consumer.bicep](../examples/consumer.bicep). Start without Tailscale, Docker or a data disk so you can prove the base image first.

## 1. Set the deployment values

Use the same authenticated operator shell as the publishing tutorial, or set `SUBSCRIPTION` and `LOCATION` again. Choose a **new consumer group**, separate from the publisher's disk-upload group.

```bash
export CONSUMER_GROUP='<new-disposable-consumer-group>'
export VM='nixos-test'
export VM_SIZE='Standard_D2s_v5'
export IMAGE_VERSION_ID='<galleryImageVersionId-from-your-reviewed-release>'
```

Use a region where that version has completed replication, and a size available to you that supports x86_64 Gen2. The example uses Standard security, Secure Boot off, no extensions and `ImageDefault` patching. Do not select Trusted Launch or encryption-at-host without separately qualifying them. Your deployment principal needs Reader on the source image and normal VM/network/disk deployment rights in the consumer group; see the [one permissions table](tutorial/03-publish.md#1-gather-the-tools-and-permissions).

## 2. Prepare your administrator public key

Use your existing public key, or generate a new protected one on your workstation:

```bash
ssh-keygen -t ed25519 -f "$HOME/.ssh/image-factory"
export SSH_PUBLIC_KEY=$(cat "$HOME/.ssh/image-factory.pub")
```

Choose a passphrase when prompted. Do not overwrite an existing key. Only the `.pub` content goes to Azure. Keep the private key on your workstation.

## 3. Supply a NIC with working outbound access

If you already have a suitable NIC in the consumer group, set its resource ID and skip the sample network below:

```bash
export NETWORK_INTERFACE_ID='<your-existing-NIC-resource-ID>'
```

The NIC needs DHCP, DNS and outbound access to Azure endpoints, plus an NSG denying unsolicited inbound. A private subnet without NAT, a public IP or another explicit egress route will not work.

For a standalone disposable example, [consumer-network.bicep](../examples/consumer-network.bicep) creates a VNet/subnet, restrictive NSG, NIC and Standard static public IP for explicit outbound. Inbound is denied, including SSH. It uses `10.80.0.0/24`; choose different space if that conflicts with your environment.

```bash
az group create --subscription "$SUBSCRIPTION" --name "$CONSUMER_GROUP" --location "$LOCATION"
az deployment group what-if --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --name consumer-network-review --template-file examples/consumer-network.bicep \
  --parameters prefix="$VM" location="$LOCATION"
```

Expect only intended new network resources in that group. After reviewing them:

```bash
az deployment group create --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --name consumer-network --template-file examples/consumer-network.bicep \
  --parameters prefix="$VM" location="$LOCATION"
export NETWORK_INTERFACE_ID=$(az deployment group show --subscription "$SUBSCRIPTION" \
  --resource-group "$CONSUMER_GROUP" --name consumer-network --query properties.outputs.networkInterfaceId.value -o tsv)
```

Expect deployment `Succeeded` and a NIC resource ID. No inbound Allow rule has been created. The public IP still bills while the VM is deallocated.

## 4. Preview the VM

```bash
az deployment group what-if --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --name consumer-vm-review --template-file examples/consumer.bicep \
  --parameters imageVersionId="$IMAGE_VERSION_ID" networkInterfaceId="$NETWORK_INTERFACE_ID" \
  name="$VM" location="$LOCATION" vmSize="$VM_SIZE" sshPublicKey="$SSH_PUBLIC_KEY"
```

| Parameter | What it means |
| --- | --- |
| `imageVersionId` | Full immutable gallery version ID, never `latest` |
| `networkInterfaceId` | Existing NIC in this consumer group |
| `name` | New VM/computer name; the OS disk is named `<name>-os` |
| `location` | Region matching the image replica |
| `vmSize` | Available x64 Gen2 size with adequate RAM |
| `sshPublicKey` | OpenSSH public key text, not a path or private key |
| `adminUsername` | Defaults to `sysadmin`; keep this for your first test |

Expect VM/OS-disk creation with no unrelated Modify/Delete, no new inbound Allow and no unsupported changes. Existing resources may be shown as unchanged/Ignore. If the preview is not what you intended, stop.

## 5. Deploy once and wait for first boot

```bash
az deployment group create --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --name consumer-vm --template-file examples/consumer.bicep \
  --parameters imageVersionId="$IMAGE_VERSION_ID" networkInterfaceId="$NETWORK_INTERFACE_ID" \
  name="$VM" location="$LOCATION" vmSize="$VM_SIZE" sshPublicKey="$SSH_PUBLIC_KEY"
az vm get-instance-view --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --name "$VM" --query '{state:statuses,agent:vmAgent,guest:osName,version:osVersion}'
az vm boot-diagnostics get-boot-log --subscription "$SUBSCRIPTION" \
  --resource-group "$CONSUMER_GROUP" --name "$VM"
```

Expect provisioning `Succeeded`, `PowerState/running`, guest OS `nixos` and the agent `Ready`/“Guest Agent is running”. In serial output, look for `factory-host-identity: ready` and cloud-init completion. The qualification first observed Ready about 108 seconds after VM creation; that is one polling-bound measurement, not a guarantee. Allow up to 15 minutes, then use [symptom/cause/fix troubleshooting](06-operations.md#troubleshooting-symptom--cause--fix).

Missing optional `/srv/state` can show dependency warnings followed by successful OS-disk fallback. It must not be mistaken for a mandatory boot failure. Keep boot logs private: they can contain identifiers and key fingerprints.

**Evidence boundary:** OS-only import, first boot and guest-agent Ready were exercised on Azure. The actual qualification consumer used an adopter-managed published pattern, not an apply of these native examples. Both examples compile in CI; the new sample-network deployment and commands above are not a fresh Azure execution. Azure login, sudo, reboot/state persistence, Docker and Tailscale acceptance remain for you to perform. [Full boundary](06-operations.md#azure-qualification--2026-12-03).

## 6. Open only your trusted SSH route and log in

Agent readiness does not require opening inbound SSH. Once it is healthy, use your existing private management route. If using the sample public IP, add a temporary SSH Allow from **your current public IPv4 /32 only**:

```bash
export ADMIN_CIDR='<your-trusted-public-IPv4>/32'
az network nsg rule create --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --nsg-name "${VM}-nsg" --name ssh-from-admin --priority 1000 \
  --direction Inbound --access Allow --protocol Tcp --source-address-prefixes "$ADMIN_CIDR" \
  --source-port-ranges '*' --destination-address-prefixes '*' --destination-port-ranges 22
export VM_IP=$(az network public-ip show --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --name "${VM}-pip" --query ipAddress -o tsv)
ssh -i "$HOME/.ssh/image-factory" "sysadmin@$VM_IP"
```

The first SSH connection asks you to trust a host fingerprint. Confirm it through your independently trusted management/recovery channel; do not disable host-key checking to silence the prompt. Automated initial host-key trust is not supplied by this repository.

In the guest, check:

```bash
sudo -n true
hostname
systemctl --failed
cloud-init status --long
```

Expect sudo without a password, the VM's provisioned hostname and completed cloud-init. Investigate failed units, including whether any are only the documented optional-state dependencies. Root/password SSH should not work. These are acceptance instructions, not a claim that Azure login was already tested.

After leaving the guest, close the temporary SSH rule:

```bash
az network nsg rule delete --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --nsg-name "${VM}-nsg" --name ssh-from-admin
```

## 7. Stop compute when finished

```bash
az vm deallocate --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" --name "$VM"
az vm get-instance-view --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --name "$VM" --query 'statuses[].code' -o tsv
```

Expect `PowerState/deallocated`. Disks, gallery storage and public IPs still bill. A separate reviewed auto-shutdown schedule is a useful backstop, not a substitute for checking deallocation. Follow [teardown](05-how-to.md#tear-down-safely) when retention is no longer needed.

## Optional state

The VM example attaches no data disk. To retain identity across OS replacement, independently prepare and attach a consumer-owned ext4 disk labelled `factory-state` (or your configured label), typically at LUN 0, with retention/detach semantics. The label selects `/srv/state`; the image never formats it.

Stop identity/container writers and take a backup before migration. Copy the complete selected directories with ownership and restrictive permissions, confirm the expected persistent mount, then reboot with a recovery route. A new empty labelled disk does not migrate old keys automatically. Do not clone a live overlay identity, copy only a public host key or format an unverified device. Detailed [identity behavior](02-concepts.md#identity-is-selected-once-per-boot) explains late mounts and fallback.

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

**Next: [Cut a version, roll back and other day-two tasks](05-how-to.md).**
