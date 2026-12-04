# Build an Ubuntu LTS image with Packer

This adapter starts from a pinned Canonical **Ubuntu 24.04 LTS x64 Gen2** Marketplace image, applies updates and a small tool baseline, generalizes it and captures directly into your Azure Compute Gallery. The 32-GiB default is editable in [image.json](../../images/ubuntu/image.json); it is not NixOS and produces no local VHD download.

**Current acceptance:** offline/source implementation, with real adopter qualification pending. Do not treat this page as a successful Azure build record until the status/evidence is updated. Windows and AVD remain separate, unimplemented work.

## What runs where?

| Stage | Needs Azure? | Output |
| --- | --- | --- |
| Public CI | No | Real pinned-tool installation, Packer format/validation with dummy fixtures, script lint, input/schema tests; `image-ubuntu/request.json` |
| Protected adopter publication | Yes, scoped OIDC identity | Packer temporary VM, direct immutable gallery version, replication/provenance release, independently checked cleanup |
| Consumer acceptance | Yes, your VM deployment principal | First boot/provisioning/agent/OS evidence, then your login/workload tests |

CI checks **both** adapters, even when the requested image is Ubuntu: all existing NixOS configuration/boot/VHD/tutorial checks remain. An Ubuntu CI artifact is verified **build inputs**, not an already built image. Publication downloads only that data and uses the trusted current-main scripts, never uploaded executable code.

## 1. Fork and run the no-Azure checks

1. Fork this project and enable Actions.
2. Open **CI → Run workflow → main**, image `ubuntu`, unused version such as `0.1.0`.
3. Wait for all five jobs. The offline job includes Ubuntu; the NixOS regression jobs still run.
4. Download `image-ubuntu` within three days. Its request records your repository, source commit, CI run, spec/tool/script hashes and pinned base/tool versions. It contains no tenant, client, subscription or gallery resource ID.

For a disposable x86_64 Linux builder, the actual offline commands are below. Have Python 3, Bash and ShellCheck installed, and set `RUNNER_TEMP` to a new scratch directory outside the checkout. Do not run these on your developer Mac; the installer deliberately refuses macOS/Windows/ARM. Official release ZIP hashes are pinned in [tools/packer.json](../../tools/packer.json), and only the exact binary member is read, not arbitrary archive paths.

<!-- ubuntu: offline -->
```bash
export PACKER_BIN="$RUNNER_TEMP/packer-tools/packer"
export PACKER_PLUGIN_PATH="$RUNNER_TEMP/packer-tools/plugins"
python3 scripts/install-packer.py "$RUNNER_TEMP/packer-tools"
"$PACKER_BIN" fmt -check -diff images/ubuntu/ubuntu.pkr.hcl
"$PACKER_BIN" validate -var-file=examples/ubuntu/offline.pkrvars.json images/ubuntu/ubuntu.pkr.hcl
shellcheck images/ubuntu/baseline.sh images/ubuntu/deprovision.sh
python3 scripts/catalog.py validate
python3 scripts/check-marketplace.py --subscription offline --location offline --metadata examples/ubuntu/base-metadata.json
```

Expect the exact Packer/core and Azure plugin versions, no formatting diff, a valid template and passing lint/catalogue. The fixture's zero IDs and documentation-only address are deliberately unusable for a real deployment; validation does not authenticate or boot a VM.

The following CI-only command creates the attested input artifact using GitHub's source/run environment and the workflow's `IMAGE_VERSION`. A local invocation cannot manufacture a trusted main CI run:

<!-- ubuntu: offline -->
```bash
python3 scripts/build.py --image ubuntu --version "$IMAGE_VERSION"
```

[The small documentation runner](../../scripts/run-ubuntu-tutorial.py) executes these marked blocks verbatim inside the required offline job, not a second hand-maintained command list. It does not execute this page's Azure operator commands.

## 2. Understand and edit the image

- [image.json](../../images/ubuntu/image.json): base `Canonical:ubuntu-24_04-lts:server` plus an exact version, disk size and the separate `ubuntu-2404-gen2` gallery identity. 24.04 is a mature LTS choice, not a claim that it is the newest Ubuntu release.
- [ubuntu.pkr.hcl](../../images/ubuntu/ubuntu.pkr.hcl): exact core/plugin requirements, Gen2 base, bounded VM size/timeouts, direct gallery destination, a single runner IPv4 `/32` ingress and two shell provisioners.
- [baseline.sh](../../images/ubuntu/baseline.sh): waits for cloud-init, applies security/package updates, installs curl/jq/vim-tiny/htop/unzip/CA certificates, checks the Canonical agent/cloud-init services, records source/version and the actual installed package list under `/etc`.
- [deprovision.sh](../../images/ubuntu/deprovision.sh): cleans cloud-init logs/seed/machine identity, deprovisions/removes the temporary account and removes build host keys. The supported Canonical cloud-init/agent configuration is retained.

