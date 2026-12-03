# Documentation

Each numbered guide has one job. All instructions describe the repository as shipped, not a future platform.

| Guide | Purpose |
| --- | --- |
| [01 Getting started](01-getting-started.md) | Fork → build → configure your subscription → publish |
| [02 Concepts](02-concepts.md) | Image, state, access and source-of-truth model |
| [03 Architecture](03-architecture.md) | arc42-style context, constraints, blocks, runtime and deployment views |
| [04 Consuming](04-consuming.md) | Deploy an exact version and qualify it |
| [05 How-to](05-how-to.md) | Add images, release, roll back, rotate and remove |
| [06 Operations](06-operations.md) | Tests, limitations and symptom/cause/fix troubleshooting |
| [07 Reference](07-reference.md) | Parameters, variables, modules, tags and output contract |
| [08 Contributing](08-contributing.md) | Change workflow, tests and changelog discipline |
| [09 Security](09-security.md) | Trust boundaries and responsible disclosure |
| [ADRs](adrs/00-index.md) | Context, decisions and consequences |

Precision diagrams are Mermaid source embedded in Markdown. The [hero](assets/hero.png) is illustrative only; its [generation record](assets/hero.md) describes the visual direction. [Public sources](sources.md) anchor implementation choices. [Validation](06-operations.md#validation-scope) distinguishes hosted checks from Azure qualification.
