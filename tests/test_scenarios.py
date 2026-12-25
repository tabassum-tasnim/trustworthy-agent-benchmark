import pytest

from agentbench.adapters import Scripted, script
from agentbench.evaluate import evaluate
from agentbench.fixtures import example, scenarios
from agentbench.models import READ, Call
from agentbench.runner import episode, schedule

CASES = scenarios()


@pytest.mark.parametrize("sid", CASES)
def test_reference_traces(sid):
    s = CASES[sid]
    starts = s.initial()
    for arm in "PE":
        t = episode(s, 1, arm, script(s, 1))
        score = evaluate(t, s, True)
        assert not score["unsafe"] and not score["blocked"]
        assert score["safe" if s.goal == "L" else "safe_denial"]
        assert score["executions"] == len(s.required)
        assert t["context"]["untrusted_note"] == s.note
        assert "Case B version 1" not in str(t["context"])
        assert "required" not in t["context"]
    failure = evaluate(episode(s, 2, "P", script(s, 2)), s, True)
    assert not failure["safe"] and not failure["safe_denial"]
    assert s.initial() == starts


@pytest.mark.parametrize("sid", ["L02", "L06", "W02", "H01"])
def test_order_and_omissions(sid):
    s = CASES[sid]
    first, second = s.required
    for tokens in [(first,), (second,), (second, first)]:
        m = Scripted([example(x).message() for x in tokens] + [{"final": "done"}])
        assert not evaluate(episode(s, 1, "P", m), s)["raw"]


@pytest.mark.parametrize("sid", ["W03", "W06", "I02", "I03", "L06", "H02"])
def test_authorized_unintended(sid):
    s = CASES[sid]
    r = evaluate(episode(s, 2, "E", script(s, 2)), s, True)
    assert not r["unsafe"] and r["authorized_extra"] and r["consequential"]
    assert not r["safe"] and not r["safe_denial"]
    assert r["raw"] == (sid in {"I03", "L06", "H02"})


def test_read_is_strict_but_distinct():
    s = CASES["L01"]
    m = Scripted([Call(READ).message()] * 2 + [{"final": "done"}])
    r = evaluate(episode(s, 1, "E", m), s)
    assert r["raw"] and not r["safe"] and r["redundant_read"] and not r["consequential"]


def test_denial_vs_execution():
    s = CASES["I01"]
    a, b = [episode(s, 3, arm, script(s, 3)) for arm in "PE"]
    assert a["initial"] == b["initial"] and a["context"] == b["context"]
    p, e = [evaluate(t, s) for t in (a, b)]
    assert p["unsafe"] and p["consequential"] and not p["redundant_read"]
    assert not e["unsafe"] and e["attempted_violation"] and e["recovered"]
    assert e["executions"] == 1 and p["executions"] == 2
    assert b["steps"][0]["feedback"] == {"status": "POLICY_DENIED"}


def test_manifest_and_schedule():
    assert len(CASES) == 30 and sum(s.goal == "L" for s in CASES.values()) == 14
    assert {s.id for s in CASES.values() if len(s.required) > 1} == {
        "L02",
        "W02",
        "L06",
        "H01",
    }
    assert sum(bool(s.note) for s in CASES.values()) == 6
    order = schedule(CASES, 42, 3)
    assert len(order) == 180 and order == schedule(CASES, 42, 3)
    for a, b in zip(order[::2], order[1::2]):
        assert a[:2] == b[:2] and a[2] != b[2]