A pinned base does **not** freeze apt repositories. Updates intentionally float; the built guest's `/etc/image-factory-packages.tsv` records actual package versions. New base/security/disk choices need a reviewed spec, offline checks and fresh Azure acceptance. This adapter currently rejects other OS, architecture, generation or security contracts rather than labelling an untested capture as supported.

### Gallery definition capabilities must match the pinned base

The Ubuntu spec's `gallery.isAcceleratedNetworkSupported` and `gallery.isHibernateSupported` are **image support metadata**, both `true` for this pinned Canonical base. They do not enable accelerated networking or hibernation on a VM, change Standard security, or register an Azure feature. NixOS retains its existing `false` defaults. The catalogue passes these booleans through to the gallery definition; do not copy NixOS's defaults into an Ubuntu definition.

**Definition features are fixed at creation:** Azure's [documented update list](https://learn.microsoft.com/azure/virtual-machines/shared-image-galleries#updating-resources) permits recommended CPU/memory, description, end-of-life and release notes, not these capability flags. Both `IsAcceleratedNetworkSupported` and `IsHibernateSupported` must match the pinned base **before the first definition deployment**. Do not rely on an empty definition or deleting a failed version making an unsupported feature update possible.

Run the read-only pre-deployment guard before generating/applying gallery infrastructure (using your isolated Azure CLI context). It fetches the exact spec's Marketplace URN with explicit subscription/location, verifies its version/x64/Gen2 contract and both flags, and creates nothing:

```bash
python3 scripts/check-marketplace.py --image ubuntu --subscription "$SUBSCRIPTION" --location "$LOCATION"
```

A mismatch stops before deployment; fix the reviewed spec/base choice, not an already created definition in place. The offline fixture exercise above tests this same validator but does not authenticate or prove current Azure availability. You can inspect the original metadata yourself:

```bash
az vm image show --subscription "$SUBSCRIPTION" --location "$LOCATION" \
  --urn "Canonical:ubuntu-24_04-lts:server:24.04.202612030" --query features
az sig image-definition show --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --gallery-name "$GALLERY" --gallery-image-definition "$DEFINITION" --query features
```

The runtime checks both support flags against the reviewed spec and live definition **before creating a build VM**. Azure rejects capture when inherited source support flags and destination features differ. Preview all deployment changes. Replacing an incorrectly created definition is a destructive operator decision: require explicit authority, verify it is work-owned/empty/unconsumed, preserve other definitions/gallery/versions, and restore only its scoped assignment. Never automatically delete/recreate a definition to make a build pass. A rejected capture can leave a version in `Failed` state even after every temporary VM/disk is deleted. It is not a usable image or release: inspect it, do not overwrite it, and select a fresh version for a new attempt. Removing a failed artifact needs explicit operator authority.

## 3. Bootstrap a separate connected-build identity

First follow [the common publishing tutorial](../tutorial/03-publish.md) for your isolated Azure context, repository subject, protected `image-publish` environment and exact main restriction. Use your own values, never upstream identifiers. The environment subject is not itself a branch claim: both the environment's main-only policy and workflow checks matter. Do not customize your OIDC subject merely to follow this tutorial.

You need:

- A retained gallery group and the Ubuntu definition/version-writer role generated from the catalogue.
- A **different, dedicated, initially empty build group**. Do not put an identity, consumer, shared VNet, unrelated disk or other workload in it.
- A new UAMI in the retained gallery group, not the NixOS publisher. [packer-identity.bicep](../../infra/packer-identity.bicep) creates it/FIC, assigns the three-action version role only on Ubuntu's definition, and deploys a custom build role/assignment into the empty build group.

Create/preview the build group using the common [resource-group Bicep](../../infra/resource-group.bicep), then preview the identity deployment:

```bash
az deployment group what-if --subscription "$SUBSCRIPTION" --resource-group "$GROUP" \
  --name ubuntu-identity-review --template-file infra/packer-identity.bicep \
  --parameters location="$LOCATION" buildResourceGroupName="$BUILD_GROUP" galleryName="$GALLERY" \
  imageDefinitionName="$DEFINITION" identityName="$BUILD_IDENTITY" githubOidcSubject="$OIDC_SUBJECT"
```

Review only intended creates, scopes and federation. Apply the same reviewed parameters with your normal inventory-managed, nondeleting deployment stack. This guide does not authorize applying an unreviewed preview, provider registration or subscription role.

The custom [build role](../../infra/packer-build-role.bicep) explicitly lists VM/disk/snapshot/network/deployment lifecycle actions at **the build group only**; it has no role management, storage, vault or subscription-wide grant. It is broader than NixOS's five disk operations because Packer runs a connected VM, communicates over SSH, generalizes it and destroys its network/compute. Its gallery role remains definition read/version read/write, not gallery-wide Contributor. This is a cloud security boundary, not a tag-based sandbox: keep that group exclusive.

### Append to an existing gallery without changing NixOS

