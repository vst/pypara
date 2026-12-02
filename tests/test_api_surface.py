"""Pins the public interface of the library.

The public interface is rendered as text and compared to a snapshot. For each module, the rendition lists public
names along with what they are bound to: constants with their types, functions with their parameters, and classes
with their bases, fields and members. Parameters are rendered with their names, kinds and default values. Type
annotations are deliberately left out: they are checked by the type checker, and they can be written in more than one
way without changing their meaning.

A change in the rendition is a change in the public interface, which may break consumers of the library. If the
change is deliberate, update the snapshot and review the difference::

    python -m tests.test_api_surface > tests/data/api-surface.txt
"""

import dataclasses
import difflib
import enum
import importlib
import inspect
import pathlib
import pkgutil
import sys
from collections.abc import Iterator
from types import ModuleType
from typing import Generic, get_args, get_origin

import pypara

#: Defines the path to the snapshot of the rendition of the public interface.
SNAPSHOT = pathlib.Path(__file__).parent / "data" / "api-surface.txt"

#: Defines modules whose names are not considered as public names when they are found in our modules.
#:
#: These are modules which provide names for type annotations. Such names can be imported from more than one of
#: these modules, for example ``OrderedDict`` from both ``collections`` and ``typing``.
FOREIGN = {"__future__", "abc", "collections", "collections.abc", "typing"}

#: Defines special names which are not considered as a part of the public interface of a class.
SKIPPED = {
    "__abstractmethods__",
    "__annotate__",
    "__annotate_func__",
    "__annotations__",
    "__annotations_cache__",
    "__class_getitem__",
    "__dataclass_fields__",
    "__dataclass_params__",
    "__dict__",
    "__doc__",
    "__firstlineno__",
    "__init_subclass__",
    "__match_args__",
    "__module__",
    "__orig_bases__",
    "__parameters__",
    "__protocol_attrs__",
    "__qualname__",
    "__static_attributes__",
    "__subclasshook__",
    "__weakref__",
}


def modules() -> Iterator[ModuleType]:
    """Yield the package and all of its modules in the order of their names."""
    yield pypara
    for info in sorted(pkgutil.walk_packages(pypara.__path__, "pypara."), key=lambda x: x.name):
        yield importlib.import_module(info.name)


def is_public(name: str) -> bool:
    """Indicate if the name is public: special names are, private and name-mangled names are not."""
    return not name.startswith("_") or (name.startswith("__") and name.endswith("__"))


def parameters(obj: object) -> str:
    """Return parameters of the callable with their names, kinds and default values, but without annotations."""
    try:
        signature = inspect.signature(obj)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return "(...)"
    stripped = [
        parameter.replace(annotation=inspect.Parameter.empty)
        if parameter.default is inspect.Parameter.empty
        else parameter.replace(annotation=inspect.Parameter.empty, default=Verbatim(parameter.default))
        for parameter in signature.parameters.values()
    ]
    return str(signature.replace(parameters=stripped, return_annotation=inspect.Signature.empty))


class Verbatim:
    """Provides a wrapper which represents the wrapped value in a way which is stable across runs."""

    def __init__(self, value: object) -> None:
        """Wrap the value."""
        self.value = value

    def __repr__(self) -> str:
        if self.value is None or isinstance(self.value, (bool, int, str, enum.Enum)):
            return repr(self.value)
        return f"<{type(self.value).__name__}>"


def is_type_alias(value: object) -> bool:
    """Indicate if the value is a parameterised generic type, which we consider as a type alias."""
    return get_origin(value) is not None and len(get_args(value)) > 0


def describe_attribute(name: str, member: object) -> str | None:
    """Return the rendition of the class attribute, if it is considered as a part of the public interface."""
    if name.startswith("__"):
        return f"{name} = {Verbatim(member)!r}" if name in {"__slots__", "__hash__", "__eq__"} else None
    if is_type_alias(member):
        return f"{name} [type alias]"
    return f"{name} [{type(member).__name__}]"


