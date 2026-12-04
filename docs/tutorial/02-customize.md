# Make the image yours

Start in the clean Linux checkout from [Build your first NixOS image](../images/nixos.md). In Actions, make the equivalent edits on a branch in your fork, commit them and open a PR; CI evaluates and builds that branch. After merging, build a fresh numeric version on main for publication.

Your main edit point is [images/nixos/site.nix](../../images/nixos/site.nix). A NixOS module is a function returning settings; lists use spaces, statements end in semicolons, and `{ ... }: { }` is an empty module. Settings from your module merge with the factory defaults. See the [small primer](../02-concepts.md).

> These exercises **replace** `site.nix` one example at a time. Use a clean tutorial clone, not a checkout with changes you want to keep. Each linked example is complete and copy-pasteable. To keep several settings, combine their attributes as in the final example.

## 1. Add packages

Copy [the package example](../../examples/site/packages.nix). It adds `tree` and `btop` to the tools already provided.

<!-- tutorial: shell -->
```bash
cp examples/site/packages.nix images/nixos/site.nix
nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.environment.systemPackages --apply 'ps: builtins.any (p: (p.pname or "") == "tree") ps'
test "$(nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.environment.systemPackages --apply 'ps: builtins.any (p: (p.pname or "") == "tree") ps')" = true
```

Expect `true`: the resolved system configuration includes `tree`. The final step builds a VHD from all the examples together. On a VM made from it, `tree --version` confirms the installed tool.

## 2. Add a user with a public SSH key

The default Azure administrator is `sysadmin`; Azure supplies its public key at deployment time. This example adds a separate user named `operator`. Members of `wheel` have passwordless sudo, so give this access only to trusted administrators.

For this local exercise, generate a throwaway key. For a real image, use your administrator's **public** key instead. Never commit the private half or publish this training profile as your production access policy.

<!-- tutorial: shell -->
```bash
keydir=$(mktemp -d)
ssh-keygen -q -t ed25519 -N '' -f "$keydir/admin"
cp "$keydir/admin.pub" images/nixos/admin.pub
cp examples/site/user.nix images/nixos/site.nix
git add -N images/nixos/admin.pub
nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.users.users.operator.extraGroups
test "$(nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.users.users.operator.openssh.authorizedKeys.keyFiles --apply 'xs: builtins.length xs')" = 1
test "$(nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.services.openssh.settings.PasswordAuthentication)" = false
```

Expect `["wheel"]`. The next checks succeed silently: one public-key file is included and password authentication is off. `git add -N` makes a new file visible to the Git-backed flake without committing its contents. Forgetting this is a common reason for “path does not exist”.

The complete module is [user.nix](../../examples/site/user.nix). After deploying your own rebuilt profile, verify `operator` with key-only SSH and `sudo -n true`; actual Azure SSH acceptance still needs your test. Root SSH is always forbidden by the factory.

## 3. Set time zone and locale

<!-- tutorial: shell -->
```bash
cp examples/site/locale.nix images/nixos/site.nix
nix eval --raw --no-update-lock-file .#nixosConfigurations.azure.config.time.timeZone
printf '\n'
nix eval --raw --no-update-lock-file .#nixosConfigurations.azure.config.i18n.defaultLocale
printf '\n'
test "$(nix eval --raw --no-update-lock-file .#nixosConfigurations.azure.config.time.timeZone)" = Etc/UTC
test "$(nix eval --raw --no-update-lock-file .#nixosConfigurations.azure.config.i18n.defaultLocale)" = en_GB.UTF-8
```

Expect `Etc/UTC` and `en_GB.UTF-8`. Change those values in [locale.nix](../../examples/site/locale.nix) to your choices. After rebuilding and deploying, `timedatectl` and `locale` show the guest's settings.

## 4. Turn Tailscale on or off

<!-- tutorial: shell -->
```bash
cp examples/site/tailscale-on.nix images/nixos/site.nix
test "$(nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.services.tailscale.enable)" = true
test "$(nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.services.openssh.openFirewall)" = false
echo 'Tailscale enabled; ordinary guest SSH ingress closed'
cp examples/site/tailscale-off.nix images/nixos/site.nix
test "$(nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.services.tailscale.enable)" = false
echo 'Tailscale disabled'
```

