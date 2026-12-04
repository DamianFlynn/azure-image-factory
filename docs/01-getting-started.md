# Choose and build an image

The factory has a catalogue, not one global disk specification. Each implemented image lives under `images/<image>/`, with an editable `image.json` and that builder's inputs. Start at the tutorial for the image you want:

| Image | Spec and build route | What works now |
| --- | --- | --- |
| NixOS | [Spec](../images/nixos/image.json), [complete build and source-tour tutorial](images/nixos.md), [customization](tutorial/02-customize.md) | Local/Actions VHD, hosted fixture tests, historical Azure import/first boot/agent Ready |
| Ubuntu 24.04 LTS | [Spec](../images/ubuntu/image.json), [offline/build/adopter tutorial](images/ubuntu.md) | Pinned offline checks and gated Packer cloud adapter; real Azure qualification pending |
| Windows | Packer route selected; edition and licensing require their own specification | Not implemented or qualified yet; no AVD claim |

## First build without Azure

1. Fork the source and enable Actions in your fork.
2. Open **Actions → CI → Run workflow** on `main`.
3. Set **image** to `nixos` and **version** to `0.1.0`.
4. Wait for all five jobs to pass. Download **image-nixos** within three days.
5. Inspect `manifest.json`: schema 2, `image: nixos`, your source/run, the selected spec hash, builder metadata and disk digest. Nothing has been created in Azure.

The full [NixOS walkthrough](images/nixos.md) has every Linux command, expected result, VHD inspection and real interactive test-console exercise. The existing `nix build --no-update-lock-file .#default -L` remains the NixOS convenience entry point; it is not the common builder for Windows.

## Inspect the catalogue

From the repository root with Python 3 installed:

```bash
python3 scripts/catalog.py list
python3 scripts/catalog.py show --image nixos
python3 scripts/catalog.py validate
python3 scripts/catalog.py tag --image nixos --version 0.1.0
```

Expect `["nixos", "ubuntu"]`, its complete spec, `nixos: valid (nix, 32 GiB)`, and `nixos/0.1.0`. Unknown IDs, unsafe paths, unpinned bases and unsupported adapter contracts fail rather than selecting another image silently. These catalogue commands are exercised by the NixOS tutorial and offline tests.

## Publish and consume

After your final main commit builds successfully, follow the [gallery bootstrap/publication tutorial](tutorial/03-publish.md). It generates all gallery definitions from your reviewed specs. The source/run/spec and artifact are checked before Azure login, and the same two-opt-in/main-only gate applies to the selected image. Releases are named `<image>/<version>`.

An existing installation needs the [migration notes](adding-images.md#migrate-an-existing-adopter) before applying the changed bootstrap interface. No Azure resource or existing stack is migrated automatically by updating the source.

Then [deploy a VM by exact gallery version](04-consuming.md), and complete that image's acceptance tests. See [adding an image](adding-images.md) and [choosing a builder](builders.md) before inventing a new build path.
