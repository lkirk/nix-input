# TODO: also requires less, git?
{
  lib,
  buildPythonApplication,
  hatchling,

  pydantic,
  requests,
  tomlkit,
}:
let
  fs = lib.fileset;
  pyproject = lib.importTOML ./pyproject.toml;
in
buildPythonApplication {
  pname = pyproject.project.name;
  inherit (pyproject.project) version;
  pyproject = true;
  build-system = [ hatchling ];
  src = fs.toSource {
    root = ./.;
    fileset = fs.gitTracked ./.;
  };
  dependencies = [
    pydantic
    requests
    tomlkit
  ];
}
