# Build your first NixOS image

You will build a 32-GiB Azure OS disk. You do not need an Azure subscription, a gallery or an Azure login yet. Choose **Actions** if you just want the image; choose **Linux** if you also want to learn how the build works.

## Route A: use GitHub Actions

1. Click **Fork** at the top of this repository. Open **your fork**, not the upstream project.
2. Open **Actions**. If GitHub asks, click **I understand my workflows, go ahead and enable them**.
3. Select **CI** in the left sidebar, then **Run workflow**. Choose branch **main**, image **nixos**, version **0.1.0**, and click the green **Run workflow** button.
4. Open the new run. Expect jobs named `offline`, `nix (configuration)`, `nix (boot)`, `nix (vhd)` and `docs-execution`. The VHD job usually takes about 10–15 minutes; the complete tutorial rehearsal can take longer. Queue time and cold downloads vary.
5. Wait for **all five jobs to turn green**. Open the run's **Artifacts** section and download **image-nixos** within three days. GitHub requires you to sign in to download artifacts.
6. Unzip it. You should have exactly these two files:

```text
manifest.json
os.vhd.gz
```

Open `manifest.json` in a text editor. Check `version` is `0.1.0`, `repository` is your fork, `commit` matches the run's commit, and `buildRunId` matches the number in its URL. Under `disks`, expect one `os.vhd`, `virtualBytes: 34359738368` and `bytes: 34359738880`. Schema 2 also records `image: nixos`, `builder: nix`, the spec hash and full VHD SHA-256. Nix version, locked nixpkgs revision, lock-file hash and state label are inside `builderDetails`. The compressed download is much smaller than the 32-GiB virtual disk; its exact size varies.

The publish workflow checks the full decompressed bytes, hash and VHD footer before requesting Azure access. You do not need to decompress the download on your laptop. Keep its run ID for [publishing](../tutorial/03-publish.md).

**You have built the first image.** Skip the Linux route if you prefer. Next, take the short file tour below and [customize your image](../tutorial/02-customize.md), or [publish the unmodified image](../tutorial/03-publish.md).

## Route B: build on Linux

### 1. Prepare a Linux machine

Use a disposable **x86_64 Linux machine or VM**, with Bash, Git, curl, Python 3, sudo, at least 8 GiB RAM and about 40 GiB free disk space. The image builder and VM test need hardware virtualization: `/dev/kvm` must be readable and writable. This tutorial is executed on GitHub's Ubuntu 24.04 x86_64 runners with KVM; it is not a cross-compilation recipe.

On macOS or Windows, the simplest verified route is **Actions above**. These commands do not run natively on Darwin or Windows. Apple Silicon/ARM builds, WSL2 and remote-builder configuration have not been tested here. A Linux VM needs nested virtualization exposed by its hypervisor; installing Nix alone does not provide it.

On a fresh Ubuntu machine, install the small host tools and check KVM:

<!-- tutorial: shell -->
```bash
sudo apt-get update -qq
sudo apt-get install -y git curl python3 xz-utils openssh-client acl
uname -m
test -r /dev/kvm && test -w /dev/kvm
df -h .
```

Expect `x86_64`. The KVM check succeeds silently. If it fails, stop and use Actions or enable nested virtualization and the appropriate `kvm` group access on your Linux host.

### 2. Install Nix and enable flakes

The following installs Nix 2.36.0 as a multi-user service. Read the downloaded installer before running it if your normal process requires that. Use a fresh machine for this exercise rather than replacing an existing Nix installation.

<!-- tutorial: shell -->
```bash
curl --fail --location https://releases.nixos.org/nix/nix-2.36.0/install -o /tmp/install-factory-nix
sh /tmp/install-factory-nix --daemon --yes
. /nix/var/nix/profiles/default/etc/profile.d/nix-daemon.sh
mkdir -p "$HOME/.config/nix"
printf 'experimental-features = nix-command flakes\n' >> "$HOME/.config/nix/nix.conf"
nix --version
sudo setfacl -m "u:$(id -un):rw,g:nixbld:rw" /dev/kvm
sudo -u nixbld1 test -r /dev/kvm
sudo -u nixbld1 test -w /dev/kvm
test -r /dev/kvm && test -w /dev/kvm
getfacl -p /dev/kvm
```

