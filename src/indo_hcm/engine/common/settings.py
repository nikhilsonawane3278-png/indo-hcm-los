"""Shared machinery for chapter interpretation settings (Chapters 2-5, 7, 9, 10).

A chapter defines a frozen dataclass subclassing SettingsBase and three class-level maps:
OPTIONS (field -> allowed values, first one is not necessarily the default), SETTING_IDS
(field -> "S3-1" ...) and DESCRIPTIONS (setting id -> text). No chapter values live here.
"""

from __future__ import annotations

from dataclasses import fields
from typing import ClassVar


class SettingsBase:
    OPTIONS: ClassVar[dict[str, tuple[str, ...]]] = {}
    SETTING_IDS: ClassVar[dict[str, str]] = {}
    DESCRIPTIONS: ClassVar[dict[str, str]] = {}

    def __post_init__(self) -> None:
        for name, allowed in self.OPTIONS.items():
            value = getattr(self, name)
            if value not in allowed:
                raise ValueError(f"{self.SETTING_IDS[name]} {name}: {value!r} not one of {allowed}")

    def tag(self, name: str) -> tuple[str, str]:
        return (self.SETTING_IDS[name], f"{name}={getattr(self, name)}")

    def as_dict(self) -> dict[str, object]:
        return {f.name: getattr(self, f.name) for f in fields(self)}

    def changed_from_default(self) -> dict[str, object]:
        default = type(self)()
        return {f.name: getattr(self, f.name) for f in fields(self)
                if getattr(self, f.name) != getattr(default, f.name)}