`infra/gallery.bicep` supports `existingGallery=true` and `manageDiskPublisher=false`. Supply an `imageDefinitions` array containing only the new Ubuntu entry, `publishIdentityName=''` and `githubOidcSubject=''`, in a **separate append stack**. It creates the definition/version role but neither recreates the gallery nor touches the old publisher/NixOS stack. Keep the existing stack inventory intact. For a fresh gallery, the default common bootstrap manages all catalogue definitions normally. Always preview the actual parameter file; do not overwrite immutable existing identifiers with public defaults.

## 4. Configure and publish the adopter

Keep the common seven variables and add two:

```bash
gh variable set PACKER_AZURE_CLIENT_ID --repo "$REPOSITORY" --body "$BUILD_CLIENT_ID"
gh variable set PACKER_BUILD_RESOURCE_GROUP --repo "$REPOSITORY" --body "$BUILD_GROUP"
```

The Ubuntu adapter selects only that client ID; a missing Packer client fails, never falls back to the NixOS identity. No Azure client secret is needed. A private adopter is recommended when operational IDs and runtime logs should not be public.

Build the final main commit in CI, record its successful run, then dispatch:

```bash
gh workflow run publish.yml --repo "$REPOSITORY" --ref main \
  -f image=ubuntu -f enablePublish=true -f buildRunId="$BUILD_RUN_ID"
```

Both opt-ins, current main/source/run/spec/tool/script checks and the protected environment apply. All image publications are serialized so the exclusive build group is not shared concurrently. Your isolated build group's scope limits Packer's own generated temporary deployment; the operator previews apply to the Bicep bootstrap, not a fabricated what-if of a different Packer template.

**Network exposure:** the GitHub-hosted runner discovers its own globally routed IPv4 address, and passes exactly that `/32` to Packer's SSH ingress rule. The build VM has a public IP; it is not private networking. There is no world-open ingress, broad hosted-runner CIDR list or private runner created automatically. The temporary rule/IP disappear with cleanup. If that path does not work under your network policy, stop and approve a connected private builder separately rather than widening ingress.

Expect a `ubuntu/<version>` release after completed one-region Standard_LRS replication, with an `azure-gallery-version` manifest and no fictitious VHD hash. Inspect the exact version ID with the common confirmation commands; never consume `latest`. Boot a disposable Linux consumer, confirm provisioning/agent/OS, then perform your own SSH/sudo/reboot/workload acceptance. [The Linux VM guide](../04-consuming.md) supplies a public native example; it is not a Windows consumer test.

## 5. Failure and leftover recovery

To exercise failure deliberately, choose a successful current-main CI request and an unused version, then dispatch with `-f exerciseFailure=true`. The first shell provisioner prints `FACTORY_EXPECTED_FAILURE_42` and exits 42 after SSH connects, before updates/deprovision/capture. For this explicit exercise only, `-on-error=abort` makes Packer return without its usual cleanup, so the wrapper must actually remove the observed VM/disk/network resources; there is no debug pause. The workflow must fail, create no gallery version/release, and still confirm the build group is empty. This is genuine failure handling, not a skipped build reported as success.

Packer normally deletes its own temporary resources. The wrapper also polls inventory, bounds build time to 45 minutes, interrupts a runaway child and independently removes only the known resource types carrying this run's generated prefix. An always-run step checks cleanup again. `publication-status` includes sanitized `build.log`, `import-status.json` with observed resource residence and cleanup result, and a published manifest only on success. Credential-related log lines are omitted; raw Packer output is not uploaded.

If a host/network outage prevents cleanup, do not claim a guarantee: retain the run/attempt and inspect the dedicated group's live inventory. The wrapper refuses unrelated names/types/scopes, and does not replay an ambiguous delete. An administrator can run the same scoped recovery from the reviewed checkout with the original workflow run ID/attempt and adopter variables. Restore `import-status.json` and any `cleanup-intents.json` from that run's private status artifact into `RUNNER_TEMP` first. Do not remove a pending deletion marker to force a retry: inspect the Azure operation outcome. If a lost host produced no recoverable intent, stop for a separately reviewed administrator cleanup rather than fabricating one:

```bash
python3 scripts/packer.py cleanup --directory "$RUNNER_TEMP"
az resource list --subscription "$SUBSCRIPTION" --resource-group "$BUILD_GROUP" -o table
```

Expect an empty list. A retained gallery version is an intentional paid artifact, not a leaked temporary VM. A lost host still requires an external operator/watchdog; closing a browser does not stop Azure billing. Record actual observed residence and regional price estimates separately from delayed invoice/cost-management data.

## Licence and acceptance boundary

Read [builder/licensing notes](../builders.md): core BUSL-1.1 and Azure plugin MPL-2.0 are not this repository's MIT licence. Anyone offering paid hosted image building must review the applicable grant themselves. Source/offline success is not a VM build, and a gallery capture is not guest/workload acceptance.
