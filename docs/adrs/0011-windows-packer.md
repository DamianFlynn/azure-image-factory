# 0011 — Windows Server Packer build without temporary Key Vault

Date: 2026-12-04
Status: Accepted (implementation choice, not runtime acceptance)

## Context

The factory needs a Windows image with independently qualified servicing/generalization, not a Linux template with `os_type` changed. Windows Server 2025 is current LTSC. Azure Edition and AVD introduce different edition/features/licensing questions that this general server image does not need. Packer normally uses a temporary Key Vault for Windows WinRM certificates; granting vault access or registering a provider is unnecessary here.

## Decision

Use the ordinary pinned Windows Server 2025 Datacenter Gen2 Marketplace base, 128-GiB editable OS disk and the existing checksum-pinned Packer/Azure plugin. The official plugin's supported `skip_create_build_key_vault`/Custom Script/user-data mechanism configures a temporary self-signed HTTPS listener, runner-address `/32` ingress and no HTTP/RDP guest allowance. Independently authored PowerShell performs minimal baseline, two native update/restart passes and Sysprep, with credential-free first-boot cleanup.

A separate Windows build group/identity has temporary compute/network/deployment lifecycle and conditional VM extension lifecycle; the other assignment is only at its Windows gallery definition. Existing Ubuntu permissions and NixOS publisher are not expanded. Windows has explicit adopter variables with no credential fallback. An independent process timeout stops the Windows builder at 90 minutes and leaves cleanup time; Ubuntu retains its 45-minute limit.

Derive both support flags from live pinned Marketplace metadata before the first definition deployment. The reviewed base's combined Trusted Launch/confidential capability is narrowed to **TrustedLaunchSupported**, not confidential computing. Build targets Standard Gen2; the minimal consumer omits its security profile and must report the live observation, not infer Standard mode from omission. Do not claim Trusted Launch, hibernation or confidential VM qualification from support metadata. Reject metadata/security/plan mismatches before compute rather than discovering immutable feature conflicts after capture.

The published image-host 0.3.0 Windows preview plans an anti-malware extension despite `allowExtensionOperations=false`, without exposing the underlying disable switch. Do not apply that incompatible no-extension preview. The qualified fallback uses public AVM VM 0.15.0 with the extension explicitly disabled and `encryptionAtHost=false`, after a fresh review; no subscription feature is registered. Its administrator password exists only in process memory and secure ARM stdin. Record the actual capture, replication, release and inbound-denied no-login consumer in the [Windows tutorial](../images/windows.md#recorded-qualification-2026-12-04).

## Consequences

Self-signed TLS lacks certificate-chain/hostname validation; encryption and runner-only network isolation are not a private runner or public CA identity. Native rolling Windows Update is not byte-reproducible, and two passes are not a perpetual patch service. The administrator credential must never be logged, placed in user data or committed. First-boot cleanup is installed by the image build; no-login control-plane acceptance alone cannot inspect every guest cleanup result.

Gallery support metadata is not evidence that every supported security configuration works. Real capture, replication, release and Windows no-login boot remain separate from fixture validation. Retained replica/consumer disk storage stays billable after deallocation. [AVD](../avd-next-spec.md) remains a documented future spec behind separate approval and licensing/acceptance.
