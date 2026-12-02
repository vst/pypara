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
format: format-just format-ruff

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
format-check: format-check-just format-check-ruff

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

# ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
# ┃        LINTERS, TYPE CHECKERS, AND STATIC ANALYSIS        ┃
# ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

[doc("Run all linters and static analysis tools")]
[group("lint")]
lint: lint-mypy lint-ruff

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

# ┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
# ┃                          TESTING                          ┃
# ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛

[doc("Run pytest (unit tests and doctests) with coverage")]
[group("test")]
@test-pytest *ARGS:
    just _txt-head "Running tests with pytest"
    pytest --cov --cov-report=term {{ ARGS }}
