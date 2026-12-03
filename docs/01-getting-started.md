# Getting started: fork to your gallery

## Prerequisites and costs

You need a GitHub account with Actions enabled on your fork; repository administration rights to create an environment and variables; an Azure tenant/subscription with Microsoft.Compute and Microsoft.ManagedIdentity registered; quota for temporary disks; and a **dedicated, otherwise empty resource group**. The disk-upload identity can delete every disk in that group: never place workloads there.

The bootstrap operator needs resource deployment/write permissions in that group, plus `Microsoft.Authorization/roleDefinitions/write` and `roleAssignments/write` at suitable scopes (for example a time-bound administrator-approved combination of Contributor and RBAC Administrator). These are **operator** permissions, not CI publisher permissions. Existing policy and PIM may require additional approvals. Use Azure CLI with Bicep, Git, GitHub CLI and jq. Build tools install only on disposable hosted runners; local Nix is optional. Do not copy someone else's CLI profile. Authenticate to **your** tenant explicitly and pass your subscription on every Azure command.

Gallery replicas, retained temporary disks, transactions, downloads, VM validation and GitHub artifact storage/minutes can incur costs. A 32-GiB version at an illustrative $0.05/GiB-month is about $1.60 per replica per month, not a quotation. A failed upload can leave a billable disk. Get a current regional estimate and set your own budget.

## 1. Fork, review and build without Azure

Fork the project, enable Actions, and review `images/nixos/site.nix` (empty by default). Never put secrets in Nix expressions or user data. The default opens guest SSH port 22, so your eventual Azure NSG must restrict it to your trusted administrative source or private access path.

Run CI on `main` with version `0.1.0`. Record its run ID and source commit. All jobs must finish successfully; an artifact from a partial failure cannot be published. `nixos-image` contains `os.vhd.gz` and `manifest.json`; retention is three days. No Azure variables, environment, login or identity permission is needed for this step.

## 2. Establish the OIDC subject before bootstrap

Create a GitHub environment named **image-publish**, limited to the main branch. Where your GitHub plan supports it, require a reviewer and prevent self-review; if not, understand that dispatch authorization rests on repository writers and the main-only checks. Set Actions workflow token defaults to **read-only**, disable Actions creating/approving PRs, and require approval for outside-fork runs. The publish job alone requests write/OIDC permissions.

Inspect your repository's OIDC settings:

```sh
export REPOSITORY='<your-owner>/<your-fork>'
gh api "repos/$REPOSITORY/actions/oidc/customization/sub"
gh api "repos/$REPOSITORY" --jq '{ownerId: .owner.id, repositoryId: .id}'
```

The response can include `use_immutable_subject` and `sub_claim_prefix`. When using the default template, append `:environment:image-publish` to the returned `sub_claim_prefix`; this is safer than reconstructing numeric identities by hand. Check `use_default` before using that rule: custom `include_claim_keys` templates need their own exact evaluation. Treat a missing prefix as a reason to verify the current API/documentation, not to guess.

