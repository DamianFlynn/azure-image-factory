# Contributing and validation

Discuss contract changes in an issue before implementation. Use a focused branch and PR; never put environment parameters, raw Azure evidence, credentials, local caches or generated VHDs into commits. Maintainers review provenance as well as behavior. Contributions must be yours to license under MIT or have an explicit compatible public licence; do not copy private third-party code.

```mermaid
flowchart LR
  Issue[Problem + acceptance criteria] --> Branch[Focused branch]
  Branch --> Change[Code, tests, docs + changelog]
  Change --> Offline[Offline contracts + safety]
  Offline --> Hosted[Hosted evaluation, QEMU + VHD]
  Hosted --> Review[Review source, trust boundary + diagrams]
  Review --> Squash[Squash merge descriptive commit]
  Squash --> Main[Main CI, no Azure]
  Main --> Gate[Separate reviewed publication]
```

## Tooling and commands

Python 3 standard library and Bash are sufficient for offline tests; no Azure credentials:

```sh
python3 -B -m unittest discover -s tests -v
python3 -B scripts/public-safety.py
bash -n images/nixos/build.sh
git diff --check
```

With Nix on a suitable Linux/KVM development machine or the hosted workflow:

```sh
nix build --no-update-lock-file .#checks.x86_64-linux.configuration -L
nix build --no-update-lock-file .#checks.x86_64-linux.boot -L
nix build --no-update-lock-file .#default -L
```

Bicep compilation requires access only to the public registry, not Azure login. CI compiles `infra/gallery.bicep` and the consumer example. Do not equate compilation with a successful Azure deployment. Tests must cover hostile inputs and failure recovery, not only the happy path. Never make a test implicitly deploy Azure resources or call a live vault/tailnet.

## Documentation execution

`docs-execution` follows the Linux build and customization tutorial from a fresh clone on Ubuntu 24.04 with KVM. Keep Bash blocks in those two chapters marked `<!-- tutorial: shell -->`; mark the interactive invocation `<!-- tutorial: interactive -->` and its Python input `<!-- tutorial: console -->`. The offline test rejects unmarked executable blocks. The runner executes their literal text, including Nix installation, and supplies the shown Python input to the interactive VM driver. It does not need Azure credentials or OIDC.

When changing the tutorial, read the job log as a newcomer would: did the commands actually produce the promised output? Keep expected output next to each action. Never call Azure from the executable tutorial; publishing/deployment instructions retain their explicitly separate qualification scope.

## Documentation and review discipline

Update the numbered page that owns the changed concept; keep README short. Exact flow, sequence and identity diagrams are Mermaid text and must be checked against code after any workflow/service-order change. Generated artwork is conceptual, not security evidence. New hard-to-reverse decisions get a numbered ADR from the template and an index entry. Do not silently rewrite accepted decisions; supersede them.

Every behavior change updates `CHANGELOG.md` under Unreleased with user-visible effects, breaking changes and test boundaries. At an actual image release, record the version/date and provenance link without inventing releases in advance. Documentation-only fixes need no new image version. Squash messages should describe the change without relying on private issue/PR context. Review every commit reachable from the publication branch, including authors/messages and binary metadata, before release.

## PR checklist

- Code and dependency provenance are clear; licences are appropriate.
- Offline, hosted and artifact jobs pass; no Azure access exists on a PR path.
- Optional profile behavior and unsupported configurations are explicit.
- No generated files, secrets, identifiers, private links or estate-specific values are tracked.
- Contracts/reference, troubleshooting, diagrams and changelog match actual behavior.
- A reported Azure result is tied to the exact source/binary, not borrowed from design lineage.
