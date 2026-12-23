# Tools for the voice-over (open model Kokoro, runs locally). Same fixed nixpkgs version as ../env.nix
let
  pkgs = import (fetchTarball {
    url = "https://github.com/NixOS/nixpkgs/archive/1fbe61b5b2777efca71359c92e61e1a638760997.tar.gz";
    sha256 = "vJFigjmXHH8iHNqF5rExgZeRZktXNgyxaGLo+jFnY28=";
  }) { config = { }; overlays = [ ]; };
in
pkgs.mkShell {
  packages = [ (pkgs.python3.withPackages (ps: [ ps.kokoro ps.misaki ps.soundfile ps.numpy ps.spacy-models.en_core_web_sm ])) pkgs.espeak-ng ];
}