Expect `nix (Nix) 2.36.0`, then silent successful KVM checks. Nix builds run as separate `nixbld` users: your own KVM access is not enough. This ACL grants virtualization access to the build group and your explicit user on the disposable builder, without making the device world-writable; `getfacl` shows the resulting grants. Device recreation/reboot can reset it; shared builders need an administrator's persistent device-access policy.

In a new terminal, source that profile again if `nix` is not on your PATH. A [flake](../02-concepts.md#flake) is the repository's build entry point; enabling flakes lets you run its commands.

### 3. Clone the source

These commands use a new directory. If you already have a clone there, choose another location instead of overwriting your work.

<!-- tutorial: shell -->
```bash
mkdir -p "$HOME/Development/DamianFlynn"
git clone https://github.com/DamianFlynn/azure-image-factory.git "$HOME/Development/DamianFlynn/azure-image-factory"
cd "$HOME/Development/DamianFlynn/azure-image-factory"
git status --short
python3 scripts/catalog.py list
python3 scripts/catalog.py show --image nixos
python3 scripts/catalog.py validate
python3 scripts/catalog.py definition --image nixos
python3 scripts/catalog.py tag --image nixos --version 0.1.0
```

`git status --short` should print nothing. You are building the public source; switch `origin` to your own fork before pushing your changes later.

### 4. Build the image

<!-- tutorial: shell -->
```bash
nix build --no-update-lock-file .#default -L
```

The first run downloads Nix packages and builds the disk. Expect build logs followed by a successful exit and a `result` symlink in your working directory. `--no-update-lock-file` keeps the reviewed input versions fixed.

### 5. Find and inspect the VHD

<!-- tutorial: shell -->
```bash
VHD=$(find -L result -type f -name '*.vhd' -print -quit)
test -n "$VHD"
printf 'VHD: %s\n' "$VHD"
python3 -c 'import importlib.util,json,pathlib,sys; s=importlib.util.spec_from_file_location("artifact","scripts/artifact.py"); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print(json.dumps(m.inspect(pathlib.Path(sys.argv[1])),indent=2))' "$VHD"
du -h "$VHD"
```

The path is under `result/` and ultimately `/nix/store/`. Expect the inspection to report:

```json
{
  "file": "os.vhd",
  "lun": null,
  "bytes": 34359738880,
  "virtualBytes": 34359738368,
  "sha256": "<64 hexadecimal characters, specific to your build>"
}
```

The inspector rejects a wrong footer, dynamic VHD or incorrect length. `du` shows allocated host storage, not virtual capacity. A sparse file can occupy far less space and still be a **fixed-format** VHD. Do not copy it with a tool that expands holes onto an undersized filesystem.

A local build has no GitHub run/provenance record. The supplied publisher accepts a successful current-main **CI run**, not an arbitrary local VHD. Use local builds for learning and iteration; rebuild your final main commit in Actions before publishing.

### 6. Boot the factory's test VM

<!-- tutorial: shell -->
```bash
nix build --no-update-lock-file .#checks.x86_64-linux.boot -L
```

Expect the `factory-identity-and-access` test to pass. It boots QEMU, tests key-only SSH and sudo, checks clean noninteractive output, reboots and exercises a disposable labelled-state disk. This fixture disables Azure cloud-init/agent services and enables Docker for its assertions; it is **not a boot of your Azure VHD or your site overlay**.

To look around that fixture, build its interactive driver:

<!-- tutorial: shell -->
```bash
nix build --no-update-lock-file .#checks.x86_64-linux.boot.driverInteractive --out-link result-test-driver
export QEMU_OPTS='-display none'
```

This selects a headless guest; the Python console is your interaction channel. On the tested Ubuntu runner, unprivileged interactive QEMU still could not open KVM despite file ACLs, whereas daemon builds could. Run the interactive driver with sudo **only on your disposable, trusted-code builder**, rather than disabling host security controls:

<!-- tutorial: interactive -->
```bash
sudo env QEMU_OPTS="$QEMU_OPTS" ./result-test-driver/bin/nixos-test-driver --interactive
```

At the Python/IPython prompt (`>>>` or `In [1]:`), enter:

<!-- tutorial: console -->
```python
start_all()
machine.wait_for_unit("multi-user.target")
machine.succeed("cat /etc/os-release")
machine.succeed("systemctl is-active factory-host-identity.service")
print("TUTORIAL_CONSOLE_PASS")
exit()
```

You should see NixOS release information and `active`. The Python driver talks to the guest as root over its test channel; no guest password is needed. Use `machine.succeed("your Linux command")` to explore, then `exit()` to stop the VM. Never point this disposable test's formatting commands at a real disk.

## A five-minute source tour

| File | What you change or learn |
| --- | --- |
| [flake.nix](../../flake.nix) | Connects the pinned NixOS packages, Azure base and your site settings; exports the default VHD and tests |
| [flake.lock](../../flake.lock) | Records the exact input revision and content hash; commit it with intentional dependency changes |
| [site.nix](../../images/nixos/site.nix) | Your packages, users and site settings; start here rather than editing factory modules |
| [modules/default.nix](../../images/nixos/modules/default.nix) | Cloud-init, Azure agent, SSH policy, tools and optional features |
| [modules/identity.nix](../../images/nixos/modules/identity.nix) | Starts one host-key selector before SSH and the Azure agent |
| [modules/tailscale.nix](../../images/nixos/modules/tailscale.nix) | Optional outbound enrollment using a VM identity and Key Vault |
| [modules/containers.nix](../../images/nixos/modules/containers.nix) | Optional Docker storage and published-port guard |
| [modules/interactive.nix](../../images/nixos/modules/interactive.nix) | Interactive login tools, without banners in automation |
| [build.sh](../../images/nixos/build.sh) | CI wrapper that adds provenance and compresses the VHD |

You do not need to learn the Nix language before trying the examples. The primer explains [flake](../02-concepts.md#flake), [lock file](../02-concepts.md#lock-file), [closure](../02-concepts.md#closure) and [generation](../02-concepts.md#generation) in a few sentences.

## Change the disk specification

The default 32 GiB belongs to [this image's spec](../../images/nixos/image.json), not to the whole factory. For example, evaluate a 40-GiB variant, then return to the default:

<!-- tutorial: shell -->
```bash
python3 -c 'import json,pathlib; p=pathlib.Path("images/nixos/image.json"); s=json.loads(p.read_text()); s["osDiskGiB"]=40; p.write_text(json.dumps(s,indent=2)+"\n")'
python3 scripts/catalog.py validate
test "$(nix eval --json --no-update-lock-file .#nixosConfigurations.azure.config.virtualisation.diskSize)" = 40960
git restore images/nixos/image.json
```

This evaluates the changed size; CI does not build a second 40-GiB VHD just for this exercise. To keep it, do not restore the spec: commit it, rerun the build command above and build final main in Actions. Bigger images need more builder storage; schema validation cannot promise runner capacity. NixOS currently supports only the listed x86_64/V2/Standard/generalized contract; changing an enum is not qualification of a new security type.

**Next: [Make the image yours](../tutorial/02-customize.md) → [Publish to your gallery](../tutorial/03-publish.md) → [Deploy a VM](../04-consuming.md).**

### How these instructions are checked

The `docs-execution` CI job runs every marked Bash block above, verbatim, on a fresh Linux runner. It also enters the shown Python commands into the interactive driver and runs the customization exercises next. CI uses a process-local URL rewrite so the literal clone command makes a clean clone of the exact PR/main checkout under test, rather than accidentally testing a different upstream main. It does not configure Azure or install anything on your laptop. See [the runner](../../scripts/run-tutorial.py).