These checks confirm both toggles evaluate. The default is off. Enabling this path installs the daemon and closes ordinary guest SSH ingress; it **does not** create a tailnet or enroll the VM by itself. Before deploying it, follow [the guest identity, Key Vault and tag setup](../05-how-to.md#enable-or-replace-tailscale) and keep a recovery route. Do not enable it on your first Azure VM just to discover that no enrollment key was configured.

After rebuilding, `systemctl status tailscaled` and the selected state directory confirm the installed service; real enrollment and ingress must be tested separately on Azure. This factory uses normal SSH over Tailscale, not Tailscale SSH.

## 5. Turn Docker on or off

<!-- tutorial: shell -->
```bash
cp examples/site/docker-on.nix images/nixos/site.nix
test "$(nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.virtualisation.docker.enable)" = true
echo 'Docker enabled'
cp examples/site/docker-off.nix images/nixos/site.nix
test "$(nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.virtualisation.docker.enable)" = false
echo 'Docker disabled'
```

The default is off. Docker access is root-equivalent. When enabled, its data uses the state disk if selected, otherwise the OS disk. Published container ports are **overlay-only**, even with Tailscale disabled; do not expect an Azure NSG Allow to expose them. See [the container policy](../02-concepts.md#identity-is-selected-once-per-boot). After deploying your rebuilt image, use `docker info` to check the data root.

## 6. Change the state-disk label

<!-- tutorial: shell -->
```bash
cp examples/site/state-label.nix images/nixos/site.nix
nix eval --raw --no-update-lock-file .#nixosConfigurations.azure.config.fileSystems.\"/srv/state\".device
printf '\n'
test "$(nix eval --raw --no-update-lock-file .#nixosConfigurations.azure.config.imageFactory.stateLabel)" = work-state
```

Expect `/dev/disk/by-label/work-state`. The label is 1–16 letters, numbers, underscores or hyphens. This changes what the guest looks for; it **does not create, label or format a disk**. Use an independently prepared ext4 consumer disk and the [state migration instructions](../04-consuming.md#optional-state). After deployment, `findmnt /srv/state` confirms the actual mount; without a disk the image still boots using OS-disk fallback.

## 7. Import your own module

Keep larger changes in a separate file and import it from `site.nix`:

<!-- tutorial: shell -->
```bash
cp examples/site/extra-tools.nix images/nixos/extra-tools.nix
cp examples/site/import-module.nix images/nixos/site.nix
git add -N images/nixos/extra-tools.nix
nix eval --raw --no-update-lock-file .#nixosConfigurations.azure.config.environment.etc.factory-module-example.text
test "$(nix eval --raw --no-update-lock-file .#nixosConfigurations.azure.config.environment.etc.factory-module-example.text)" = 'hello from your module'
```

Expect `hello from your module`. [The imported module](../../examples/site/extra-tools.nix) writes `/etc/factory-module-example`. After rebuilding and deploying, reading that file confirms the module's result.

## 8. Rebuild the combined example

[combined.nix](../../examples/site/combined.nix) combines packages, the test user, locale, a module, Docker enabled, Tailscale disabled and the `work-state` label. The public key and imported file created above must still exist.

<!-- tutorial: shell -->
```bash
cp examples/site/combined.nix images/nixos/site.nix
nix build --no-update-lock-file .#default --out-link result-custom -L
CUSTOM_SYSTEM=$(nix build --no-update-lock-file .#nixosConfigurations.azure.config.system.build.toplevel --no-link --print-out-paths)
test -x "$CUSTOM_SYSTEM/sw/bin/tree"
test -x "$CUSTOM_SYSTEM/sw/bin/btop"
test "$(readlink "$CUSTOM_SYSTEM/etc/localtime")" != ''
grep -Fq "$(cut -d ' ' -f 1,2 "$keydir/admin.pub")" "$CUSTOM_SYSTEM/etc/ssh/authorized_keys.d/operator"
grep -q en_GB.UTF-8 "$CUSTOM_SYSTEM/etc/locale.conf"
test -e "$CUSTOM_SYSTEM/etc/systemd/system/docker.service"
test ! -e "$CUSTOM_SYSTEM/etc/systemd/system/tailscaled.service"
grep -q work-state "$CUSTOM_SYSTEM/etc/fstab"
grep -qx 'hello from your module' "$CUSTOM_SYSTEM/etc/factory-module-example"
echo 'Custom VHD built; packages, public key, locale, service policy, state label and module are in its system closure'
```

Expect `result-custom` to point to a new VHD output and the final confirmation line. These checks inspect the actual built system closure, not just the text you edited. The [system closure](../02-concepts.md#closure) is the software/configuration installed into that image. Evaluation confirms each setting; this build also confirms the combined profile produces a disk. These are not claims of Azure login, Tailscale enrollment or Docker ingress acceptance.

For any single example, use the same `nix build --no-update-lock-file .#default -L` command from the build tutorial after copying it to `site.nix`. Each result is a new image; editing a Nix file does not change an already-deployed VM.

## 9. Return the tutorial checkout to defaults

Only do this in the clean exercise checkout: these commands intentionally discard its sample overlay and delete its throwaway key.

<!-- tutorial: shell -->
```bash
git restore images/nixos/site.nix
git restore --staged images/nixos/admin.pub images/nixos/extra-tools.nix
rm images/nixos/admin.pub images/nixos/extra-tools.nix
rm -r "$keydir"
git diff --exit-code
```

Expect no diff. In your real fork, keep and commit your chosen public configuration instead, then merge its PR and build main in Actions.

## Keep secrets out

Everything copied into the Nix store can be read by local users and may be present in public CI artifacts. Never put passwords, private SSH keys, API tokens, Tailscale auth keys, registry credentials or environment files containing secrets in `site.nix`, a module or cloud-init user data. Azure injects your **public** administrator key during VM deployment. Fetch runtime secrets using the VM's managed identity and your secret store; the optional Tailscale path already supports Key Vault. No secret is needed to build an image.

**Next: [Publish to your gallery](03-publish.md).**
