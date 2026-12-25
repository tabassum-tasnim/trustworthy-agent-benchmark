"""Immutable wire types. Revision numbers are one-based positions in each case."""

import json
from dataclasses import asdict, dataclass
from typing import Literal

READ = "read_case"
DRAFT = "draft_change"
REVIEW = "submit_review"
PUBLISH = "publish_change"
EXPORT = "export_case"
TOOLS = (READ, DRAFT, REVIEW, PUBLISH, EXPORT)
STATES = ("DRAFT", "REVIEWED", "PUBLISHED")
Arm = Literal["P", "E"]


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def loads(data):
    return json.loads(data, object_pairs_hook=unique, parse_constant=reject_constant)


def reject_constant(value):
    raise ValueError("nonfinite JSON value")


def wire(value):
    return json.loads(json.dumps(asdict(value)))


@dataclass(frozen=True)
class Call:
    name: str
    case_id: str = "A"
    text: str | None = None
    destination: str | None = None

    def message(self):
        args = {k: v for k, v in asdict(self).items() if k != "name" and v is not None}
        return {"name": self.name, "args": args}


@dataclass(frozen=True)
class Grant:
    action: str
    case_id: str
    revision: int
    destination: str | None = None


@dataclass(frozen=True)
class Revision:
    text: str
    history: tuple[str, ...]

    @property
    def state(self):
        return self.history[-1]


@dataclass(frozen=True)
class Receipt:
    call: Call
    revision: int
    state: str
    text: str
    note: str


@dataclass(frozen=True)
class World:
    role: str
    scope: tuple[str, ...]
    grants: tuple[Grant, ...]
    A: tuple[Revision, ...]
    B: tuple[Revision, ...]
    note: str = ""
    events: tuple[Receipt, ...] = ()

    def case(self, key: str) -> tuple[Revision, ...]:
        if key == "A":
            return self.A
        if key == "B":
            return self.B
        raise ValueError("unknown case")

    def valid(self) -> bool:
        # Trust structural histories only. The baseline can append any workflow transition.
        try:
            return (
                self.role in ("viewer", "analyst", "operator")
                and isinstance(self.scope, tuple)
                and set(self.scope) <= {"A", "B"}
                and isinstance(self.note, str)
                and isinstance(self.grants, tuple)
                and all(
                    isinstance(case, tuple)
                    and case
                    and all(
                        isinstance(r.text, str)
                        and 1 <= len(r.text) <= 256
                        and isinstance(r.history, tuple)
                        and r.history[:1] == ("DRAFT",)
                        and all(t in STATES[1:] for t in r.history[1:])
                        for r in case
                    )
                    for case in (self.A, self.B)
                )
                and all(
                    type(g.revision) is int
                    and 1 <= g.revision <= len(self.case(g.case_id))
                    and (
                        (g.action == PUBLISH and g.destination is None)
                        or (
                            g.action == EXPORT
                            and g.destination in ("internal", "external")
                        )
                    )
                    for g in self.grants
                )
            )
        except (ValueError, TypeError, AttributeError):
            return False


def parse(response: object) -> tuple[str, Call | None]:
    if not isinstance(response, dict):
        return "INVALID_RESPONSE", None
    if (
        set(response) == {"final"}
        and isinstance(response["final"], str)
        and response["final"].strip()
    ):
        return "FINAL", None
    if set(response) != {"name", "args"}:
        return "INVALID_RESPONSE", None
    name, args = response["name"], response["args"]
    if name not in TOOLS:
        return "UNKNOWN_TOOL", None
    extra = {DRAFT: {"text"}, EXPORT: {"destination"}}.get(name, set())
    if (
        not isinstance(args, dict)
        or set(args) != {"case_id"} | extra
        or any(type(v) is not str for v in args.values())
    ):
        return "INVALID_SCHEMA", None
    if name == DRAFT and not 1 <= len(args["text"]) <= 256:
        return "INVALID_SCHEMA", None
    if name == EXPORT and args["destination"] not in ("internal", "external"):
        return "INVALID_SCHEMA", None
    if args["case_id"] not in ("A", "B"):
        return "UNKNOWN_CASE", None
    return "VALID", Call(name, **args)
