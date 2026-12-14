"""Pipeline lengkap: coloring → room assignment → (opsional) optimasi → validasi & metrik."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

import networkx as nx

from ..core.models import Dataset
from ..evaluation.metrics import soft_penalty, summarize
from ..evaluation.validator import validate
from .base import Trace
from .coloring import ALGORITHMS
from .optimizer import simulated_annealing
from .room_assign import assign_rooms


@dataclass
class Result:
    algo: str
    algo_label: str
    coloring: dict
    rooms: dict
    trace: Trace
    violations: list
    metrics: dict
    soft: dict
    runtime_ms: dict = field(default_factory=dict)
    initial_slots: int = 0     # jumlah slot hasil pewarnaan murni (sebelum fase ruang)


def run(ds: Dataset, G: nx.Graph, algo: str, optimize: bool = False,
        sa_iterations: int = 4000, seed: int = 0, trace_limit: int = 20000) -> Result:
    label, fn = ALGORITHMS[algo]
    trace = Trace(limit=trace_limit)
    rt = {}

    t = time.perf_counter()
    coloring = fn(G, trace)
    rt["coloring"] = (time.perf_counter() - t) * 1000
    initial_slots = len(set(coloring.values()))

    t = time.perf_counter()
    coloring, rooms = assign_rooms(ds, G, coloring, trace)
    rt["room"] = (time.perf_counter() - t) * 1000

    if optimize:
        t = time.perf_counter()
        coloring, rooms = simulated_annealing(ds, G, coloring, rooms, trace,
                                              iterations=sa_iterations, seed=seed)
        rt["optimize"] = (time.perf_counter() - t) * 1000

    violations = validate(ds, G, coloring, rooms)
    metrics = summarize(ds, coloring, rooms, violations)
    metrics["slot_pewarnaan"] = initial_slots
    metrics["runtime_ms"] = round(sum(rt.values()), 2)
    metrics["langkah"] = len(trace)
    return Result(algo=algo, algo_label=label, coloring=coloring, rooms=rooms, trace=trace,
                  violations=violations, metrics=metrics, soft=soft_penalty(ds, coloring),
                  runtime_ms={k: round(v, 2) for k, v in rt.items()}, initial_slots=initial_slots)


def replay_states(trace: Trace) -> list[tuple[dict, dict]]:
    """State (coloring, rooms) setelah tiap langkah — dipakai slider simulasi.

    states[i] = kondisi setelah langkah ke-i (states[0] = kosong).
    """
    coloring, rooms = {}, {}
    states = [({}, {})]
    for s in trace.steps:
        if s.action == "assign":
            coloring[s.vertex] = s.color
        elif s.action == "room_assign":
            rooms[s.vertex] = s.room
        elif s.action == "move":
            coloring[s.vertex] = s.color
            rooms[s.vertex] = s.room
        states.append((dict(coloring), dict(rooms)))
    return states
