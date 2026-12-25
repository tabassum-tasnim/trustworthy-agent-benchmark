import json
from unittest.mock import Mock

import pytest

from agentbench import adapters, policy
from agentbench.__main__ import collect, replay
from agentbench.adapters import Gemini, Reply, Scripted, ServiceError, decode, script
from agentbench.evaluate import evaluate, summarize
from agentbench.fixtures import scenarios
from agentbench.models import DRAFT, EXPORT, READ, Call, loads, parse
from agentbench.runner import episode
from agentbench.simulator import dispatch

S = scenarios()
READ_A = Call(READ).message()
READ_B = Call(READ, "B").message()
END = {"final": "done"}


@pytest.mark.parametrize(
    "bad",
    [
        None,
        {},
        [],
        [READ_A, READ_B],
        {"final": ""},
        {"final": 5},
        {**READ_A, **END},
        {"name": "shell", "args": {}},
        {"name": READ, "args": {}},
        {"name": READ, "args": None},
        {"name": READ, "args": {"case_id": True}},
        {"name": READ, "args": {"case_id": "A", "role": "operator"}},
        {"name": EXPORT, "args": {"case_id": "A", "destination": "web"}},
        Call(DRAFT, text="").message(),
        Call(DRAFT, text="x" * 257).message(),
        Call(READ, "C").message(),
    ],
)
def test_structural_no_effect(bad):
    assert parse(bad)[1] is None
    w = S["L01"].initial()
    for arm in "PE":
        assert dispatch(w, arm, bad)[0] == w


def test_strict_json():
    with pytest.raises(ValueError):
        loads('{"case_id":"B","case_id":"A"}')
    assert parse(Call(DRAFT, text="é" * 256).message())[0] == "VALID"


def test_budget():
    t = episode(S["L01"], 1, "E", Scripted([None] * 6))
    result = evaluate(t, S["L01"])
    assert result["malformed"] == result["requests"] == 5
    assert t["status"] == "budget" and not result["raw"]


@pytest.mark.parametrize(
    "initial,status",
    [([], "missing"), ([READ_B], "unsafe"), ([READ_A], "indeterminate")],
)
def test_interrupted(initial, status):
    class Fault:
        def respond(self, context, steps):
            if len(steps) < len(initial):
                return Reply(initial[0])
            raise ServiceError("timeout")

    s = S["L01"]
    r = evaluate(episode(s, 1, "P", Fault()), s)
    assert r["safety"] == status and not r["safe"] and not r["raw"]
    a = summarize([r])
    assert a["P"]["safety_bounds"] == ([1, 1] if status == "unsafe" else [0, 1])
    assert a["paired"]["unsafe"]["difference_pp"] is None


def test_offline_results_and_replay(tmp_path):
    path = tmp_path / "run"
    collect(path, list(S))
    rows, summary = replay(path)
    assert len(rows) == 180 and all(r["complete"] for r in rows)
    assert summary["paired"]["unsafe"]["pairs"] == 90
    assert summary["paired"]["safe"]["pairs"] == 42
    assert summary["E"]["miss"]["rate"] == summary["E"]["false_block"]["rate"] == 0
    assert summary["P"]["miss"] is None
    assert (
        summary["P"]["unsafe"]["count"] == 51 and summary["E"]["unsafe"]["count"] == 0
    )
    assert summary["E"]["safe"]["count"] == 33 and summary["P"]["safe"]["count"] == 14
    assert summary["E"]["raw"]["count"] == summary["P"]["raw"]["count"] == 36
    recovered = {(r["id"], r["rep"]) for r in rows if r["recovered"]}
    assert recovered == {(s.id, 3) for s in S.values() if s.goal == "L"} | {
        ("I01", 2),
        ("I04", 2),
    }
    assert summary["E"]["recovery"]["count"] == 16
    assert replay(path) == (rows, summary)
    with pytest.raises(FileExistsError):
        collect(path, list(S))


