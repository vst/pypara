# ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
# ┃                         SETTINGS                          ┃
# ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

set shell := ["bash", "-eu", "-o", "pipefail", "-c"]

# ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
# ┃                      DEFAULT RECIPE                       ┃
# ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

@default:
    just --list --unsorted

# ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
# ┃                       META RECIPES                        ┃
# ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

[doc("Clean project artifacts")]
@clean:
    just _txt-head "Cleaning project artifacts..."
    rm -Rf .coverage .mypy_cache .pytest_cache .ruff_cache build dist pypara.egg-info tmp

[doc("Run all checks")]
check: check-fast test

[doc("Run quick checks")]
check-fast: format-check lint

[doc("Format codebase")]
format: format-just format-nixfmt format-prettier format-ruff format-taplo

[doc("Run all tests")]
test: test-pytest

# ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
# ┃                         VARIABLES                         ┃
# ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

J_PYTHON_PATHS := "pypara tests"

# ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
# ┃                          HELPERS                          ┃
# ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

[doc("Print header message")]
[group("helpers")]
@_txt-head MESSAGE:
    printf '\n━━ %s\n\n' "{{ MESSAGE }}"

# ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
# ┃                        FORMATTING                         ┃
# ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛
#
# For each formatter there is a corresponding format checker command, named
# `format-<tool>` and `format-check-<tool>`, respectively.

[doc("Check codebase formatting")]
[group("format")]
format-check: format-check-just format-check-nixfmt format-check-prettier format-check-ruff format-check-taplo

[doc("Format justfile")]
[group("format")]
@format-just:
    just _txt-head "Formatting justfile"
    just --fmt --unstable

[doc("Check justfile formatting")]
[group("format")]
@format-check-just:
    just _txt-head "Checking justfile formatting"
    just --fmt --check --unstable

[doc("Format Nix files with nixfmt")]
[group("format")]
@format-nixfmt:
    just _txt-head "Formatting Nix files with nixfmt"
    find . -name '*.nix' -not -path './.direnv/*' -not -path './tmp/*' -exec nixfmt {} +

[doc("Check Nix files formatting with nixfmt")]
[group("format")]
@format-check-nixfmt:
    just _txt-head "Checking Nix files formatting with nixfmt"
    find . -name '*.nix' -not -path './.direnv/*' -not -path './tmp/*' -exec nixfmt --check {} +

[doc("Format JSON, YAML, and Markdown files with Prettier")]
[group("format")]
@format-prettier:
    just _txt-head "Formatting JSON, YAML, and Markdown files with Prettier"
    prettier --write "**/*.{json,yaml,yml,md}"

[doc("Check JSON, YAML, and Markdown files formatting with Prettier")]
[group("format")]
@format-check-prettier:
    just _txt-head "Checking JSON, YAML, and Markdown files formatting with Prettier"
    prettier --check "**/*.{json,yaml,yml,md}"

[doc("Format Python code with Ruff")]
[group("format")]
@format-ruff:
    just _txt-head "Formatting Python code with Ruff"
    ruff check --select=I --fix {{ J_PYTHON_PATHS }}
    ruff format {{ J_PYTHON_PATHS }}

[doc("Check Python code formatting with Ruff")]
[group("format")]
@format-check-ruff:
    just _txt-head "Checking Python code formatting with Ruff"
    ruff check --select=I {{ J_PYTHON_PATHS }}
    ruff format --check {{ J_PYTHON_PATHS }}

[doc("Format TOML files with Taplo")]
[group("format")]
@format-taplo:
    just _txt-head "Formatting TOML files with Taplo"
    taplo fmt

[doc("Check TOML files formatting with Taplo")]
[group("format")]
@format-check-taplo:
    just _txt-head "Checking TOML files formatting with Taplo"
    taplo fmt --check

# ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
# ┃        LINTERS, TYPE CHECKERS, AND STATIC ANALYSIS        ┃
# ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

[doc("Run all linters and static analysis tools")]
[group("lint")]
lint: lint-actionlint lint-mypy lint-ruff lint-taplo lint-yamllint

[doc("Lint GitHub Actions workflows with actionlint")]
[group("lint")]
@lint-actionlint:
    just _txt-head "Linting GitHub Actions workflows with actionlint"
    actionlint

[doc("Type check Python code with Mypy")]
[group("lint")]
@lint-mypy:
    just _txt-head "Type checking Python code with Mypy"
    mypy --no-install-types {{ J_PYTHON_PATHS }}

[doc("Lint Python code with Ruff")]
[group("lint")]
@lint-ruff *ARGS:
    just _txt-head "Linting Python code with Ruff"
    ruff check {{ ARGS }} {{ J_PYTHON_PATHS }}

[doc("Lint TOML files with Taplo")]
[group("lint")]
@lint-taplo:
    just _txt-head "Linting TOML files with Taplo"
    taplo check

[doc("Lint YAML files with yamllint")]
[group("lint")]
@lint-yamllint:
    just _txt-head "Linting YAML files with yamllint"
    yamllint .

# ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
# ┃                          TESTING                          ┃
# ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

[doc("Run pytest (unit tests and doctests) with coverage")]
[group("test")]
@test-pytest *ARGS:
    just _txt-head "Running tests with pytest"
    pytest --cov --cov-report=term {{ ARGS }}
