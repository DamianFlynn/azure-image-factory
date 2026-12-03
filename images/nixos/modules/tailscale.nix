{ config, lib, pkgs, ... }: {
  config = lib.mkIf config.imageFactory.tailscale.enable {
    services.tailscale = {
      enable = true;
      openFirewall = false;
      extraDaemonFlags = [ "--no-logs-no-support" ];
    };
    networking.firewall.interfaces.tailscale0.allowedTCPPorts = [ 22 ];
    systemd.services.tailscaled = {
      requires = [ "factory-host-identity.service" ];
      after = [ "factory-host-identity.service" ];
      serviceConfig = {
        BindPaths = [ "/run/factory-host-identity/tailscale:/var/lib/tailscale" ];
        StateDirectoryMode = "0700";
        StandardOutput = lib.mkForce "null";
        StandardError = lib.mkForce "null";
      };
    };
    systemd.services.factory-tailscale-enroll = {
      description = "Optional bounded IMDS and Key Vault enrollment";
      wantedBy = [ "multi-user.target" ];
      wants = [ "network-online.target" "tailscaled.service" ];
      after = [ "network-online.target" "tailscaled.service" "cloud-final.service" ];
      path = [ pkgs.tailscale ];
      serviceConfig = {
        Type = "oneshot";
        StateDirectory = "factory-tailscale";
        StateDirectoryMode = "0700";
        RuntimeDirectory = "factory-tailscale";
        RuntimeDirectoryMode = "0700";
        UMask = "0077";
        LimitCORE = 0;
        MemorySwapMax = 0;
        TimeoutStartSec = "270s";
        StandardOutput = "journal+console";
        StandardError = "null";
        ExecStart = "${pkgs.python3}/bin/python3 ${./tailscale-enroll.py}";
      };
    };
  };
}
