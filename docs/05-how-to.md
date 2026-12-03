# Day two: release, roll back and clean up

Use the variables from the [publishing tutorial](tutorial/03-publish.md). These recipes are operator instructions, not automatic fleet management.

## Cut a version

1. Merge your tested change and choose an unused numeric version, for example `0.1.1`.
2. Build main:

```bash
export VERSION='0.1.1'
gh workflow run ci.yml --repo "$REPOSITORY" --ref main -f version="$VERSION"
gh run list --repo "$REPOSITORY" --workflow ci.yml --branch main --event workflow_dispatch --limit 3
```

3. Wait for all five checks, inspect the manifest and record the successful run ID.
4. Open the gate and publish that run within three days:

```bash
export BUILD_RUN_ID='<reviewed-successful-current-main-run-ID>'
gh variable set IMAGE_FACTORY_PUBLISH_ENABLED --repo "$REPOSITORY" --body true
gh workflow run publish.yml --repo "$REPOSITORY" --ref main -f enablePublish=true -f buildRunId="$BUILD_RUN_ID"
```

Expect a new immutable version and `nixos/0.1.1` release. Rebuild if main moved; do not overwrite a version or use a workflow rerun as a new release. Use patch numbers for compatible changes, minor numbers for breaking changes while 0.x. Repeat the [independent confirmation](tutorial/03-publish.md#11-confirm-the-result-independently) before promoting consumers.

## Add another image definition

For a second **NixOS profile with the same Linux x64 V2 Standard OS-only contract**, use another definition name in the same gallery. For example, keep your old definition while starting `nixos-tools`:

```bash
export DEFINITION='nixos-tools'
az deployment group what-if --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --name second-definition-review --template-file infra/gallery.bicep \
  --parameters location="$LOCATION" galleryName="$GALLERY" imageDefinitionName="$DEFINITION" \
  publishIdentityName="$IDENTITY" githubOidcSubject="$OIDC_SUBJECT" imagePublisher="$PUBLISHER"
```

Review the new definition and its narrow version-writer role/assignment. This reuses the gallery, publisher and upload role; do not accept unrelated changes. Apply to the existing bootstrap stack:

```bash
az stack group create --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --name image-bootstrap --template-file infra/gallery.bicep \
  --parameters location="$LOCATION" galleryName="$GALLERY" imageDefinitionName="$DEFINITION" \
  publishIdentityName="$IDENTITY" githubOidcSubject="$OIDC_SUBJECT" imagePublisher="$PUBLISHER" \
  --action-on-unmanage detachAll --deny-settings-mode none --yes
gh variable set IMAGE_DEFINITION_NAME --repo "$REPOSITORY" --body "$DEFINITION"
```

The previous definition and its role resources are **detached and retained**, not deleted, because this single-definition stack now inventories the new one. Record both inventories; do not mistake the stack for a multi-definition reconciler. Build the desired site profile on main, then cut/publish a version using the recipe above. Expect the new definition ID in the published manifest. Switching the repository variable changes the publication destination, not the operating system being built.

A different OS, architecture or disk contract needs a separate builder, tests and publisher validation; these commands do not turn this factory into a Windows/Ubuntu builder. This second-definition update is guidance, not an exercised Azure qualification.

## Update nixpkgs or public modules

Change the full revision in `flake.nix` after reviewing public upstream changes, regenerate `flake.lock` on a trusted Linux Nix runner, and commit both together. Use `nix flake lock` only during an intentional update; production builds use `--no-update-lock-file`. Pin changes alter software and invalidate claims made for older binaries. Re-run hosted tests and a new VHD build; Azure requalification is required for promotion. Public AVM versions are explicit registry tags; change them in a dedicated reviewed PR, compile and review a fresh preview before applying.

## Roll back a consumer

Use a previously qualified **exact** image-version ID. The safest first exercise is side-by-side: prepare a new NIC using the [VM guide](04-consuming.md#3-supply-a-nic-with-working-outbound-access), then create a new VM from the older image:

```bash
export PREVIOUS_IMAGE_VERSION_ID='<previous-qualified-version-ID>'
export ROLLBACK_VM='<new-rollback-VM-name>'
export ROLLBACK_NIC_ID='<new-NIC-in-your-consumer-group>'
az deployment group what-if --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --name rollback-review --template-file examples/consumer.bicep \
  --parameters imageVersionId="$PREVIOUS_IMAGE_VERSION_ID" networkInterfaceId="$ROLLBACK_NIC_ID" \
  name="$ROLLBACK_VM" location="$LOCATION" vmSize="$VM_SIZE" sshPublicKey="$SSH_PUBLIC_KEY"
az deployment group create --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" \
  --name rollback-vm --template-file examples/consumer.bicep \
  --parameters imageVersionId="$PREVIOUS_IMAGE_VERSION_ID" networkInterfaceId="$ROLLBACK_NIC_ID" \
  name="$ROLLBACK_VM" location="$LOCATION" vmSize="$VM_SIZE" sshPublicKey="$SSH_PUBLIC_KEY"
```

Review the preview before the apply. Expect a new OS disk, not a mutation of either gallery version. Validate the agent, login and workloads before switching traffic or removing the original VM. A new OS-only VM has new SSH host keys.

For stateful rollback, snapshot/backup and stop writers first; preserve the data disk and its recovery route. Do not attach the same live identity/data to two running hosts. The minimal example does not automate that migration, and old software may not understand a newer state schema. A data restore rehearsal is still your responsibility.

## Rotate the publishing identity

First set `IMAGE_FACTORY_PUBLISH_ENABLED=false`. An administrator creates a new dedicated UAMI/FIC and the same two narrow assignments (using a reviewed parameterized Bicep deployment), verifies the protected-environment subject and direct/inherited permissions, and records the new client/principal IDs. Change only `AZURE_CLIENT_ID` (and tenant/subscription if intentionally migrating), then re-enable and publish a new unused test version from a fresh trusted main build. Confirm success; revoke old FIC/assignments and delete the old identity only after audit and dependency review. Changing an identity name may create rather than remove resources under incremental deployment; no automatic deletion is promised. No client secret rotation is involved.

## Enable or replace Tailscale

Set `imageFactory.tailscale.enable = true` in `site.nix`. Attach a dedicated VM UAMI and grant it **Key Vault Secrets User** (built-in role ID `4633458b-17de-408a-b874-0445c86b69e6`) only at the required secret scope, or a separately reviewed equivalent access policy. This is a **guest identity**, not the GitHub publisher. Put a short-lived, least-privilege Tailscale auth key in your own public-cloud Key Vault via your secret-management process, never in Nix or user data. Set VM tags `factory-tailscale-secret-uri` and `factory-tailscale-identity-client-id`; the latter is the attached UAMI client ID. The URI is `https://<your-vault>.vault.azure.net/secrets/<your-secret>[/<version>]`. Names/selector tags are nonsecret but private environment metadata; do not commit filled examples upstream.

The helper bypasses proxies for IMDS, rejects redirects/non-vault URLs, keeps tokens in memory, passes the auth key via a mode-0600 runtime file, disables Tailscale SSH/routes/DNS changes and bounds retries to four minutes. It does not configure tailnet ACLs, vault networking, VM identity assignment or Azure egress. Sovereign clouds are not supported by this helper's fixed public-cloud suffix. Already authenticated daemon state is reused; missing tags skip enrollment. To remove Tailscale leave the option false and use your own NSG-restricted SSH/VPN/Bastion route, or replace `tailscale.nix` with your own module in the overlay. Re-test ingress and recovery; the optional Docker guard still permits published ingress only on an interface named `tailscale0`.

## Enable Docker

Set `imageFactory.docker.enable = true`. This grants the administrator root-equivalent Docker access and uses optional persistent state for data-root. Published-port ingress is deliberately overlay-only even if Tailscale is disabled. Local and container egress still work. Do not disable the guard simply because a workload is unreachable: decide and test the desired ingress policy. No application containers or registry credentials are baked into the image.

## Community agent project (separate and optional)

[Azure agents for NixOS](https://github.com/DamianFlynn/nixos-azure-agents) is a separate, unofficial community project with opt-in Monitor and experimental Defender modules. It is **not an input to this factory**, and no extra agent or vendor binary is bundled here. Review that project's current evidence, Microsoft entitlement/licensing and host-wide compatibility/security implications independently before considering a private overlay; public source availability is not vendor support, protection assurance or permission to redistribute an agent-containing image. Enabling it requires a separately reviewed integration and fresh qualification, not a factory feature switch.

## Tear down safely

1. Close publication and inventory both groups:

```bash
gh variable set IMAGE_FACTORY_PUBLISH_ENABLED --repo "$REPOSITORY" --body false
az resource list --subscription "$SUBSCRIPTION" --resource-group "$CONSUMER_GROUP" -o table
az resource list --subscription "$SUBSCRIPTION" --resource-group "$GROUP" -o table
az role definition list --subscription "$SUBSCRIPTION" --custom-role-only true \
  --query '[].{name:roleName,id:id,scopes:assignableScopes}' -o json
```

2. Back up anything needed and check all gallery consumers, including other groups/subscriptions. Record the factory's exact custom-role IDs for later cleanup. An interrupted upload may need its access revoked; use [publication recovery](06-operations.md#publication-failures-and-retained-cost), not a broad disk deletion.
3. Only after explicit approval to delete **everything in these two dedicated groups**, remove federation and the groups:

```bash
az identity federated-credential delete --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --identity-name "$IDENTITY" --name github-image-publish --yes
az group delete --subscription "$SUBSCRIPTION" --name "$CONSUMER_GROUP" --yes
az group delete --subscription "$SUBSCRIPTION" --name "$GROUP" --yes
az group exists --subscription "$SUBSCRIPTION" --name "$CONSUMER_GROUP"
az group exists --subscription "$SUBSCRIPTION" --name "$GROUP"
```

Expect both existence checks to return `false`. Deleting a VM alone retains its detached OS disk/NIC; deleting a `detachAll` stack alone also leaves billable resources. Deallocation stops compute billing, not disk/gallery/public-IP billing.
4. Have your administrator verify the recorded custom roles and assignments are gone. Delete only a confirmed unused factory role if the provider retained it:

```bash
az role definition delete --subscription "$SUBSCRIPTION" --name '<confirmed-unused-factory-role-UUID>'
```

Do not use a partial publish failure as permission to tear down a group. None of these deletion commands were executed as part of the tutorial rewrite.
