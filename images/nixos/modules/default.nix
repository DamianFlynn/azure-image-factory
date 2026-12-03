{ config, lib, pkgs, ... }:
let c = config.imageFactory; in {
  imports = [ ./identity.nix ./tailscale.nix ./interactive.nix ];
  options.imageFactory = {
    stateLabel = lib.mkOption {
      type = lib.types.strMatching "[A-Za-z0-9_-]{1,16}";
      default = "factory-state";
      description = "Consumer-provisioned ext4 filesystem label; never formatted by the image.";
    };
    tailscale.enable = lib.mkEnableOption "optional outbound Tailscale enrollment";
    docker.enable = lib.mkEnableOption "Docker with persistent-state selection and overlay-only published ingress";
  };
  config = lib.mkMerge [ {
    networking.hostName = lib.mkForce "";
    networking.firewall.enable = true;
    services.waagent = {
      enable = true;
      settings = {
        ResourceDisk.Format = false;
        ResourceDisk.EnableSwap = false;
        AutoUpdate.UpdateToLatestVersion = false;
      };
    };
    services.cloud-init = {
      enable = true;
      settings = {
        datasource_list = [ "Azure" ];
        users = [ "default" ];
        system_info = {
          distro = "nixos";
          network.renderers = [ "networkd" ];
          default_user = {
            name = "sysadmin";
            groups = [ "wheel" ];
            shell = "/run/current-system/sw/bin/bash";
            lock_passwd = true;
            sudo = [ "ALL=(ALL) NOPASSWD:ALL" ];
          };
        };
        preserve_hostname = false;
        disable_root = true;
        ssh_pwauth = false;
        ssh_deletekeys = false;
        ssh_genkeytypes = [];
        disk_setup = {};
        fs_setup = [];
        mounts = [];
      };
    };
    users.users.sysadmin = { isNormalUser = true; extraGroups = [ "wheel" ]; };
    security.sudo.wheelNeedsPassword = false;
    services.openssh = {
      enable = true;
      openFirewall = !c.tailscale.enable;
      settings = {
        PermitRootLogin = lib.mkForce "no";
        PasswordAuthentication = false;
        KbdInteractiveAuthentication = false;
      };
    };
    fileSystems."/srv/state" = {
      device = "/dev/disk/by-label/${c.stateLabel}";
      fsType = "ext4";
      neededForBoot = false;
      options = [ "nofail" "nodev" "nosuid" "x-systemd.device-timeout=5s" ];
    };
    nix.settings.experimental-features = [ "nix-command" "flakes" ];
    programs.git = { enable = true; config.init.defaultBranch = "main"; };
    programs.direnv = { enable = true; nix-direnv.enable = true; };
    environment.systemPackages = with pkgs; [ curl jq vim tmux htop ripgrep rsync dnsutils ];
  } (lib.mkIf c.docker.enable (import ./containers.nix { inherit config lib pkgs; })) ];
}
