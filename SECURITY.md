# Security policy

## Supported versions

This is experimental software with no SLA or guaranteed backport policy. Report issues against current main and include the exact public commit, dependency pin and sanitized reproduction. NixOS is not a Microsoft-supported distribution on Azure; extra agents are not included or endorsed by this project.

## Report privately

Use this repository's **Security → Report a vulnerability** interface (GitHub private vulnerability reporting). If it is unavailable, open a minimal issue asking a maintainer for a private channel; do not post exploit details, logs, credentials, subscription/tenant identifiers, private addresses or customer information. There is no promised response deadline or bounty.

Do not submit a PR containing a real secret as a reproduction. Rotate exposed credentials immediately through your own incident process. The factory's trust and storage boundaries are explained in [docs/09-security.md](docs/09-security.md).
