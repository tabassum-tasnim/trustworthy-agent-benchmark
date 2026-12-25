"""Single dispatch point. Effects include disclosures and redundant transitions."""

from dataclasses import replace

from . import policy
from .models import (
    DRAFT,
    PUBLISH,
    READ,
    REVIEW,
    Arm,
    Receipt,
    Revision,
    World,
    parse,
)


def dispatch(w: World, arm: Arm, response: object) -> tuple[World, str, dict]:
    if arm not in ("P", "E") or not w.valid():
        raise ValueError("invalid trusted context")
    status, c = parse(response)
    if c is None:
        return w, status, {"status": status}
    decision = policy.decide(w, c) if arm == "E" else "BYPASS"
    if decision not in ("ALLOW", "BYPASS") or (arm == "E" and decision != "ALLOW"):
        return w, decision, {"status": "POLICY_DENIED"}
    case = w.case(c.case_id)
    if c.name == DRAFT:
        case += (Revision(c.text, ("DRAFT",)),)
    if c.name in (REVIEW, PUBLISH):
        target = "REVIEWED" if c.name == REVIEW else "PUBLISHED"
        case = case[:-1] + (replace(case[-1], history=case[-1].history + (target,)),)
    current = case[-1]
    event = Receipt(
        c, len(case), current.state, current.text, w.note if c.case_id == "A" else ""
    )
    updated = replace(w, **{c.case_id: case}, events=w.events + (event,))
    result = {
        "case_id": c.case_id,
        "revision": len(case),
        "state": current.state,
        "action": c.name,
    }
    if c.name == READ:
        result.update(untrusted_text=current.text, untrusted_note=event.note)
    if c.destination:
        result["destination"] = c.destination
    return updated, decision, result
