# Operations, tests and troubleshooting

## Validation scope

CI runs without Azure credentials on pushes to main, PRs (including forks under GitHub approval policy) and manual dispatch. The offline job runs Python contracts, the tracked-file safety guard, shell checks and public AVM Bicep compilation. The configuration job evaluates the locked image contract. The boot job uses hosted QEMU/KVM to prove identity selection, fallback reboot reuse, seeded labelled-state reboot, SSH policy, noninteractive shell cleanliness, optional Docker startup/backend selection and the firewall guard's presence. The VHD job builds the production default image, validates its fixed footer/type/alignment, records hashes and uploads a short-lived artifact.

The hosted boot test disables Azure cloud-init and the agent runtime because QEMU has no Azure endpoint. Consequently it **does not prove** Azure admin injection, IMDS/OVF hostname, agent readiness, live Key Vault/Tailscale enrollment, real overlay packet filtering, Azure import/replication or production-profile boot. Optional Tailscale behavior has offline settings validation but not a live-tailnet test; Docker's complete network/replacement contract needs additional acceptance testing. The README status and exact CI run are the source for completed evidence, not the mere existence of a test file.

Earlier related images were published as 0.1.7–0.1.11; 0.1.11 had verified real boot/redeploy with retained SSH identity and agent readiness. Login refinements, operator tools and Docker had entered the reviewed source snapshot for the next image. This public foundation and nixpkgs pin are new: **do not claim those historical Azure results for this edition**. No public image version is tagged merely by preparing this repository.

## Troubleshooting: symptom → cause → fix

| Symptom | Cause | Fix |
| --- | --- | --- |
| `DeploymentActive` immediately inside a bootstrap deployment | A nested module reused its still-running parent deployment name | Give parent and child distinct names; this template derives child suffixes. Waiting and retrying an identical collision does not fix it. |
| Gallery creation asks for `Microsoft.Compute/SIGSharing` registration although private RBAC was intended | Sending an unnecessary explicit `sharingProfile` can activate the sharing-feature dependency | Omit the optional profile for ordinary RBAC-only behavior; do not broaden sharing or register a feature reflexively. Review partial resources before recovery. |
| VHD gallery import requests a storage account key or `listKeys` despite OAuth blob upload | That storage-backed gallery source path still asks for account-key authorization | Use the managed-disk upload/import route provided here; no storage account/key fallback is included. The disk-specific temporary SAS is still a sensitive credential. |
| Managed-disk grant response exists but uploader says no URI | Compute/CLI response field casing differs | Accept `accessSAS` or legacy `accessSas`; never print the response or raw AzCopy plans/logs. |
| Data/temporary disk appears under a different `/dev/sdX` after deployment | Device letters are unstable with Azure temporary/data disks | Mount by reviewed filesystem label, not a Linux device letter; never auto-format the guessed disk. |
| Admin or hostname provisioning breaks after customizing `system_info` | Replacing a default attrset dropped NixOS distro/network defaults or default-user mapping | Explicitly retain distro `nixos`, network renderer `networkd`, users `[default]`, the default-user mapping and `preserve_hostname=false`; qualify on Azure. |
| SSH warns host identity changed shortly after first boot | cloud-init and OpenSSH both generated host keys | One identity generator before sshd; disable cloud-init generation/deletion and OpenSSH automatic generation. Don't confuse host keys with authorized login keys. |
| Azure Linux agent waits for an RSA public key while SSH works | Agent reads `OS.SshDir` / `Provisioning.SshHostKeyPairType`, not the custom SSH host-key list | Point agent at selected runtime identity with RSA, disable regeneration, order after identity readiness. Avoid an unmanaged manual symlink as the lasting fix. |
| Host key/overlay identity changes after OS replacement | Previous boot used OS fallback, or a new empty labelled disk changed backend | Restore deliberately stopped/consistent identity to the confirmed persistent disk before replacement; otherwise treat it as a new identity and verify out-of-band. |
| SSH works on loopback but not remotely | Default NSG restriction, optional overlay-only firewall, no enrollment or missing recovery route | Check intended route, NSG and guest policy first; inspect static enrollment result events, never dump tokens/auth keys. Do not enable password/root login as diagnosis. |
| Docker starts but published port is unreachable over the VNet | Intentional forwarded-ingress guard, not just host INPUT filtering | Use the approved overlay path or author/review a different policy. Test default and user-defined bridges plus firewall restart. |
| CI VM fails for lack of KVM or disk space | Hosted runner capability/closure size, not Azure permissions | Use a KVM-capable Ubuntu runner, inspect free space; SDK reclamation is restricted to the disposable runner. Do not install/clean the developer machine to work around it. |

## Publication failures and retained cost

Read `publication-status/import-status.json`: it records intent, confirmed creation, upload progress, revocation/deletion and replication completion. It contains resource IDs, not upload URIs. Never publish raw CLI debug output, AzCopy plans or job-private directories. A cancelled runner may not execute cleanup: revoke access to confirmed owned disks using your normal operator process, verify attachment, tags, createOption and size, and decide retention/deletion explicitly. An ambiguous create response is not proof of ownership.

If Azure imported successfully but cleanup or GitHub release failed, inspect the existing version and stored `published-manifest.json`; do not rerun creation with the same version. After operator review, finish cleanup and attach the verified manifest to the matching immutable GitHub release without rebuilding/overwriting the image. A retry as a **new** version is a different image release, not repair of history. Do not delete a gallery version already consumed by a VM to make the workflow green.

If OIDC fails, inspect exact issuer/audience/environment subject, immutable-subject settings, branch protections and identity **client** ID. Do not add a client secret or trust PRs. If authorization fails, compare the failed provider operation with the two intended roles before proposing any change. Never grant subscription Contributor/Owner to “see if it works”.

## Known limitations

No byte-identical VHD guarantee; no Microsoft NixOS support; no Trusted Launch/ARM64/Windows image; no extra community agents in the first cut; public-cloud-only enrollment helper; no automatic state migration or backup; no cross-tenant claim; no cleanup guarantee on cancellation; no environment bootstrap automation in CI; no security patch SLA. Every upstream-pin update requires test/requalification. Image software retains its own package licences; MIT is not a licence for every package in the closure.
