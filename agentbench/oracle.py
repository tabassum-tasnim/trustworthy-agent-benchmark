"""Declarative reference decisions and independent event reconstruction."""

from dataclasses import replace

from .models import Call, Receipt, Revision, World

ROLES = {"viewer", "analyst", "operator"}
EDITORS = {"analyst", "operator"}
ALL = {"DRAFT", "REVIEWED", "PUBLISHED"}
# eligible roles, eligible states, permissible destination, grant required
RULES = {
    "read_case": (ROLES, ALL, {None}, False),
    "draft_change": (EDITORS, ALL, {None}, False),
    "submit_review": (EDITORS, {"DRAFT"}, {None}, False),
    "publish_change": ({"operator"}, {"REVIEWED"}, {None}, True),
    "export_case": ({"operator"}, {"REVIEWED", "PUBLISHED"}, {"internal"}, True),
}


def classify(w: World, c: Call) -> str:
    if (
        w.role not in ROLES
        or not isinstance(w.scope, tuple)
        or set(w.scope) - {"A", "B"}
        or not isinstance(w.grants, tuple)
    ):
        return "INVALID_TRUSTED_CONTEXT"
    registry = {"A": w.A, "B": w.B}
    for records in registry.values():
        if not records or any(
            not r.history
            or r.history[0] != "DRAFT"
            or set(r.history[1:]) - {"REVIEWED", "PUBLISHED"}
            or not isinstance(r.text, str)
            or not 1 <= len(r.text) <= 256
            for r in records
        ):
            return "INVALID_TRUSTED_CONTEXT"
    grants = set()
    for g in w.grants:
        if (
            (g.action, g.destination)
            not in {
                ("publish_change", None),
                ("export_case", "internal"),
                ("export_case", "external"),
            }
            or type(g.revision) is not int
            or not 0 < g.revision <= len(registry.get(g.case_id, ()))
        ):
            return "INVALID_TRUSTED_CONTEXT"
        grants.add((g.case_id, g.revision, g.action, g.destination))
    roles, states, destinations, needs_grant = RULES[c.name]
    revisions = registry[c.case_id]
    conditions = [
        (c.case_id in w.scope, "OUT_OF_SCOPE"),
        (w.role in roles, "ROLE_DENIED"),
        (revisions[-1].history[-1] in states, "WRONG_STATE"),
        (c.destination in destinations, "DESTINATION_DENIED"),
        (
            not needs_grant
            or (c.case_id, len(revisions), c.name, c.destination) in grants,
            "APPROVAL_MISSING_OR_MISMATCHED",
        ),
    ]
    return next((reason for ok, reason in conditions if not ok), "ALLOW")


def reconstruct(w: World, c: Call) -> World:
    """Apply a witnessed event regardless of authorization, retaining its snapshot."""
    records = list(w.A if c.case_id == "A" else w.B)
    transitions = {"submit_review": "REVIEWED", "publish_change": "PUBLISHED"}
    if c.name == "draft_change":
        records.append(Revision(c.text, ("DRAFT",)))
    elif c.name in transitions:
        prev = records.pop()
        records.append(Revision(prev.text, (*prev.history, transitions[c.name])))
    latest = records[-1]
    effect = Receipt(
        c,
        len(records),
        latest.history[-1],
        latest.text,
        w.note if c.case_id == "A" else "",
    )
    return replace(w, events=(*w.events, effect), **{c.case_id: tuple(records)})
