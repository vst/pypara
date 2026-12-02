{
  description = "pypara: Currencies, Monetary Value Arithmetic/Conversion and Some Type Convenience";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-26.05";
    flake-parts.url = "github:hercules-ci/flake-parts";
  };

  outputs =
    inputs@{ nixpkgs, flake-parts, ... }:
    flake-parts.lib.mkFlake { inherit inputs; } {
      systems = nixpkgs.lib.systems.flakeExposed;

      perSystem =
        { pkgs, ... }:
        let
          ## Read the project configuration:
          spec = builtins.fromTOML (builtins.readFile ./pyproject.toml);

          ## Function that consumes a Python package set and returns a list of
          ## Python packages as per required production dependencies.
          getDepsPrd = ps: [
            ps.python-dateutil
          ];

          ## Function that consumes a Python package set and returns a list of
          ## Python packages as per required production and testing dependencies.
          getDepsTst =
            ps:
            getDepsPrd ps
            ++ [
              ## Various testing packages:
              ps.mypy
              ps.pytest
              ps.pytest-cov

              ## Various typing packages:
              ps.types-python-dateutil
            ];

          ## Function that consumes a Python package set and returns a list of
          ## Python packages as per required production, testing and development
          ## dependencies.
          getDepsDev =
            ps:
            getDepsTst ps
            ++ [
              ## Build tools:
              ps.build
              ps.pip
              ps.setuptools
              ps.twine
              ps.wheel

              ## Various tools:
              ps.ipython
            ];

          ## Function that consumes a Python interpreter and returns our package
          ## built for it.
          mkPackage =
            python:
            python.pkgs.buildPythonPackage {
              ## Set the package name:
              pname = spec.project.name;

              ## Inherit the package version:
              inherit (spec.project) version;

              ## Set the package format:
              pyproject = true;

              ## Set the package source:
              src = ./.;

              ## Set the build system:
              build-system = [ python.pkgs.setuptools ];

              ## Set the production dependencies:
              dependencies = getDepsPrd python.pkgs;

              ## Run the test suite (unit tests and doctests) during the build:
              nativeCheckInputs = [ python.pkgs.pytestCheckHook ];

              ## Make sure that the package is importable:
              pythonImportsCheck = [ spec.project.name ];
            };

          ## Function that consumes a Python interpreter and returns our
          ## development shell for it.
          mkShell =
            python:
            let
              ## Get development Python:
              pythonDev = python.withPackages getDepsDev;
            in
            pkgs.mkShell {
              ## Set the shell name:
              name = "${spec.project.name}-devshell-${python.pythonAttr}";

              ## Set the shell build inputs:
              buildInputs = [
                ## Our Python with related production, testing and development dependencies:
                pythonDev

                ## Extra Python testing and development tools:
                pkgs.ruff

                ## Extra Non-Python testing and development tools:
                pkgs.actionlint
                pkgs.nixfmt
                pkgs.prettier
                pkgs.taplo
                pkgs.yamllint

                ## Development shell essentials:
                pkgs.just

                ## Essentials for pure Nix shell:
                pkgs.cacert
                pkgs.coreutils
                pkgs.git
              ];

              ## Set the environment variables:
              shellHook = ''
                ## Define the path to the root directory of the codebase:
                export PYPARA_DEVSHELL="$PWD"

                ## Define the path to the directory of ephemeral dev/test/build artifacts:
                export PYPARA_DEVSHELL_TMP="$PYPARA_DEVSHELL/tmp"

                ## Tell "pip" to put packages into $PIP_PREFIX:
                export PIP_PREFIX="$PYPARA_DEVSHELL_TMP/pip"

                ## Update $PYTHONPATH with $PIP_PREFIX:
                export PYTHONPATH="$PIP_PREFIX/${pythonDev.sitePackages}:$PYTHONPATH"

                ## Update $PATH with $PIP_PREFIX:
                export PATH="$PIP_PREFIX/bin:$PATH"

                ## Tell Python not to write bytecode:
                export PYTHONDONTWRITEBYTECODE="1"

                ## Opt-out from SOURCE_DATE_EPOCH:
                unset SOURCE_DATE_EPOCH

                ## Install pypara in editable mode into $PIP_PREFIX if not already
                ## installed. The package reads its version from the installed
                ## distribution metadata, therefore it needs to be installed.
                ( pip list --editable 2>/dev/null | grep "^${spec.project.name} " >/dev/null ) \
                  || pip install --quiet --no-cache-dir --no-build-isolation --no-dependencies --editable .
              '';
            };

          ## Our packages:
          packages = {
            ## Our package (Python 3.13):
            default = mkPackage pkgs.python313;

            ## Our package (Python 3.14):
            pypara-py314 = mkPackage pkgs.python314;
          };
        in
        {
          ## Building our packages runs their test suites:
          checks = {
            pypara-py313 = packages.default;
            pypara-py314 = packages.pypara-py314;
          };

          devShells = {
            ## Development shell (Python 3.13):
            default = mkShell pkgs.python313;

            ## Development shell (Python 3.14):
            py314 = mkShell pkgs.python314;
          };

          inherit packages;
        };
    };
}
