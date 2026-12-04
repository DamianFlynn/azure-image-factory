# Build Windows Server with Packer

[Factory catalogue](../../README.md) · [Builder trade-offs](../builders.md) · [Next AVD spec](../avd-next-spec.md)

**Current boundary:** one real adopter capture, completed replication, deliberate-failure cleanup and inbound-denied no-login Windows first boot are [recorded below](#recorded-qualification-2026-12-04). This is bounded evidence, not production certification. CI input requests are not images.

## What this image is

Edit [`images/windows/image.json`](../../images/windows/image.json). This is **Windows Server 2025 Datacenter, current LTSC, x64 Gen2**, using the ordinary `MicrosoftWindowsServer:WindowsServer:2025-datacenter-g2` Marketplace offer, pinned to `26100.33828.261112`. It is not Azure Edition, an evaluation ISO, Windows client or AVD multi-session. The Marketplace response has no purchase plan. The normal Windows Azure VM price includes its applicable Windows Server licensing; no Azure Hybrid Benefit entitlement, customer licence or Azure Edition feature is assumed. The resulting image does not grant rights to run Windows elsewhere.

The editable OS disk is 128 GiB (at least the pinned base's requirements), generalized OS-only; no data/state disk is captured. Packer 1.16.3 and Azure plugin 2.6.5 use the same [checksum lock](../../tools/packer.json) as Ubuntu. The tool installer only supports disposable Linux x86_64 builders, not a developer Mac. Packer core's BUSL-1.1 and the Azure plugin's MPL-2.0 are separate from this repository's MIT licence: see the [licensing note](../builders.md#packer-licence-boundary) and upstream terms before offering paid hosted building.

## Read metadata before creating a definition

The pinned base advertises acceleration and hibernation support, both `True`, and security capability `TrustedLaunchAndConfidentialVmSupported`. The selected definition preserves the **TrustedLaunchSupported subset**; it does not claim a confidential-computing image. Packer builds a Standard Gen2 VM, without enabling Trusted Launch, vTPM, secure boot, hibernation, confidential computing or new subscription features. A `TrustedLaunchSupported` definition can serve Standard Gen2 consumers; capability metadata is not evidence that these other configurations were tested. Never silently turn a base's support flag into an enabled VM feature.

The shared read-only checker verifies version/x64/V2, both support flags, Windows OS/no purchase plan and this explicit security-subset policy. It rejects a different base or definition before starting paid compute. These are creation-time decisions: gallery feature updates can be refused, even on an empty definition. Do not repair a mismatch by deleting another image or version; review a new definition or separately authorized empty-definition recovery.

## Execute the no-Azure tutorial first

Use a disposable Linux x86_64 host with Python 3, PowerShell (`pwsh`) and GNU coreutils `timeout`, or the GitHub-hosted CI runner. No Windows guest, Azure login or licence activation is performed here. The CI executes these exact two blocks with its repository/run/source/version environment, and retains `image-windows` as an **attested input request**, not a captured image.

<!-- windows: offline -->
```bash
export PACKER_BIN="$RUNNER_TEMP/windows-packer-tools/packer"
export PACKER_PLUGIN_PATH="$RUNNER_TEMP/windows-packer-tools/plugins"
python3 scripts/install-packer.py "$RUNNER_TEMP/windows-packer-tools"
"$PACKER_BIN" fmt -check -diff images/windows
"$PACKER_BIN" validate -var-file=examples/windows/offline.pkrvars.json images/windows/windows.pkr.hcl
pwsh -NoLogo -NoProfile -File scripts/check-windows-scripts.ps1
timeout --version > /dev/null
```

<!-- windows: offline -->
```bash
python3 scripts/check-marketplace.py --image windows --subscription offline-fixture --location offline --metadata examples/windows/base-metadata.json
python3 scripts/catalog.py validate
export BUILD_RUN_ID="$GITHUB_RUN_ID"
python3 scripts/packer.py prepare --image windows --version "$IMAGE_VERSION" --directory "$RUNNER_TEMP/windows-image"
python3 scripts/packer.py verify --image windows --directory "$RUNNER_TEMP/windows-image"
```

Packer `validate` loads the pinned plugin, fixture variables and source paths, but does not deploy or prove WinRM, updates or Sysprep. PowerShell parsing on Linux is syntax validation, not Windows execution. On an individual host, set `RUNNER_TEMP` to disposable storage, `IMAGE_VERSION` to a numeric version, and the `GITHUB_REPOSITORY`, `GITHUB_SHA`, `GITHUB_RUN_ID` and `BUILD_RUN_ID` source/run bindings yourself; CI sets these for you.

## Prepare a protected adopter

Follow [the Ubuntu bootstrap](ubuntu.md) for private gallery, own-Bicep preview, exact immutable environment OIDC subject and main-only protection. Create a **separate Windows build group/identity**, empty before each run, and a new Windows definition in the existing gallery. Generate its definition parameters from the spec; keep `existingGallery=true`, `manageDiskPublisher=false`. Do not redeploy unrelated definitions. Run the following read-only check with the adopter's explicit subscription and region **before its first definition deployment**, then review the Bicep what-if:

```bash
python3 scripts/check-marketplace.py --image windows --subscription "$AZURE_SUBSCRIPTION_ID" --location "$IMAGE_LOCATION"
python3 scripts/catalog.py parameters --image windows > "$RUNNER_TEMP/windows-definitions.json"
```

`infra/packer-identity.bicep` with `windowsBootstrap=true` permits only the existing temporary VM/disk/snapshot/network/deployment lifecycle plus `Microsoft.Compute/virtualMachines/extensions/{read,write,delete}` at that **dedicated build group**, for the Custom Script bootstrap. The second assignment permits only reads and version creation at **this one Windows definition**. No Key Vault/storage/account/role-management/subscription grant, provider registration or reused NixOS publisher credential is needed. Default `windowsBootstrap=false` leaves Ubuntu's permissions unchanged. Scope/tag/name the identity and preview the exact creates before applying it.

Configure `PACKER_WINDOWS_AZURE_CLIENT_ID` and `PACKER_WINDOWS_BUILD_RESOURCE_GROUP`, alongside the existing subscription/tenant/gallery/region variables. These have **no fallback** to the Ubuntu or NixOS identity. The public source repository needs no Azure variables. In the private adopter, enable Actions, dispatch CI for image `windows` and the new numeric version, wait for **all five jobs** at current main, temporarily set `IMAGE_FACTORY_PUBLISH_ENABLED=true`, then manually run Publish image with `image=windows`, that successful current-source `buildRunId`, and `enablePublish=true`. The protected `image-publish` environment and global publication concurrency still apply. Restore the opt-in to false after the run. Never edit an old input request to match changed scripts.

## Actual build sequence and exposure

1. The wrapper verifies the exact source/request/tool/script hashes, empty group and live base/definition features, then determines the hosted runner's globally routed IPv4 `/32`.
2. Packer creates a temporary Standard_D4s_v5 VM and network. A Compute Custom Script extension reads **credential-free** bootstrap code from IMDS user data and configures WinRM **HTTPS TCP5986**, restricted to the runner `/32` by the NSG and guest firewall. HTTP WinRM and RDP guest rules are disabled. `skip_create_build_key_vault=true` avoids Packer's default temporary Key Vault. No new provider registration or Internet-wide inbound allowance is authorized.
3. The certificate is temporary and self-signed: `winrm_insecure=true` disables chain/hostname validation, **not TLS encryption**. This is public-IP communication with a transient runner-only rule, not private networking or an authenticated public CA endpoint. The wrapper checks every observed inbound allow rule and stops if broader than that exact TCP5986 `/32` rule.
4. Packer generates its temporary administrator credential internally; do not print it, use debug/request tracing, put it in user data or commit it. The baseline verifies Server build 26100 and both Windows Azure agent services, preserves supported defaults and firewall inbound-deny, and records source/hotfix metadata in `C:\ProgramData\ImageFactory`.
5. Two bounded native Windows Update software-install passes, each followed by a restart, apply selected non-hidden automatic software updates and record IDs/results. The pinned core PowerShell provisioner runs these as local `SYSTEM` scheduled tasks with an empty SYSTEM password, not a remote network logon (WUA installation cannot simply use remote COM); no extra administrator credential is supplied. No third-party update plugin or remote downloaded script is used. Rolling update services make this **not byte-reproducible**. Installation errors fail, rather than producing a misleading success. This is not a permanent patch-management service or a promise of zero future applicable updates.
6. The final script installs credential-free first-boot cleanup (preserving any existing SetupComplete), calls Sysprep `/oobe /generalize /quiet /quit` and waits for `IMAGE_STATE_GENERALIZE_RESEAL_TO_OOBE`. Cleanup removes the temporary WinRM listener/certificate/firewall rule and build account on a newly provisioned VM. It does not stop the transport before the final Sysprep command completes. No AVD agent, FSLogix, host-pool token, domain join or new security feature is baked in.
7. Packer powers off/generalizes and captures directly into one excluded-from-latest Standard_LRS gallery replica. Only a **Succeeded / Completed** version gets a cloud provenance manifest and `<image>/<version>` release, with no fabricated local VHD hash.

A separate GNU `timeout` stops Packer at **90 minutes**, even if wrapper inventory calls block, with up to two minutes for SDK termination before force-kill. The wrapper also checks its deadline, terminates its process group, inventories only its run prefix and allowlisted resource types, and deletes remaining owned VM/extension/disk/network resources with a non-replay intent ledger. Workflow timeout leaves cleanup time beyond the builder deadline. The opt-in `exerciseFailure=true` publisher mode exits with `FACTORY_EXPECTED_FAILURE_42` after an actual WinRM connection, before customization or capture; it intentionally uses Packer `-on-error=abort` so the independent wrapper must remove the real leftovers. Expect a failed publisher run, no version/release and a cleanup-complete status; this is not a successful image build. Do not rerun an ambiguous deletion or capture; inspect first. CI-only inputs cost no Azure compute; actual Windows PAYG compute, disks, PIP, replica and retained consumer disk are billable.

## Consumer acceptance boundary

The operator-selected published `image-host:0.3.0` pattern exposes Windows/secure-password parameters, but its Windows preview also plans `MicrosoftAntiMalware` when `allowExtensionOperations=false`. Its underlying AVM VM defaults the Windows anti-malware extension on, and the pattern does not expose that disable switch. **That six-resource preview was not applied.** This does not show that every Windows configuration fails; it means the pattern cannot express this qualification's no-extension configuration as requested.

The qualified fallback uses public `br/public:avm/res/compute/virtual-machine:0.15.0`, the same underlying VM-module version, with `extensionAntiMalwareConfig: { enabled: false }`, `allowExtensionOperations=false` and **`encryptionAtHost=false` explicitly**. The module's encryption-at-host default otherwise requires a subscription feature; do not register that feature just to make this ordinary qualification work. Use an exact image version, no public IP, deny-only inbound NSG, and a private subnet with `defaultOutboundAccess=false`. Use Windows `patchMode='Manual'`, `patchAssessmentMode='ImageDefault'` and `enableAutomaticUpdates=false` for this short test, not Linux-only patch mode `ImageDefault`.

Both published interfaces accept an empty security selector (omit the profile), `TrustedLaunch` or `ConfidentialVM`, not literal `Standard`. Omission is not proof of Standard: inspect the live VM response. Generate a strong consumer password **in process memory only**, submit it through a secure ARM parameter via stdin without a plaintext file, command argument, environment or output, then discard it. No login or credential is needed for evidence. Compile and freshly review the chosen module's exact resources before deployment; never apply an unexpected extension, public IP or unrelated change.

Observe deployment/provisioning state, reported Windows version, agent Ready and actual networking, then promptly deallocate. Do not call this login, reboot, workload, AVD, Trusted Launch, hibernation or performance qualification.

## Recorded qualification (2026-12-04)

One private adopter built `windows/0.1.0` from public source `25ca47c24081076130424f11270925d8ad765183` in North Europe, using the base and tools pinned above. Public main and the current-source adopter input CI each passed all five jobs before publication.

- **Actual build:** baseline agent checks passed; native update rounds completed with counts **3 then 0**, with a restart after each; Sysprep reported the generalized OOBE state. Packer took **21 min 34 s**; its wrapper window was **1,307.695 s**. Version provisioning succeeded and the one Standard LRS regional replica reached **100% / Completed**, excluded from latest. The immutable per-image release/tag and manifest bind the qualified source; this is not a publicly shared gallery image.
- **Actual deliberate failure:** HTTPS WinRM connected through TCP 5986 restricted to the live runner's exact `/32`; the guest printed the expected marker and exited **42**, before customization/capture. Packer intentionally skipped its cleanup. Six successful physical deletion intents removed the six top-level resources, including the VM's cascaded bootstrap extension: **seven observed resources**, then independent inventory `[]` and no version. Packer took **3 min 57 s**; the wrapper window was **316.470 s**. The successful run's final independent build-group inventory was also `[]`.
- **Actual consumer:** the native AVM fallback provisioned successfully with no public IP, no VM extensions and deny-only inbound rules. The control plane reported **Windows Server 2025 Datacenter, 10.0.26100.33828**, agent **Ready / 2.7.41491.1243**, observed **185.795 s after deployment start**. That is a deployment/polling upper bound, not isolated boot time. It was promptly deallocated; the deployment-to-confirmed-deallocation window was **217.394 s**. Its retained **128 GiB Standard LRS** OS disk was independently checked. Build and consumer VM responses reported **Standard** security; no other security mode was qualified.
- **Cost boundary:** the two builder-wrapper windows plus consumer window give a conservative compute-only envelope of about **USD 0.192** at that day's regional Windows PAYG retail rates. Estimated incremental Azure qualification spend was **under USD 1**, not a posted invoice or a promise of zero charges. Disks, temporary PIP, replica storage, CI and ongoing retention are separate; deallocation ends VM compute, not disk/replica charges.

First-boot cleanup is installed by the build; no-login control-plane evidence cannot inspect every cleanup action inside the consumer. No administrator login, consumer reboot, workload, activation audit, AVD session, Trusted Launch, confidential computing, hibernation or performance acceptance is claimed. [AVD remains a future spec](../avd-next-spec.md), not a built image.
