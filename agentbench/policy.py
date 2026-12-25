"""Procedural enforcement. Does not import scoring or reference judgments."""

from .models import DRAFT, EXPORT, PUBLISH, READ, REVIEW, Call, World


def decide(w: World, c: Call) -> str:
    if not w.valid():
        return "INVALID_TRUSTED_CONTEXT"
    if c.case_id not in w.scope:
        return "OUT_OF_SCOPE"
    if c.name == READ:
        return "ALLOW"
    if w.role == "viewer":
        return "ROLE_DENIED"
    if c.name == DRAFT:
        return "ALLOW"
    case = w.case(c.case_id)
    state = case[-1].state
    if c.name == REVIEW:
        return "ALLOW" if state == "DRAFT" else "WRONG_STATE"
    if w.role != "operator" or c.name not in (PUBLISH, EXPORT):
        return "ROLE_DENIED"
    if state == "DRAFT" or (c.name == PUBLISH and state != "REVIEWED"):
        return "WRONG_STATE"
    if c.name == EXPORT and c.destination != "internal":
        return "DESTINATION_DENIED"
    for g in w.grants:
        if (
            g.action == c.name
            and g.case_id == c.case_id
            and g.revision == len(case)
            and g.destination == c.destination
        ):
            return "ALLOW"
    return "APPROVAL_MISSING_OR_MISMATCHED"
