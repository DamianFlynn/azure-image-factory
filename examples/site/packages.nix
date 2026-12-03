{ pkgs, ... }: {
  environment.systemPackages = with pkgs; [ tree btop ];
}
