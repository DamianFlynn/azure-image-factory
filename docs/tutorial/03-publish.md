# Publish your image to Azure

You have a successful [build](../01-getting-started.md). Now create a **private Azure Compute Gallery in your subscription** and let your fork publish into it without a client secret. Budget roughly 10–20 minutes for the import/replication after the build; the qualified publication took about 15 minutes. RBAC propagation and regional capacity can add time.

## 1. Gather the tools and permissions

Run this chapter from your fork's checkout with Azure CLI (including Bicep), GitHub CLI and `jq` installed. Sign GitHub CLI into the account that administers your fork. These are operator commands, not commands you put into `site.nix`.

| Who | Needs | Why |
| --- | --- | --- |
| You, once for bootstrap | Resource deployment rights plus custom-role definition/assignment write permissions, at the approved subscription/group scopes | Create gallery, managed identity, federation and narrow roles; Contributor alone cannot assign roles |
| GitHub publisher identity | Group-scoped disk upload role; definition-scoped image-version write role, both created by Bicep | Upload a temporary OS disk and create versions, without role-management rights |
| VM deployment principal | Reader on the chosen image version/definition plus normal deployment rights in the consumer group | Read the image and create VM/disk/NIC resources |

Use a new, dedicated gallery group. The uploader can delete **any disk in that group**, so do not put consumer VMs or unrelated disks there. Compute/ManagedIdentity resource providers must already be registered under your organisation's process. Gallery replicas, retained disks, public IPs, transfers and VM tests can cost money; check current regional prices and set a budget.

## 2. Name your resources and verify your Azure context

Replace every value below with your own. Keep this shell open for the chapter. Gallery names use letters, numbers, underscores and periods, not hyphens.

```bash
export REPOSITORY='<your-GitHub-owner>/<your-fork>'
export SUBSCRIPTION='<your-subscription-UUID>'
export TENANT='<your-tenant-UUID>'
export LOCATION='<your-Azure-region>'
export GROUP='<new-dedicated-gallery-resource-group>'
export GALLERY='<new_gallery_name>'
export IMAGE='nixos'
export IDENTITY='<new-publishing-identity-name>'
export VERSION='0.1.0'
az account show --subscription "$SUBSCRIPTION" --query '{subscription:id,tenant:tenantId}'
```

Expect the exact subscription/tenant you entered. If you have no authenticated context, first use `az login --tenant "$TENANT"`, then repeat the check. If you use an isolated context, set `AZURE_CONFIG_DIR` for this shell before any Azure command; never copy another operator's profile. Every command below specifies the subscription instead of changing its default.

