# Your image settings go here. Tutorial: docs/tutorial/02-customize.md
# This module merges with the factory defaults. Keep secret values OUT:
# Nix store files and image artifacts are readable, not a secret store.
{ pkgs, ... }: {
  # Add packages (uncomment to try):
  # environment.systemPackages = with pkgs; [ tree btop ];
  # time.timeZone = "Etc/UTC";
  # i18n.defaultLocale = "en_GB.UTF-8";

  # Optional features stay off unless you enable them explicitly:
  # imageFactory.tailscale.enable = true; # Configure guest identity/vault first.
  # imageFactory.docker.enable = true;   # Published ingress is overlay-only.
  # imageFactory.stateLabel = "work-state"; # Does NOT format or create a disk.

  # For users/SSH public keys and importing a module, copy the complete tested
  # examples from examples/site/ using the tutorial. New files need git add.
}
