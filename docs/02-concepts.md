# Nix and NixOS in plain language

## Nix versus NixOS

**Nix** is the build tool and package manager you install on a Linux builder. **NixOS** is the Linux operating system it assembles into your image from configuration files; your builder does not need to run NixOS.

## Flake

A flake is a project with a `flake.nix` entry point describing inputs and outputs. In `nix build .#default`, `.` means this project and `default` selects its Azure VHD output.

## Lock file

`flake.lock` records exact input revisions and content hashes, much like a dependency lock file in other ecosystems. Normal builds use that file unchanged; updating dependencies is a separate reviewed change.

## Module

A NixOS module supplies settings such as packages, users and services. The module system combines them, checks types and builds the resulting operating system; `site.nix` is your small module on top of the factory defaults.

## Closure

A closure is an output plus all the software and configuration it depends on, stored under `/nix/store`. The system closure is what is installed into the disk; the VHD adds its partitions, filesystem and boot configuration around it.

## Generation

A generation is a saved NixOS system configuration that can be selected at boot or during an in-place switch. This factory's normal release/rollback unit is instead an **immutable gallery image version** and a newly deployed OS disk; it does not manage in-place generations across your fleet.

## Build versus deployment

`nix build` creates an image on the builder, not in Azure. Publishing imports that disk into a gallery; deploying a VM chooses an exact gallery version and supplies its administrator public key and network.

## An image is not an environment

The factory emits a generalized **OS-only** fixed VHD and a provenance manifest. It contains neither an administrator credential nor a pre-enrolled overlay identity, workload payload, vendor agent binary checked into Git, or persistent data disk. Cloud-init's Azure datasource maps Azure's supplied administrator name and public key; the declared fallback administrator is `sysadmin`. Root/password SSH is disabled, wheel has passwordless sudo and optional Docker group membership is root-equivalent. Treat provisioning data and root access accordingly.

The default guest permits SSH port 22; an adopter supplies a restrictive Azure NSG and private/trusted route. The optional Tailscale module closes that guest port on ordinary interfaces and allows SSH on `tailscale0`; it is not Tailscale SSH. Keep a tested recovery route. Enrollment is bounded and fails open for host boot, not for network access: no tag, bad tag, unavailable IMDS/vault or expired key does not prevent boot, but may leave the machine unreachable through the overlay.

## Identity is selected once per boot

`/srv/state` looks for an ext4 filesystem with LABEL `factory-state`. The image never formats it and tolerates absence/blank media. When mounted **before identity selection**, `/srv/state/identity/{ssh,tailscale}` holds host identity; otherwise `/var/lib/factory-host-identity` on the OS disk does. One service generates or validates ED25519 and RSA host keys before SSH and the Azure Linux agent start. The agent's `OS.SshDir` points at the selected runtime directory. Cloud-init may install the **administrator's public key**, but does not generate a second **host identity**.

Trade-offs: state-disk retention preserves identity across OS replacement, but cloning that disk duplicates SSH/overlay identity; it is sensitive data requiring encryption, controlled backups and ownership. OS fallback preserves identity on reboot, **not** replacement of the OS disk. A late state mount never changes this boot's selected identity; switching on a later boot requires deliberate stopped-service migration, or a planned new host-key trust ceremony. Do not copy identity from a running daemon. Corrupt or unsafe key paths fail closed rather than silently replacing identity. Missing state is not an invitation to format a disk.

Optional Docker follows the same selection: `/srv/state/docker` or OS fallback `/var/lib/factory-docker`. It uses overlay2, bounded JSON logs and a DOCKER-USER guard for published ports (only the overlay ingress, established responses and container traffic are allowed). Default is disabled; non-overlay container exposure requires an explicit reviewed policy change, not merely an NSG rule.

## One code source, small private overlays

**Recommendation: a maintained fork with a single site overlay**, not a separately edited second factory. Upstream is the source of truth for modules, build/publish scripts, infrastructure and tests. The adopter owns only `images/nixos/site.nix`, bootstrap parameters, GitHub variables/environment approvals and downstream VM deployment. This fits GitHub's fork/update tools and keeps publication of private overlays within the adopter's repository; private users may instead create a private import with an upstream Git remote because GitHub may not allow a private fork of a public repository.

Update procedure:

1. Record the upstream full commit you adopt in your private change record. Fetch upstream, merge its reviewed main commit into an update branch, and leave the site overlay as the only intentional code delta.
2. Review changed lock/module/workflow/role behavior; resolve any site conflict rather than overwriting either side. Run the entire no-auth CI suite, with any optional profiles separately qualified.
3. Build a new numeric version from the resulting private main, review provenance and publish through that repository's own FIC/environment. Never reuse the public repository's identity or artifacts for a private overlay build.
4. Test a disposable VM and rollback before promoting consumers. Send generic fixes upstream; do not make durable private edits to copied helpers.

Alternatives: exported `nixosModules.default` and `.azure` support a pinned flake input in a thin Nix consumer; however publication workflows are **not reusable workflow_call APIs** in this first cut, so that approach would require separately maintained orchestration. A one-time template without scheduled upstream merges drifts. Choose the fork/import-with-overlay recommendation unless willing to own that extra integration.

Example `site.nix` (no secret values):

```nix
{ ... }: {
  imageFactory.tailscale.enable = true;
  imageFactory.docker.enable = true;
}
```

Operator tools are deliberately modest and free-software by default: Git, direnv, curl, jq, Vim, tmux, htop, ripgrep, rsync and DNS tools. Add Azure CLI or other tooling in the overlay after size/licence review. Login uses maintained fastfetch and Starship, ASCII-safe by default; fastfetch runs only on interactive SSH login with a terminal, never on SCP/automation.
