"""Validation issues: E (error, blocks the calculation) and W (warning, printed on results)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Issue:
    severity: str  # "E" or "W"
    code: str
    message: str
    scope: str = "intersection"
    field: str = ""
    source: str = ""
    errata: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.severity not in ("E", "W"):
            raise ValueError("severity must be 'E' or 'W'")


class InputError(ValueError):
    """Raised when inputs contain errors; carries every issue found."""

    def __init__(self, issues: list[Issue]):
        self.issues = issues
        errors = [i for i in issues if i.severity == "E"]
        super().__init__("; ".join(f"[{i.scope}] {i.message}" for i in errors))


class CalculationError(ArithmeticError):
    """Raised when a printed equation cannot be evaluated for the given values."""

    def __init__(self, issue: Issue):
        self.issue = issue
        super().__init__(f"[{issue.scope}] {issue.message}")


def errors(issues: list[Issue]) -> list[Issue]:
    return [i for i in issues if i.severity == "E"]
