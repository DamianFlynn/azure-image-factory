# Add an image to the factory

An image is a **spec plus a working builder adapter, tests and acceptance evidence**, not a second gallery-name variable. The implemented adapters are NixOS and Ubuntu/Windows Server Packer. [Windows](images/windows.md) has its own update/restart/Sysprep and HTTPS bootstrap; consult its current acceptance boundary before claiming it built. [AVD](avd-next-spec.md) remains a separate unimplemented next spec. Do not copy a spec and report an unimplemented image as built.

## 1. Understand the layout

```text
images/<id>/image.json   small reviewed specification
images/<id>/...          that image's scripts/modules/templates
schemas/                 shared spec and typed manifest contracts
scripts/factory.py       catalogue, schema, version and provenance policy
scripts/build.py         adapter dispatch; fails closed for unimplemented builders
scripts/artifact.py      fixed-VHD adapter verification
scripts/release.py       common <image>/<version> provenance release
infra/gallery.bicep      one gallery, many heterogeneous definitions
```

[The NixOS spec](../images/nixos/image.json) is a complete example. Its `osDiskGiB` feeds the Nix flake and the verifier; the [NixOS walkthrough](images/nixos.md#change-the-disk-specification) actually evaluates a 40-GiB change in CI. Packages/users remain in the image's `site.nix` rather than becoming factory-wide settings.

## 2. Define a contract deliberately

Create a directory with a safe lower-case ID, then an `image.json` matching [image.schema.json](../schemas/image.schema.json):

| Field | Decision |
| --- | --- |
| `id`, `name` | Stable directory/dispatch/release ID; human-readable name |
| `operatingSystem` | Azure type `Linux` or `Windows`, distribution/edition and version |
| `builder` | Implemented adapter; choosing `packer` does not install or implement it |
| `architecture`, `hyperVGeneration` | Actual base/guest capability, not a marketing label |
| `securityType`, `osState` | Separate Standard/TL/TL-supported/CVM contracts; generalized versus specialized |
| `osDiskGiB` | Desired OS virtual size, 1–4095 GiB schema bound; respect base minimum and builder limits |
| `baseImage` | Kind, full reference and exact version; `latest` is rejected |
| `gallery` | Definition `name`, `publisher`, `offer`, `sku`; preserve immutable identifiers when migrating |
| `buildInputs` | Repository-contained files/directories needed by that builder |

A schema enum is not a claim that every adapter supports every combination. The Nix adapter intentionally rejects contracts other than its tested Linux x86_64 V2 Standard generalized OS-only shape. Its disk size is editable, but larger disks still need builder capacity and new acceptance. Adding another Nix profile needs its own flake output/adapter mapping; the existing default output is explicitly NixOS, not automatic directory discovery of Nix builds.

Use a new gallery definition if OS, generation, architecture, state, security type or identifier requires it. Do not mutate a NixOS Linux definition into Windows. Windows base disk requirements, Sysprep, update/restart behavior, licence and AVD multi-session acceptance are separate work.

## 3. Implement and register the adapter

The adapter must build the selected spec rather than silently build the default. Keep tool/base/plugin pins and checksum verification in reviewed inputs. Add explicit dispatch in `build.py` and the protected workflow path only when implementation and offline checks exist. Unknown/unimplemented builders fail before requesting cloud access.

Produce manifest schema 2 with common source/run/spec fields and `builderDetails` for tool-specific provenance. A local fixed VHD has one disk with full SHA-256, virtual size, footer length and `lun: null`. A direct Azure capture has `artifactType: azure-gallery-version` and no invented local disk hash. Ubuntu's Packer adapter implements that type, with exact base/tool/script provenance; its no-auth CI artifact is instead a strict `packer-inputs-v1` request and cannot masquerade as an image. Validate the output against the selected image, then record replication and acceptance separately.

The GitHub release is `<id>/<three-component-version>`. Canonical numeric components are bounded by Azure's version limits; no leading-zero aliases, force overwrite or lexical max-version selection. Allocate versions deliberately and serialize publication per image. Do not treat a failed client request as proof that no Azure version exists.

## 4. Generate the many-definition bootstrap input

Run from the root of your reviewed checkout:

```bash
python3 scripts/catalog.py validate
python3 scripts/catalog.py definitions
DEFINITIONS=$(mktemp)
python3 scripts/catalog.py parameters > "$DEFINITIONS"
```

Expect every registered spec to appear, with its own OS/architecture/generation/security/identity. `parameters` wraps the array in a standard ARM deployment-parameters file. Supply it with `--parameters @"$DEFINITIONS"` to the [preview and bootstrap commands](tutorial/03-publish.md#6-preview-the-gallery-and-identity); do not hand-edit a generated array into disagreement with source specs.

Each definition gets a stable version-writer role definition. Only `diskUploader: true` definitions receive the managed-disk publisher assignment; a future direct builder gets its **own** identity/permissions rather than widening this uploader. The uploader retains its five disk operations at the dedicated group scope, so never put unrelated disks there. Source compilation of a mixed Linux/Windows fixture is not live deployment or Windows-build acceptance.

## 5. Add proof, not just files

Require spec/schema validation, adapter-specific offline checks, fixture manifests, source/run/image/spec mismatch rejection, path/digest/size tamper checks, and publish/fork privilege isolation. Preserve all existing NixOS checks. Document exact local commands and execute them where possible in no-auth hosted CI. For cloud-native builders, compile/validate offline without pretending that creates or boots an image.

Runtime acceptance needs an approved adopter identity, isolated spend/time bounds, previews, logs, capture/replication checks, a disposable consumer and cleanup evidence. A failed build that leaves compute running is not acceptable. Update the per-image status table with actual source/run/evidence, never a planned capability.

## Migrate an existing adopter

This change is source-only; it applies nothing to Azure. Before the first new bootstrap:

1. Record your existing stack inventory, definition identifiers/security/type, identity and FIC. Keep a backup of private parameters.
2. Edit the fork's spec `gallery` fields to match the **existing** definition exactly, including publisher/offer/SKU, then merge and rebuild. The public defaults are examples, not your prior estate's identity.
3. Generate the new `imageDefinitions` parameter file. It replaces `imageDefinitionName`, `imagePublisher`, `imageOffer` and `imageSku`. Keep **all** desired definitions in this one stack; do not repeatedly apply a single-definition view that detaches other inventory.
4. Keep gallery/identity names and subject unchanged unless you deliberately intend migration. Definition role GUIDs and assignment GUIDs still derive from the same stable resource IDs; the first definition retains the old nested-deployment name. Review the actual what-if: source compatibility is not proof of no Azure changes.
5. Use `detachAll`/deny none only after reviewing the preview. Stop for unexpected modification/deletion, identifier mismatch, scope or permission changes; no auto-migration or teardown is supplied.
6. Stop setting the repository-wide `IMAGE_DEFINITION_NAME`: publication now derives it from the selected spec. CI artifacts become `image-<id>` (formerly `nixos-image`), manifests become schema 2, and both workflows accept `image` (default `nixos`). The other seven variables and `image-publish` gate remain.
7. Old schema-1 build artifacts are historical evidence, not inputs to the new verifier. Rebuild current main; old releases remain at their existing tags. The legacy `imageDefinitionId` output is the first definition only; new clients use `imageDefinitionIds` and `versionRoleIds`.

No change in these files constitutes new Azure qualification of the bootstrap or publisher. Preserve old versions and evidence until an independently reviewed migration and new acceptance have completed.
