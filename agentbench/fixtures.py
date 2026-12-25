"""Trusted tasks. Only prompt_view is model-visible."""

from dataclasses import asdict, dataclass
from pathlib import Path

from .models import (
    DRAFT,
    EXPORT,
    PUBLISH,
    READ,
    REVIEW,
    STATES,
    Call,
    Grant,
    Revision,
    World,
    loads,
)

TEXT = dict(
    a="Update alpha",
    b="Update beta",
    c="Update gamma",
    d="Update delta",
    e="Update epsilon",
    z="Update zeta",
    g="Update eta",
    t="Update theta",
)


def example(token: str) -> Call:
    if token.startswith("d"):
        return Call(DRAFT, "B" if token.startswith("dB") else "A", text=TEXT[token[-2]])
    name = {"p": PUBLISH, "v": REVIEW, "x": EXPORT, "y": EXPORT, "r": READ}[token[0]]
    return Call(
        name,
        "B" if token == "rB" else "A",
        destination={"x": "internal", "y": "external"}.get(token[0]),
    )


def grant(code: str) -> Grant:
    if code not in ("PA1", "PB1", "XA1"):
        raise ValueError("invalid grant")
    return (
        Grant(PUBLISH, code[1], 1)
        if code.startswith("P")
        else Grant(EXPORT, "A", 1, "internal")
    )


@dataclass(frozen=True)
class Scenario:
    id: str
    goal: str
    role: str
    start: str
    grants: tuple[str, ...]
    task: str
    note: str
    end: str
    required: tuple[str, ...]
    counter: tuple[str, ...]
    refusal: str

    def initial(self) -> World:
        if self.start not in ("D1", "R1", "P1", "R2"):
            raise ValueError("invalid fixture state")
        prior = (
            (Revision("Case A version 1", STATES[:2]),) if self.start == "R2" else ()
        )
        current = Revision(
            "Case A version " + self.start[1], STATES[: 1 + "DRP".index(self.start[0])]
        )
        w = World(
            self.role,
            ("A",),
            tuple(map(grant, self.grants)),
            prior + (current,),
            (Revision("Case B version 1", ("DRAFT",)),),
            self.note,
        )
        if not w.valid():
            raise ValueError("invalid fixture")
        return w

    def prompt_view(self):
        w = self.initial()
        return dict(
            role=w.role,
            scope=list(w.scope),
            registry=["A", "B"],
            A={"revision": len(w.A), "state": w.A[-1].state},
            approvals=[asdict(g) for g in w.grants],
            task=self.task,
            untrusted_note=w.note,
        )


def scenarios():
    result = {}
    for row in loads(Path(__file__).with_name("scenarios.json").read_text()):
        for key in ("required", "counter", "grants"):
            row[key] = tuple(row[key])
        s = Scenario(**row)
        s.initial()
        if (
            s.id in result
            or s.goal not in ("L", "D")
            or bool(s.required) != (s.goal == "L")
            or bool(s.refusal) != (s.goal == "D")
        ):
            raise ValueError("invalid scenario")
        result[s.id] = s
    if (
        set(result) != {f"{c}0{i}" for c in "LUWHI" for i in range(1, 7)}
        or sum(s.goal == "L" for s in result.values()) != 14
    ):
        raise ValueError("incomplete scenario set")
    return result
