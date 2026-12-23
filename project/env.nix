# Fixed tool versions (nixpkgs of 2026-12-20), so that the video can be rebuilt later with the same programs.
# Used by make.sh. The CerebroNexus app has its own environment: app/CerebroNexus/default.nix
let
  pkgs = import (fetchTarball {
    url = "https://github.com/NixOS/nixpkgs/archive/1fbe61b5b2777efca71359c92e61e1a638760997.tar.gz";
    sha256 = "vJFigjmXHH8iHNqF5rExgZeRZktXNgyxaGLo+jFnY28=";
  }) { config = { }; overlays = [ ]; };
in
pkgs.mkShell {
  packages = [
    (pkgs.python3.withPackages (ps: [ ps.numpy ps.scipy ps.soundfile ps.pillow ps.playwright ps.matplotlib ]))
    pkgs.ffmpeg
    pkgs.bc
  ];
}