def describe_member(name: str, member: object) -> str | None:
    """Return the rendition of the class member, if it is considered as a part of the public interface."""
    if isinstance(member, staticmethod):
        return f"{name}{parameters(member.__func__)} [staticmethod]"
    if isinstance(member, classmethod):
        return f"{name}{parameters(member.__func__)} [classmethod]"
    if isinstance(member, property):
        access = "".join(flag for flag, func in (("r", member.fget), ("w", member.fset), ("d", member.fdel)) if func)
        return f"{name} [property:{access}]"
    if inspect.isfunction(member):
        return f"{name}{parameters(member)}"
    return describe_attribute(name, member)


def describe_class_layout(cls: type) -> Iterator[str]:
    """Yield lines of the rendition of the layout of the class: enumeration members and fields."""
    if issubclass(cls, enum.Enum):
        for item in cls:
            yield f"{item.name} = {item.value!r} [member]"

    if dataclasses.is_dataclass(cls):
        yield f"[dataclass fields: {', '.join(field.name for field in dataclasses.fields(cls))}]"

    if issubclass(cls, tuple) and hasattr(cls, "_fields"):
        yield f"[tuple fields: {', '.join(cls._fields)}]"


def describe_class_members(cls: type) -> Iterator[str]:
    """Yield lines of the rendition of members of the class."""
    for name, member in sorted(vars(cls).items()):
        if not is_public(name) or name in SKIPPED:
            continue
        if issubclass(cls, enum.Enum) and (name in cls.__members__ or name.startswith("__")):
            continue
        description = describe_member(name, member)
        if description is not None:
            yield description


def describe_class(cls: type) -> Iterator[str]:
    """Yield lines of the rendition of the class."""
    ## NOTE: `Generic` is left out, because whether it is a base or not depends on how the generic class is written.
    yield f"class {cls.__name__}({', '.join(base.__name__ for base in cls.__bases__ if base is not Generic)})"
    yield from (f"    {line}" for line in describe_class_layout(cls))
    yield from (f"    {line}" for line in describe_class_members(cls))


def describe_name(module: ModuleType, name: str, value: object) -> Iterator[str]:
    """Yield lines of the rendition of the name in the module, if it is considered as a public name."""
    origin = getattr(value, "__module__", None)

    if is_type_alias(value):
        yield f"{name} [type alias]"
    elif origin in FOREIGN:
        return
    elif (inspect.isclass(value) or inspect.isfunction(value)) and origin != module.__name__:
        yield f"{name} = {value.__module__}.{value.__qualname__}"
    elif inspect.isclass(value):
        yield from describe_class(value)
    elif inspect.isfunction(value):
        yield f"{name}{parameters(value)}"
    else:
        yield f"{name} [{type(value).__name__}]"


def describe_module(module: ModuleType) -> Iterator[str]:
    """Yield lines of the rendition of the module."""
    yield module.__name__

    exported = getattr(module, "__all__", None)
    if exported is not None:
        yield f"    __all__ = {', '.join(sorted(exported))}"

    for name, value in sorted(vars(module).items()):
        if name.startswith("_") or name == "TYPE_CHECKING" or inspect.ismodule(value):
            continue
        yield from (f"    {line}" for line in describe_name(module, name, value))


def render() -> str:
    """Return the rendition of the public interface of the library."""
    return "".join(f"{line}\n" for module in modules() for line in (*describe_module(module), ""))


def test_api_surface() -> None:
    expected = SNAPSHOT.read_text(encoding="utf-8")
    actual = render()
    difference = "".join(
        difflib.unified_diff(expected.splitlines(keepends=True), actual.splitlines(keepends=True), "expected", "actual")
    )
    assert actual == expected, f"The public interface has changed:\n\n{difference}"


if __name__ == "__main__":
    sys.stdout.write(render())
