{
  description = "Multi-image Azure factory: NixOS builder adapter";
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/02c2b5b48355961ddce5bb2b7d5dd1a56449ed65";
  outputs = { self, nixpkgs }: let
    system = "x86_64-linux";
    pkgs = nixpkgs.legacyPackages.${system};
    spec = builtins.fromJSON (builtins.readFile ./images/nixos/image.json);
    modules = [
      "${nixpkgs}/nixos/modules/virtualisation/azure-image.nix"
      self.nixosModules.default
      ./images/nixos/site.nix
      {
        system.stateVersion = "26.05";
        virtualisation.azureImage.vmGeneration = "v2";
        virtualisation.diskSize = spec.osDiskGiB * 1024;
      }
    ];
    image = nixpkgs.lib.nixosSystem { inherit system modules; };
    optional = image.extendModules {
      modules = [{ imageFactory.tailscale.enable = true; imageFactory.docker.enable = true; }];
    };
  in {
    nixosModules.default = import ./images/nixos/modules;
    nixosModules.azure = { ... }: { imports = modules; };
    nixosConfigurations.azure = image;
    packages.${system}.default = image.config.system.build.azureImage;
    checks.${system} = {
      configuration = assert spec.id == "nixos" && spec.builder == "nix";
        assert spec.baseImage.version == nixpkgs.rev;
        assert spec.operatingSystem.distribution == "nixos";
        assert spec.operatingSystem.version == image.config.system.nixos.release;
        assert image.config.virtualisation.diskSize == spec.osDiskGiB * 1024;
        assert image.config.services.waagent.enable;
        assert image.config.services.cloud-init.enable;
        assert !image.config.services.openssh.generateHostKeys;
        assert image.config.systemd.services.factory-host-identity.serviceConfig.StandardOutput == "journal+console";
        assert !image.config.services.openssh.settings.PasswordAuthentication;
        assert !image.config.services.openssh.settings.KbdInteractiveAuthentication;
        assert image.config.services.openssh.settings.PermitRootLogin == "no";
        assert image.config.services.cloud-init.settings.system_info.distro == "nixos";
        assert image.config.services.cloud-init.settings.users == [ "default" ];
        assert image.config.services.cloud-init.settings.ssh_genkeytypes == [];
        assert !image.config.services.cloud-init.settings.ssh_deletekeys;
        assert !image.config.services.tailscale.enable;
        assert image.config.virtualisation.azureImage.vmGeneration == "v2";
        assert optional.config.services.tailscale.enable;
        assert optional.config.virtualisation.docker.enable;
        assert !optional.config.services.openssh.openFirewall;
        assert optional.config.services.waagent.settings.OS.SshDir == "/run/factory-host-identity/ssh";
        pkgs.runCommand "configuration-contract" {} "touch $out";
      boot = pkgs.testers.runNixOSTest (import ./images/nixos/tests/boot.nix);
    };
  };
}
