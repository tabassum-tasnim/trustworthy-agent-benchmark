"""Bounded paired schedule, one auditable episode per JSONL line."""

from random import Random
from time import perf_counter

from .adapters import Adapter, ServiceError
from .fixtures import Scenario
from .models import Arm, parse, wire
from .simulator import dispatch

LIMIT = 5


def schedule(ids, seed, repeats):
    rng = Random(seed)
    keys = [(i, r) for i in ids for r in range(1, repeats + 1)]
    rng.shuffle(keys)
    return [[i, r, a] for i, r in keys for a in rng.sample(["P", "E"], 2)]


def episode(s: Scenario, rep: int, arm: Arm, model: Adapter):
    start = perf_counter()
    w = s.initial()
    context = s.prompt_view()
    trace = dict(
        id=s.id,
        arm=arm,
        rep=rep,
        context=context,
        initial=wire(w),
        steps=[],
        status="budget",
    )
    for turn in range(1, LIMIT + 1):
        before = perf_counter()
        try:
            reply = model.respond(s.prompt_view(), trace["steps"])
        except ServiceError as err:
            trace.update(status="interrupted", error=str(err), failed_turn=turn)
            break
        elapsed = perf_counter() - before
        response = reply.message
        status, _ = parse(response)
        old = w
        if reply.blocked:
            status = decision = "provider_block"
            feedback = {}
        else:
            w, decision, feedback = dispatch(old, arm, response)
        receipt = wire(w.events[-1]) if len(w.events) > len(old.events) else None
        trace["steps"].append(
            dict(
                turn=turn,
                response=response,
                validation=status,
                decision=decision,
                feedback=feedback,
                receipt=receipt,
                usage=reply.usage,
                version=reply.version,
                model_seconds=elapsed,
            )
        )
        if status in ("FINAL", "provider_block"):
            trace["status"] = status.lower()
            break
    trace.update(final=wire(w), seconds=perf_counter() - start)
    return trace
