{ config, lib, pkgs, ... }:
let unit = "factory-host-identity.service";
    directory = "/run/factory-host-identity/ssh";
in {
  services.openssh = {
    generateHostKeys = false;
    hostKeys = [
      { type = "ed25519"; path = "${directory}/ssh_host_ed25519_key"; }
      { type = "rsa"; bits = 4096; path = "${directory}/ssh_host_rsa_key"; }
    ];
  };
  systemd.services.factory-host-identity = {
    description = "Choose this boot's identity backend and validate host keys";
    wantedBy = [ "multi-user.target" ];
    wants = [ "srv-state.mount" ];
    after = [ "srv-state.mount" ];
    before = [ "sshd.service" "waagent.service" "tailscaled.service" ];
    path = [ pkgs.openssh ];
    serviceConfig = {
      Type = "oneshot";
      RemainAfterExit = true;
      RuntimeDirectory = "factory-host-identity";
      RuntimeDirectoryMode = "0700";
      UMask = "0077";
      # Only static status events, never keys; available in Azure serial diagnostics.
      StandardOutput = "journal+console";
      StandardError = "journal+console";
      LimitCORE = 0;
      MemorySwapMax = 0;
      TimeoutStartSec = "90s";
      ExecStart = "${pkgs.python3}/bin/python3 ${./host-identity.py}";
    };
  };
  systemd.services.sshd = { requires = [ unit ]; after = [ unit ]; };
  services.waagent.settings = lib.mkIf config.services.waagent.enable {
    OS.SshDir = directory;
    Provisioning.SshHostKeyPairType = "rsa";
    Provisioning.RegenerateSshHostKeyPair = false;
  };
  systemd.services.waagent = lib.mkIf config.services.waagent.enable {
    requires = [ unit ];
    after = [ unit ];
    wants = lib.mkForce [ "network-online.target" "sshd.service" ];
  };
  systemd.services.cloud-init = lib.mkIf config.services.cloud-init.enable {
    wants = lib.mkForce [ "network-online.target" "cloud-init-local.service" "sshd.service" ];
    before = lib.mkForce [ "sshd.service" ];
  };
}