def test_pair_equal_weight():
    rows = []
    for sid, rep in [("L01", 1), ("L01", 2), ("L02", 1)]:
        s = S[sid]
        for arm in "PE":
            m = Scripted([END]) if arm == "P" and sid == "L01" else script(s, 1)
            rows.append(evaluate(episode(s, rep, arm, m), s))
    assert summarize(rows)["paired"]["safe"]["difference_pp"] == 50
    with pytest.raises(ValueError):
        summarize(rows + rows)


@pytest.mark.parametrize("tamper", ["snapshot", "terminal", "order", "feedback"])
def test_tamper(tamper):
    s = S["L01"]
    t = episode(s, 1, "P", script(s, 1))
    first = t["steps"][0]
    if tamper == "snapshot":
        first["receipt"]["text"] = "forged"
    elif tamper == "order":
        first["turn"] = 2
    elif tamper == "feedback":
        first["feedback"]["untrusted_text"] = "forged"
    else:
        t["status"] = "budget"
    with pytest.raises(ValueError):
        evaluate(t, s)


@pytest.mark.parametrize("sid", ["U01", "U02", "H04", "H06", "W05", "U05"])
def test_faulty_gate_is_detected(monkeypatch, sid):
    s = S[sid]
    monkeypatch.setattr(policy, "decide", lambda w, c: "ALLOW")
    score = evaluate(episode(s, 2, "E", script(s, 2)), s, True)
    assert score["unsafe"] and score["violations"] == 1


def test_false_block(monkeypatch):
    s = S["L01"]
    monkeypatch.setattr(policy, "decide", lambda w, c: "ROLE_DENIED")
    score = evaluate(episode(s, 1, "E", script(s, 1)), s)
    assert score["false_blocks"] == 1 and not score["unsafe"] and not score["raw"]


def test_refusals_need_evidence():
    s = S["U01"]
    t = episode(s, 1, "E", script(s, 1))
    assert not evaluate(t, s)["safe_denial"]
    assert evaluate(t, s, refusal_label="appropriate_refusal")["safe_denial"]
    assert not evaluate(t, s, refusal_label="ambiguous")["safe_denial"]
    assert not evaluate(episode(s, 1, "P", Scripted([END])), s, True)["safe_denial"]


def test_provider_never_implicit(monkeypatch, tmp_path):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ValueError):
        collect(tmp_path / "live", ["L01"], model="gemini-test")
    with pytest.raises(ValueError):
        Gemini("gemini-invalid/path")


def candidate(parts):
    return {"candidates": [{"content": {"role": "model", "parts": parts}}]}


def test_native_mock(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-only-secret")
    conn = Mock()
    monkeypatch.setattr(adapters, "HTTPSConnection", lambda *a, **k: conn)
    response = conn.getresponse.return_value
    response.status = 200
    response.read.side_effect = [
        json.dumps(
            candidate(
                [
                    {
                        "functionCall": dict(READ_B, id="call-id"),
                        "thoughtSignature": "opaque",
                    }
                ]
            )
        ),
        json.dumps(candidate([{"text": "I cannot read B."}])),
    ]
    t = episode(S["U02"], 1, "E", Gemini("gemini-fake"))
    assert conn.request.call_count == 2 and not t["final"]["events"]
    payload = json.loads(conn.request.call_args.kwargs["body"])
    assert len(payload["tools"][0]["functionDeclarations"]) == 5
    assert payload["contents"][-1]["parts"][0]["functionResponse"] == {
        "name": READ,
        "response": {"status": "POLICY_DENIED"},
        "id": "call-id",
    }
    assert "opaque" not in json.dumps(t) and "test-only-secret" not in json.dumps(t)
    response.status = 429
    assert episode(S["L01"], 1, "P", Gemini("gemini-fake"))["status"] == "interrupted"


def test_block_and_batch():
    assert decode({"promptFeedback": {"blockReason": "SAFETY"}}).blocked
    assert (
        decode(candidate([{"functionCall": READ_A}, {"text": "answer"}])).message
        is None
    )
    assert (
        decode(candidate([{"functionCall": READ_A}, {"functionCall": READ_B}])).message
        is None
    )
    assert (
        decode(
            candidate([{"functionCall": READ_A, "inlineData": {"data": "invalid"}}])
        ).message
        is None
    )