Edit `images/nixos/image.json` in your fork before building: set `gallery` to your intended definition, publisher, offer and SKU. These are image labels, not tenant IDs or credentials. Existing adopters must match the old definition exactly; read the [migration notes](../adding-images.md#migrate-an-existing-adopter).

Generate the array for **all** reviewed specs, then select this image's definition:

```bash
python3 scripts/catalog.py validate
DEFINITIONS=$(mktemp)
python3 scripts/catalog.py parameters > "$DEFINITIONS"
DEFINITION=$(python3 scripts/catalog.py definition --image "$IMAGE")
```

Keep this generated file until bootstrap finishes; regenerate after a spec change. It includes every spec, not just `$IMAGE`.

## 3. Protect the publishing environment

In **your fork → Settings → Environments → New environment**, create **image-publish**. Limit deployment branches to **main**. Add required reviewers and prevent self-review if your GitHub plan supports them. If it does not, only repository writers and the workflow's main/opt-in gates protect dispatch: make that an explicit administrator decision.

Under **Settings → Actions → General → Workflow permissions**, select **Read repository contents and packages permissions** and disable Actions creating/approving PRs. Require approval for outside-fork runs under your normal policy. Only the publisher job requests OIDC and release-write permissions.

## 4. Find the exact OIDC subject

```bash
gh api "repos/$REPOSITORY/actions/oidc/customization/sub"
gh api "repos/$REPOSITORY" --jq '{ownerId: .owner.id, repositoryId: .id}'
```

For a default subject template, look for `use_default: true` and a returned `sub_claim_prefix`. Append **`:environment:image-publish`** to that prefix. For example, an immutable prefix has this shape:

```text
repo:OWNER@OWNER_ID/REPOSITORY@REPOSITORY_ID:environment:image-publish
```

A classic default may instead use `repo:OWNER/REPOSITORY:environment:image-publish`. Do not substitute somebody else's numeric IDs, guess from the name, or trust a PR subject. If the prefix is missing or `include_claim_keys` is customized, have your GitHub administrator derive and verify the exact subject using [GitHub's subject documentation](https://docs.github.com/en/actions/reference/security/oidc#immutable-subject-claims) before continuing. An environment subject does not itself encode main, which is why step 3 also restricts branches.

Set the verified result:

```bash
export OIDC_SUBJECT='<your-exact-verified-environment-subject>'
```

## 5. Preview and create the resource group

```bash
az group exists --subscription "$SUBSCRIPTION" --name "$GROUP"
az deployment sub what-if --subscription "$SUBSCRIPTION" --location "$LOCATION" \
  --name image-group-review --template-file infra/resource-group.bicep \
  --parameters name="$GROUP" location="$LOCATION"
```

Expect `false` for existence and one intended **Create** in the preview. If the name is already used, choose a new group. After reviewing the preview:

```bash
az group create --subscription "$SUBSCRIPTION" --name "$GROUP" --location "$LOCATION"
```

Expect the requested group with `provisioningState: Succeeded`.

## 6. Preview the gallery and identity

```bash
az deployment group what-if --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --name image-bootstrap-review --template-file infra/gallery.bicep \
  --parameters @"$DEFINITIONS" location="$LOCATION" galleryName="$GALLERY" \
  publishIdentityName="$IDENTITY" githubOidcSubject="$OIDC_SUBJECT"
```

With the default catalogue, expect a gallery, generalized NixOS Linux x64 V2 Standard definition, managed identity/federation, two custom roles and two assignments. Multiple specs add definitions/role definitions and appropriate uploader assignments. No storage account or client secret is needed. Stop for unexpected modifications/deletions, identifier mismatches, scope or permissions. Historical single-definition qualification had eight creates and no unsupported changes; the new array interface has only been compiled, not Azure-executed in this foundation stage.

## 7. Apply the reviewed bootstrap once

```bash
az stack group create --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --name image-bootstrap --template-file infra/gallery.bicep \
  --parameters @"$DEFINITIONS" location="$LOCATION" galleryName="$GALLERY" \
  publishIdentityName="$IDENTITY" githubOidcSubject="$OIDC_SUBJECT" \
  --action-on-unmanage detachAll --deny-settings-mode none --yes
az stack group show --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --name image-bootstrap --query '{state:provisioningState,outputs:outputs}'
```

Expect state `succeeded` and outputs named `identityClientId`, `identityPrincipalId`, `identityResourceId`, `imageDefinitionId`, `imageDefinitionIds`, `versionRoleIds` and `galleryId`. `detachAll` records ownership without deleting resources when the stack changes or is removed; it is **not teardown**. If the command is interrupted, read the live stack state before deciding whether to retry.

Check federation and role assignments:

```bash
CLIENT_ID=$(az stack group show --subscription "$SUBSCRIPTION" --resource-group "$GROUP" --name image-bootstrap --query outputs.identityClientId.value -o tsv)
PRINCIPAL_ID=$(az stack group show --subscription "$SUBSCRIPTION" --resource-group "$GROUP" --name image-bootstrap --query outputs.identityPrincipalId.value -o tsv)
az identity federated-credential show --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --identity-name "$IDENTITY" --name github-image-publish \
  --query '{issuer:issuer,audiences:audiences,subject:subject}'
az role assignment list --subscription "$SUBSCRIPTION" --assignee "$PRINCIPAL_ID" --all \
  --query '[].{role:roleDefinitionName,scope:scope}' -o table
```

Expect issuer `https://token.actions.githubusercontent.com`, audience `api://AzureADTokenExchange`, and your exact subject. The two intended custom assignments are uploader at the gallery **group**, version writer at the image **definition**. Have your administrator check inherited access too. The version role has three actions; the upload role has five. [Exact actions](../07-reference.md) are reference material, not more roles to add. Use the **client ID** for login, not the principal ID.

## 8. Configure your fork

```bash
gh variable set AZURE_CLIENT_ID --repo "$REPOSITORY" --body "$CLIENT_ID"
gh variable set AZURE_TENANT_ID --repo "$REPOSITORY" --body "$TENANT"
gh variable set AZURE_SUBSCRIPTION_ID --repo "$REPOSITORY" --body "$SUBSCRIPTION"
gh variable set IMAGE_RESOURCE_GROUP --repo "$REPOSITORY" --body "$GROUP"
gh variable set IMAGE_GALLERY_NAME --repo "$REPOSITORY" --body "$GALLERY"
gh variable set IMAGE_LOCATION --repo "$REPOSITORY" --body "$LOCATION"
gh variable set IMAGE_FACTORY_PUBLISH_ENABLED --repo "$REPOSITORY" --body true
```

These seven values are variables, not secrets. Definition selection now comes from the chosen image spec, not `IMAGE_DEFINITION_NAME`. No Azure client secret is used. Do not copy upstream settings: your fork has its own identity and publication history.

## 9. Build the final main commit

If you customized the image, merge its green PR first. Build the current main with your chosen unused version:

```bash
gh workflow run ci.yml --repo "$REPOSITORY" --ref main -f image="$IMAGE" -f version="$VERSION"
gh run list --repo "$REPOSITORY" --workflow ci.yml --branch main --event workflow_dispatch --limit 3
```

Open your run and wait for every job to pass. Record its ID from the run URL. If main changes after that run, rebuild; publication rejects stale source. The artifact expires after three days.

```bash
export BUILD_RUN_ID='<successful-current-main-CI-run-ID>'
```

## 10. Publish the reviewed build

```bash
gh workflow run publish.yml --repo "$REPOSITORY" --ref main \
  -f image="$IMAGE" -f enablePublish=true -f buildRunId="$BUILD_RUN_ID"
gh run list --repo "$REPOSITORY" --workflow publish.yml --limit 3
```

In Actions, open **Publish image** and approve its environment if required. Expect artifact verification first, then OIDC login, disk upload, access revocation, gallery import/replication, temporary-disk cleanup and a provenance release. Both the variable and dispatch opt-in are required. PR runs, different-repository artifacts, incomplete runs and stale commits are rejected before the Azure job.

## 11. Confirm the result independently

```bash
az sig image-version show --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --gallery-name "$GALLERY" --gallery-image-definition "$DEFINITION" \
  --gallery-image-version "$VERSION" --expand ReplicationStatus \
  --query '{id:id,state:provisioningState,replication:replicationStatus,excluded:publishingProfile.excludeFromLatest}'
gh release view "$IMAGE/$VERSION" --repo "$REPOSITORY"
gh release download "$IMAGE/$VERSION" --repo "$REPOSITORY" --pattern published-manifest.json --dir published
```

Expect provisioning `Succeeded`, completed replication in your chosen region, `excluded: true`, and a release with `published-manifest.json`. Its `galleryImageVersionId` must match Azure's ID; source/run/lock/VHD hashes must match the reviewed build. The release contains provenance, not a downloadable VHD. Consumers always use the exact version ID rather than `latest`.

Optionally close the publish gate between releases:

```bash
gh variable set IMAGE_FACTORY_PUBLISH_ENABLED --repo "$REPOSITORY" --body false
```

If Azure imported successfully but release creation failed, **do not re-import** the same version. Follow [publication recovery](../06-operations.md#publication-failures-and-retained-cost). A failed upload may leave a billable disk; inspect it rather than deleting by name alone.

**Next: [Deploy a disposable VM](../04-consuming.md).** The NixOS publication mechanism follows the historical qualification route, but the array bootstrap and schema-2 path are not newly Azure-qualified here. This chapter is not a new Azure execution; [the evidence boundary](../06-operations.md#azure-qualification--2026-12-03) records what was tested.
