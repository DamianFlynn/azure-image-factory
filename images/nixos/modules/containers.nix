{ config, lib, pkgs, ... }: {
  assertions = [{
    assertion = config.networking.firewall.enable && !config.networking.nftables.enable;
    message = "This Docker ingress guard requires the enabled NixOS iptables firewall backend.";
  }];
  virtualisation.docker = {
    enable = true;
    enableOnBoot = true;
    storageDriver = "overlay2";
    daemon.settings = {
      data-root = "/run/factory-container-storage/data";
      iptables = true;
      ip6tables = true;
      userland-proxy = false;
      features.containerd-snapshotter = false;
      log-driver = "json-file";
      log-opts = { max-size = "10m"; max-file = "3"; };
    };
  };
  # Root equivalent, deliberately matching the existing NOPASSWD admin policy.
  users.users.sysadmin.extraGroups = [ "docker" ];
  systemd.services.factory-container-storage = {
    description = "Select Docker storage using the completed host-identity decision";
    wantedBy = [ "multi-user.target" ];
    requires = [ "factory-host-identity.service" ];
    after = [ "factory-host-identity.service" ];
    before = [ "docker.service" ];
    serviceConfig = {
      Type = "oneshot";
      RemainAfterExit = true;
      RuntimeDirectory = "factory-container-storage";
      RuntimeDirectoryMode = "0700";
      UMask = "0077";
      ExecStart = "${pkgs.python3}/bin/python3 ${./container-storage.py}";
      StandardOutput = "journal+console";
      StandardError = "null";
    };
  };
  systemd.services.docker = {
    requires = [ "factory-container-storage.service" "firewall.service" ];
    after = [ "factory-container-storage.service" "firewall.service" ];
  };
  # Docker DNAT bypasses host INPUT rules; guard forwarded published ports too.
  # Keep guard chains across firewall stop/restart; updates commit atomically.
  networking.firewall.extraCommands = lib.mkAfter ''
    PATH=${lib.makeBinPath [ pkgs.iptables ]} ${pkgs.python3}/bin/python3 ${./container-firewall.py}
  '';
}
