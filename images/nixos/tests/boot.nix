{ pkgs, ... }: {
  name = "factory-identity-and-access";
  globalTimeout = 600;
  nodes.machine = { lib, ... }: {
    imports = [ ../modules ];
    system.stateVersion = "26.05";
    services.waagent.enable = lib.mkForce false; # No Azure endpoint in hosted QEMU.
    services.cloud-init.enable = lib.mkForce false;
    virtualisation.memorySize = 2048;
    virtualisation.emptyDiskImages = [ 256 ];
    virtualisation.fileSystems."/srv/state" = {
      device = "/dev/disk/by-label/factory-state";
      fsType = "ext4";
      neededForBoot = false;
      options = [ "nofail" "x-systemd.device-timeout=5s" ];
    };
    imageFactory.docker.enable = true;
    environment.systemPackages = [ pkgs.openssh ];
  };
  testScript = ''
    machine.start(allow_reboot=True)
    machine.wait_for_unit("multi-user.target")
    machine.wait_for_unit("sshd.service")
    machine.wait_for_unit("docker.service")
    machine.succeed("test $(readlink -f /run/factory-host-identity/ssh) = /var/lib/factory-host-identity/ssh")
    machine.succeed("test $(readlink -f /run/factory-container-storage/data) = /var/lib/factory-docker")
    # OpenSSH's generated keyword table now prints canonical capitalization.
    machine.succeed("sshd -G -T -f /etc/ssh/sshd_config | grep -qix 'passwordauthentication no'")
    machine.succeed("sshd -G -T -f /etc/ssh/sshd_config | grep -qix 'permitrootlogin no'")
    machine.succeed("su -s /bin/sh sysadmin -c 'sudo -n true; docker info >/dev/null'")
    machine.succeed("bash -lc 'printf NONINTERACTIVE' | grep -qx NONINTERACTIVE")
    machine.succeed('ssh-keygen -q -t ed25519 -N "" -f /tmp/client')
    machine.succeed("install -d -m 700 -o sysadmin -g users /home/sysadmin/.ssh; install -m 600 -o sysadmin -g users /tmp/client.pub /home/sysadmin/.ssh/authorized_keys")
    machine.succeed("install -d -m 700 /root/.ssh; install -m 600 /tmp/client.pub /root/.ssh/authorized_keys")
    ssh = "ssh -n -T -i /tmp/client -o BatchMode=yes -o StrictHostKeyChecking=no -o LogLevel=ERROR -o ConnectTimeout=5"
    assert machine.succeed(ssh + " sysadmin@127.0.0.1 'printf SSH_CLEAN'") == "SSH_CLEAN"
    machine.succeed(ssh + " sysadmin@127.0.0.1 sudo -n true")
    machine.fail(ssh + " root@127.0.0.1 true")
    key = machine.succeed("cat /run/factory-host-identity/ssh/ssh_host_ed25519_key.pub")
    machine.reboot()
    machine.wait_for_unit("sshd.service")
    assert machine.succeed("cat /run/factory-host-identity/ssh/ssh_host_ed25519_key.pub") == key
    # Destructive commands apply ONLY to a disposable test fixture.
    machine.succeed("mkfs.ext4 -L factory-state /dev/vdb; udevadm settle; systemctl start srv-state.mount")
    machine.succeed("install -d -m 700 /srv/state/identity; cp -a /var/lib/factory-host-identity/ssh /srv/state/identity/")
    machine.reboot()
    machine.wait_for_unit("sshd.service")
    machine.wait_for_unit("docker.service")
    machine.succeed("test $(readlink -f /run/factory-host-identity/ssh) = /srv/state/identity/ssh")
    machine.succeed("test $(readlink -f /run/factory-container-storage/data) = /srv/state/docker")
    assert machine.succeed("cat /run/factory-host-identity/ssh/ssh_host_ed25519_key.pub") == key
    machine.succeed("iptables -S FACTORY-CONTAINER-GUARD | grep -- '-i tailscale0 -j RETURN'")
    machine.fail("systemctl is-active tailscaled")
  '';
}
