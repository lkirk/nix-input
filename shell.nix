{
  pkgs ? import <nixpkgs> { },
}:

let
  pyproject = pkgs.lib.importTOML ./pyproject.toml;
  mkEditable =
    ps:
    let
      ni = ps.callPackage ./. { };
    in
    ps.mkPythonEditablePackage {
      root = "$REPO_ROOT/src";
      inherit (pyproject.project) scripts;
      inherit (ni.drvAttrs) pname version;
      inherit (ni.passthru) dependencies build-system;
    };
in
pkgs.mkShell {
  shellHook = ''
    export REPO_ROOT="$(${pkgs.git}/bin/git rev-parse --show-toplevel)"
  '';
  buildInputs = with pkgs; [
    basedpyright
    ruff
    (python313.withPackages (
      ps: with ps; [
        ipdb
        ipython
        isort
        pytest
        (mkEditable ps)
      ]
    ))
  ];
}
