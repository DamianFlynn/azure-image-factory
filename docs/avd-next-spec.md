# Next specification: AVD multi-session (not implemented)

[Windows Server tutorial](images/windows.md) · [Add an image](adding-images.md)

This is a **future design boundary**, not an image spec in the executable catalogue. No AVD image, agent registration, host pool, identity join, profile store or licence entitlement has been created or tested by this factory.

## Different base and acceptance

A future AVD image would use an explicitly pinned **Windows 11 Enterprise multi-session** Marketplace release (for example an appropriate `MicrosoftWindowsDesktop:windows-11` AVD SKU), not the Server 2025 Datacenter base. Select the then-supported release, inspect its exact architecture/Gen2/security/acceleration/hibernation metadata and licence/plan, and qualify it separately. Decide whether the Microsoft 365 Apps variant is required, rather than adding Office by accident. Do not select `latest` or claim a proposed SKU/version has been verified.

AVD acceptance also needs a host pool, application group/workspace, user assignment, supported identity/join method, outbound broker endpoints and a real eligible-user sign-in. A successful no-login VM boot is not a successful AVD session. The usual reverse-connect architecture does not require opening inbound RDP to the Internet.

## Licensing is not inherited from the Server test

Windows Server PAYG pricing does **not** grant Windows 11 Enterprise multi-session/AVD access rights. Eligible internal users generally need qualifying Microsoft 365 or Windows Enterprise/Education per-user entitlements; external commercial use can have a different AVD per-user access-pricing path and limitations. Remote Desktop Services CAL rules for Server-based sessions are a different case. Confirm exact users, tenancy, commercial model, region and current terms before implementation; do not assume one subscription/tenant licence covers everyone.

Read Microsoft's current [AVD licensing/prerequisites](https://learn.microsoft.com/en-us/azure/virtual-desktop/prerequisites) and [licensing AVD](https://learn.microsoft.com/en-us/azure/virtual-desktop/licensing). Office applications, management/security tools and FSLogix have their own applicable entitlement requirements. This document grants no licence and is not legal advice.

## FSLogix and agents

- Decide whether the pinned base includes FSLogix; verify a supported version, service state and patch policy, rather than silently bundling a random installer. FSLogix profile containers need a separately designed supported SMB service (such as Azure Files or Azure NetApp Files), identity/authentication, share/NTFS permissions, capacity/IOPS, availability, backup and profile settings. A local image disk is not the profile store. See [FSLogix prerequisites](https://learn.microsoft.com/en-us/fslogix/overview-prerequisites).
- Preserve the Azure VM Agent and supported Windows servicing state. Determine the supported lifecycle of the AVD Agent and Agent Boot Loader; validate the resulting host registration/health in a separate deployment. Marketplace preinstallation is not proof of registration or health.
- Never bake a reusable host-pool registration token, user password, storage key, domain-join credential or existing host identity into a generalized image. Supply short-lived registration/join material at deployment with appropriate secret handling, rotate it, and keep it out of provenance/logs.
- Validate FSLogix attachment, user profile persistence, broker connection, user sign-in/out, app delivery and update/reboot behavior before marking AVD qualified. Those are deliberately outside the Server no-login qualification.

**Gate:** obtain separate owner approval, licensing confirmation, scope/budget and a real AVD acceptance plan before adding an executable AVD spec or creating its resources.
