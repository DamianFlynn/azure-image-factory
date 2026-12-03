# 0004 — Consumer-owned state and one host identity

Date: 2026-12-03
Status: Accepted

## Context

A factory-supplied data disk entangles OS replacement with mutable data. Azure device letters can change. Independent SSH and cloud-init key generators cause a served host identity to change, and the Azure agent must read the same RSA public key.

## Decision

Ship OS only. Mount optional ext4 state by a configurable filesystem label without formatting. Select a state-backed identity or OS fallback once per boot before SSH/agent/optional overlay start. One helper validates/generates keys; disable other host-key generators and configure agent OS.SshDir to the selected runtime key directory. Docker, when enabled, follows this selection.

## Consequences

Absent/blank state does not prevent boot; fallback survives reboot but not OS replacement. Persistent private keys/overlay state require protected storage and stopped-service migration. Late mount never silently changes identity mid-boot. Cloning the state clones identity. Hosted tests cover fallback and seeded reboot; public-binary Azure acceptance remains separate.
