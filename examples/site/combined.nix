{ pkgs, ... }: {
  imports = [ ./extra-tools.nix ];
  environment.systemPackages = with pkgs; [ tree btop ];
  users.users.operator = {
    isNormalUser = true;
    extraGroups = [ "wheel" ];
    openssh.authorizedKeys.keyFiles = [ ./admin.pub ];
  };
  time.timeZone = "Etc/UTC";
  i18n.defaultLocale = "en_GB.UTF-8";
  imageFactory.tailscale.enable = false;
  imageFactory.docker.enable = true;
  imageFactory.stateLabel = "work-state";
}
