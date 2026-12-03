# 0003 — OIDC and managed-disk publication

Date: 2026-12-03
Status: Accepted

## Context

Publication needs narrowly scoped authorization without long-lived client secrets. A prior storage-backed import path required account-key authorization despite OAuth blob upload. Temporary write-URI field casing also differed from examples.

## Decision

Protect a manual current-main-only publication with repository opt-in, run/source validation and a dedicated environment. Exchange GitHub OIDC for an adopter UAMI with only definition-version and dedicated-group disk roles. Upload via a temporary managed disk, accept documented/current URI casing, revoke access, import an immutable version, wait for regional replication, then delete only confirmed owned unattached source disks. Omit optional gallery sharing profiles for ordinary private RBAC.

## Consequences

No storage account keys or client secrets are required, but a disk-specific one-hour SAS is still a sensitive bearer credential. Disk rights affect every disk in the group. Failure/cancellation can retain billable sources; cleanup/release recovery requires an operator. Azure import of this public edition remains unqualified until an adopter executes it. Issuer/audience/actual immutable environment subject must be verified, never guessed.
