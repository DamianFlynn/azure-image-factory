# 0008 — Previewable bootstrap and explicit stack inventory

Date: 2026-12-03
Status: Accepted

## Context

An adopter must be able to review new identity permissions before deployment. An assignment name derived from a newly created principal ID makes ARM what-if unable to identify the resource, even when the intended scope is narrow. Ordinary incremental deployments also do not express ownership or remove omitted resources.

## Decision

Derive assignment names from known target resource IDs, role IDs and stable identity resource IDs/names, not runtime principal IDs. Supply explicit names to AVM assignment inputs. Preview the group itself and every bootstrap resource before applying. Document a group-scoped deployment stack with deny settings disabled and `detachAll`, making its inventory explicit without implying deletion approval. Keep the ordinary incremental deployment as a documented alternative.

## Consequences

The bootstrap can produce a fully Create-only preview before the identity exists. Principal properties may still be unresolved in some ARM previews; adopters must review identity, role and scope under their own approval policy, not treat Unsupported as Create. Identity replacement should use a new resource name: recreating a principal at the same identity resource ID does not make an existing role assignment mutable. Stack removal detaches rather than tears down resources, so cleanup remains an explicit operator action. No subscription-wide role assignment or automatic deletion is introduced.