Do **not** blindly assume a name-only subject. With classic defaults and this environment it is `repo:<owner>/<repository>:environment:image-publish`; with immutable subjects it includes the owner/repository numeric identities, for example `repo:<owner>@<owner-id>/<repository>@<repository-id>:environment:image-publish`. Custom subject templates may differ. Follow [GitHub's current subject documentation](https://docs.github.com/en/actions/reference/security/oidc#immutable-subject-claims) and have an administrator verify the exact value. Trust **only** the environment subject in the FIC, not a PR subject or a second ungated branch subject. The environment restricts branch access because an environment subject alone does not encode `main`.

## 3. Bootstrap your infrastructure (operator action)

These commands are instructions, not something CI performs. Substitute **every** placeholder and inspect the resulting target before submitting. Use an isolated CLI configuration if that is your normal process; no special owner-local path is required.

```sh
export SUBSCRIPTION='<your-subscription-uuid>'
export TENANT='<your-tenant-uuid>'
export LOCATION='<your-azure-region>'
export GROUP='<your-dedicated-image-resource-group>'
export GALLERY='<your-gallery-name>'
export DEFINITION='<your-image-definition-name>'
export IDENTITY='<your-publish-identity-name>'
export OIDC_SUBJECT='<verified-environment-subject>'
# Only if no approved authenticated CLI context is already available:
# az login --tenant "$TENANT"
# With an existing isolated context, set AZURE_CONFIG_DIR for every command;
# do not change its default subscription. Verify BOTH returned identities.
az account show --subscription "$SUBSCRIPTION" --query '{subscription:id,tenant:tenantId}'
# Preview the group itself before creating it; confirm the name is unused.
az group exists --subscription "$SUBSCRIPTION" --name "$GROUP"
az deployment sub what-if --subscription "$SUBSCRIPTION" --location "$LOCATION" \
  --name image-group-review --template-file infra/resource-group.bicep \
  --parameters name="$GROUP" location="$LOCATION"
# Proceed only after reviewing the creates-only group preview.
az group create --subscription "$SUBSCRIPTION" --name "$GROUP" --location "$LOCATION"
az deployment group what-if --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --name image-bootstrap-review --template-file infra/gallery.bicep \
  --parameters location="$LOCATION" galleryName="$GALLERY" imageDefinitionName="$DEFINITION" \
  publishIdentityName="$IDENTITY" githubOidcSubject="$OIDC_SUBJECT" imagePublisher='<your-publisher-label>'
```

Review creates, policy, scope and both role definitions. If accepted, use a group-scoped deployment stack so the bootstrap has an explicit resource inventory:

```sh
az stack group create --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --name image-bootstrap --template-file infra/gallery.bicep \
  --parameters location="$LOCATION" galleryName="$GALLERY" imageDefinitionName="$DEFINITION" \
  publishIdentityName="$IDENTITY" githubOidcSubject="$OIDC_SUBJECT" imagePublisher='<your-publisher-label>' \
  --action-on-unmanage detachAll --deny-settings-mode none --yes
```

`detachAll` deliberately does not delete resources omitted by a future update or by stack removal. Stack removal is **not** teardown. An ordinary incremental group deployment is an alternative if your change process manages inventory elsewhere; use `create` instead of `what-if` and a distinct apply name. Nested deployment names have distinct suffixes. Wait for success; on partial failure inventory the group and repair only after review, never blindly delete or broaden roles. No storage account or account key is needed.

The template creates the user-assigned identity, FIC, gallery, generalized Linux x64 V2 Standard definition, two custom roles and their assignments. It does not create VM infrastructure or publish a version. Module telemetry is disabled. Normal RBAC-only gallery behavior needs no optional sharing profile.

Read stack outputs using `az stack group show --subscription "$SUBSCRIPTION" --resource-group "$GROUP" --name image-bootstrap --query outputs`. With the alternative ordinary deployment, use `az deployment group show ... --query properties.outputs` and its actual deployment name. Verify:

- Publisher **version role**: definition-scoped, exactly read image/read version/write version; no delete or role management.
- Publisher **upload role**: group-scoped, exactly disk read/write/delete/beginGetAccess/endGetAccess. This includes all disks in the group and issuance of disk-specific write SAS; it is not a name-prefix sandbox.
- FIC issuer `https://token.actions.githubusercontent.com`, audience `api://AzureADTokenExchange`, subject equal to your verified protected-environment subject.
- No unintended inherited/direct broad permissions. Principal ID is for RBAC; client ID is for login.

## 4. Set variables, publish and verify

Set repository variables from your own values/outputs (none are secrets):

```sh
gh variable set AZURE_CLIENT_ID --body '<identityClientId output>'
gh variable set AZURE_TENANT_ID --body "$TENANT"
gh variable set AZURE_SUBSCRIPTION_ID --body "$SUBSCRIPTION"
gh variable set IMAGE_RESOURCE_GROUP --body "$GROUP"
gh variable set IMAGE_GALLERY_NAME --body "$GALLERY"
gh variable set IMAGE_DEFINITION_NAME --body "$DEFINITION"
gh variable set IMAGE_LOCATION --body "$LOCATION"
gh variable set IMAGE_FACTORY_PUBLISH_ENABLED --body true
```

Run these from your fork checkout (or pass `--repo "$REPOSITORY"`). Do not configure any Azure client secret. After reviewing the successful **current main** CI run, dispatch:

```sh
gh workflow run publish.yml --ref main -f enablePublish=true -f buildRunId='<reviewed-CI-run-id>'
```

A pull request, fork-source run, stale main commit, wrong workflow, failure or incomplete run is rejected before the OIDC job. An additional environment approval may be required. Publishing uploads to a new temporary managed disk, revokes its short-lived write URI, imports an excluded-from-latest gallery version and waits for replication. It deletes only confirmed owned unattached source disks after success. A GitHub release `nixos/<version>` carries `published-manifest.json`, not a multi-gigabyte VHD.

Read the release manifest and Azure version status independently. If Azure succeeds but release creation fails, do **not** repeat the import: follow [recovery](06-operations.md). Disable the opt-in variable between releases if desired. Finally [qualify a disposable consumer](04-consuming.md); CI green is not Azure boot proof.
