# How-to guides

## Cut a version

Review a main commit, choose an unused `major.minor.patch`, and run CI manually with `version`. All jobs must pass. Check source, lock hash, OS-only fixed-VHD shape and image digest in the artifact. Publish within three days using that run ID through the protected environment and both opt-ins. The source must still equal current main; rebuild after any intervening merge. Never overwrite a gallery version or reuse a version number for a different source. GitHub reruns keep the chosen version; they are not new releases. Use a major/minor bump for contract changes and a patch for compatible image changes; while 0.x, a breaking contract bumps minor.

## Add another image definition

1. Add an independent definition under `images/<name>/` with its own locked inputs, builder, manifest schema and hosted tests; changing an image-definition label does not magically build Ubuntu or Windows.
2. Add a separate pinned AVM image-definition module to `infra/gallery.bicep`, with its correct OS/generation/architecture/security contract and a separately scoped version assignment. Keep module deployment names distinct. Review Marketplace plan/licence obligations if relevant.
3. Add no-auth CI jobs/artifact names and a corresponding explicit publisher verification contract. The current publisher intentionally accepts **only one Linux V2 generalized OS VHD**; don't weaken its checks to sneak in a different disk format or data disk.
4. Review the infrastructure preview, update reference/architecture/ADRs and qualify real boot in a disposable target before advertising the new image.

## Update nixpkgs or public modules

Change the full revision in `flake.nix` after reviewing public upstream changes, regenerate `flake.lock` on a trusted Linux Nix runner, and commit both together. Use `nix flake lock` only during an intentional update; production builds use `--no-update-lock-file`. Pin changes alter software and invalidate claims made for older binaries. Re-run hosted tests and a new VHD build; Azure requalification is required for promotion. Public AVM versions are explicit registry tags; change them in a dedicated reviewed PR, compile and review a fresh preview before applying.

## Roll back a consumer

Select a previously qualified exact version ID with the compatible state contract. Snapshot/backup the persistent disk; stop workloads; replace the VM/OS disk through the consumer's deployment code, keeping the state disk and recovery route. Verify the served SSH identity, hostname and agent after replacement. Never mutate the old gallery version. A rollback to a version predating a state schema migration may be unsafe even though its OS boots. Keep a separately tested data restore path.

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

Disable publishing and remove/disable the FIC first. Inventory versions, references and retained upload disks; consumers can depend on old versions in other groups/subscriptions. Back up or export what is needed and remove consumers before deleting required versions. Revoke any residual managed-disk access, then delete only confirmed factory-owned unattached temporary disks. Separately approve gallery/version deletion, UAMI/RBAC/custom-role cleanup and group deletion. An incremental Bicep deployment does not remove omitted resources. No teardown script, deletion cascade, cost-free retention or automatic rollback is supplied. Never delete the group to fix a partial publish without checking every resource and consumer.
