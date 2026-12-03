{ config, pkgs, ... }:
let
  classic = pkgs.runCommand "factory-classic-fastfetch.jsonc" {} ''
    ${pkgs.python3}/bin/python3 ${./classic-fastfetch.py} \
      ${pkgs.fastfetch}/share/fastfetch/presets/neofetch.jsonc ${pkgs.bash.version} > "$out"
  '';
  nerd = config.programs.starship.settings // {
    git_branch = config.programs.starship.settings.git_branch // { symbol = " "; };
    nix_shell = config.programs.starship.settings.nix_shell // { symbol = " "; };
  };
in {
  # Use the maintained preset supplied by the pinned fastfetch package.
  environment.systemPackages = [ pkgs.fastfetch ];
  environment.etc."xdg/fastfetch/config.jsonc".source = classic;
  environment.etc."starship-nerd.toml".source = (pkgs.formats.toml {}).generate "starship-nerd.toml" nerd;
  programs.bash.loginShellInit = ''
    case $- in
      *i*)
        if shopt -q login_shell && [ -t 1 ] && [ -n "''${SSH_CONNECTION:-}" ]; then
          ${pkgs.coreutils}/bin/timeout 2s ${pkgs.fastfetch}/bin/fastfetch \
            --config /etc/xdg/fastfetch/config.jsonc || true
        fi
        ;;
    esac
  '';
  programs.starship = {
    enable = true;
    interactiveOnly = true;
    settings = {
      add_newline = false;
      scan_timeout = 20;
      command_timeout = 200;
      format = "$username$hostname$directory$git_branch$git_status$nix_shell$cmd_duration$status$time$line_break$character";
      username = { show_always = true; format = "[$user]($style)"; };
      hostname = { ssh_only = false; format = "@[$hostname]($style) "; };
      directory = { truncation_length = 3; truncate_to_repo = true; truncation_symbol = ".../"; };
      git_branch = { symbol = "git:"; format = "[$symbol$branch]($style) "; };
      git_status = {
        format = "([\\[$all_status$ahead_behind\\]]($style) )";
        ignore_submodules = true;
        use_git_executable = false;
        conflicted = "="; deleted = "x"; renamed = "r";
        modified = "!"; staged = "+"; untracked = "?"; stashed = "\\$";
        ahead = "^$count"; behind = "v$count"; diverged = "^$ahead_count/v$behind_count";
      };
      cmd_duration = { min_time = 2000; format = "[took $duration]($style) "; };
      status = { disabled = false; symbol = "exit:"; map_symbol = false; recognize_signal_code = false; };
      nix_shell = { symbol = "nix:"; heuristic = false; format = "[$symbol$state]($style) "; };
      time = { disabled = true; time_format = "%H:%M"; format = "[$time]($style) "; };
      character = { success_symbol = "[>](bold green)"; error_symbol = "[>](bold red)"; vimcmd_symbol = "[<](bold green)"; };
    };
  };
}
