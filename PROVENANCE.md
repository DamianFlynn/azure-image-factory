# Provenance and licence boundary

This project was written for publication and incorporates no third-party private code. The image/build foundation is newly authored against public NixOS and Azure interfaces. Independently authored project helpers for host identity, optional enrollment, interactive login and container state/firewall selection were reviewed for ownership and generalized before inclusion.

The project's own source and documentation are MIT licensed. Public dependencies are referenced, not vendored: nixpkgs is pinned in `flake.lock`, Azure infrastructure composes versioned public AVM registry modules, and GitHub actions are pinned by commit. Dependency code, built software and generated image closures retain their respective licences and notices; this project's MIT licence does not relicense them. No vendor binaries are stored in Git. Consult [public sources](docs/sources.md) and review package licences before redistribution for a particular use.

The conceptual README hero was generated for this project. It contains no vendor branding and implies no endorsement. The code and image need independent security and Azure qualification by each adopter; a related earlier deployment is not proof of this public binary.
