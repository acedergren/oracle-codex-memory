from __future__ import annotations

from pathlib import Path
from typing import Any, get_type_hints


try:
    from pydantic import BaseModel, ConfigDict, Field
except Exception:
    _MISSING = object()

    class _Field:
        def __init__(self, default: Any = _MISSING, default_factory: Any = None):
            self.default = default
            self.default_factory = default_factory

        def value(self) -> Any:
            if self.default_factory is not None:
                return self.default_factory()
            if self.default is _MISSING:
                return _MISSING
            return self.default

    class BaseModel:
        def __init__(self, **data: Any):
            hints = get_type_hints(self.__class__)
            for name, annotation in hints.items():
                default = getattr(self.__class__, name, _MISSING)
                if name in data:
                    value = data[name]
                elif isinstance(default, _Field):
                    value = default.value()
                elif default is not _MISSING:
                    value = default
                else:
                    raise TypeError(f"Missing required field: {name}")
                if annotation is Path and isinstance(value, str):
                    value = Path(value)
                setattr(self, name, value)

        def model_dump(self, mode: str | None = None) -> dict[str, Any]:
            del mode
            return {
                name: _dump_value(getattr(self, name))
                for name in get_type_hints(self.__class__)
                if hasattr(self, name)
            }

    def ConfigDict(**kwargs: Any) -> dict[str, Any]:
        return kwargs

    def Field(default: Any = _MISSING, *, default_factory: Any = None, **kwargs: Any) -> Any:
        del kwargs
        return _Field(default=default, default_factory=default_factory)


def _dump_value(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, list):
        return [_dump_value(item) for item in value]
    if isinstance(value, dict):
        return {key: _dump_value(item) for key, item in value.items()}
    return value
