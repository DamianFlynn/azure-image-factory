# 0007 — Architecture documentation alongside code

Date: 2026-12-03
Status: Accepted

## Context

Adopters need to understand build/publish/consume trust boundaries, operating failures and proof limits without reading every implementation file. Exact diagrams become misleading if maintained separately from code.

## Decision

Use a short front-door README and numbered single-purpose documentation pages, an arc42-style architecture view, embedded Mermaid for precision, and contextual ADRs with an index/template. Record changes in a changelog and distinguish illustrative artwork from technical diagrams.

## Consequences

Documentation review accompanies behavioral changes. Mermaid source is auditable on GitHub without a separate publishing service. No diagram or prose may claim live Azure results that the actual binary has not passed. The lightweight system avoids introducing a site generator as a prerequisite.
