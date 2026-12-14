"""Simulated Annealing untuk soft constraint (opsional, setelah greedy).

Gerakan hanya diterima bila hard constraint tetap terpenuhi (tidak bentrok, ada
ruang yang muat), jadi optimasi tidak pernah merusak jadwal greedy.
"""
from __future__ import annotations

import math
import random
from collections import defaultdict

import networkx as nx

from ..core.models import Dataset
from ..evaluation.metrics import soft_penalty
from .base import Trace
from .room_assign import best_fit_room

P = "optimize"
OVERFLOW_W = 50   # bobot MK yang berada di luar slot tersedia


def _cost(ds, coloring):
    n = len(ds.timeslots)
    return soft_penalty(ds, coloring)["total"] + OVERFLOW_W * sum(1 for s in coloring.values() if s >= n)


def simulated_annealing(ds: Dataset, G: nx.Graph, coloring: dict, rooms: dict, trace: Trace,
                        iterations: int = 4000, t0: float = 2.0, alpha: float = 0.999,
                        seed: int = 0) -> tuple[dict, dict]:
    rng = random.Random(seed)
    coloring, rooms = dict(coloring), dict(rooms)
    rooms_sorted = sorted(ds.rooms, key=lambda r: (r.capacity, r.name))
    students = {c.code: c.students for c in ds.courses}
    n_slots = len(ds.timeslots)
    used = defaultdict(set)
    for v, r in rooms.items():
        if r:
            used[coloring[v]].add(r)

    cost = _cost(ds, coloring)
    best = (cost, dict(coloring), dict(rooms))
    shown_c, shown_r = dict(coloring), dict(rooms)   # state yang terlihat di replay
    trace.record(P, "order", f"Simulated Annealing dimulai. Penalti awal = {cost}.", data={"cost": cost})
    T = t0
    nodes = list(coloring)
    for it in range(iterations):
        v = rng.choice(nodes)
        old_c, old_r = coloring[v], rooms.get(v)
        new_c = rng.randrange(n_slots)
        if new_c == old_c or any(coloring.get(u) == new_c for u in G[v]):
            T *= alpha
            continue
        r = best_fit_room(students[v], rooms_sorted, used[new_c])
        if r is None:
            T *= alpha
            continue
        coloring[v] = new_c
        new_cost = _cost(ds, coloring)
        delta = new_cost - cost
        if delta <= 0 or rng.random() < math.exp(-delta / max(T, 1e-9)):
            if old_r:
                used[old_c].discard(old_r)
            used[new_c].add(r)
            rooms[v] = r
            cost = new_cost
            if delta != 0:   # gerakan netral (delta 0) tidak dicatat agar log tidak penuh
                trace.record(P, "move", f"Iterasi {it}: {v} slot {old_c + 1} → {new_c + 1} (ruang {r}), "
                                        f"penalti {cost - delta} → {cost}", vertex=v, color=new_c, room=r,
                             data={"from": old_c, "cost": cost, "T": round(T, 4)})
                shown_c[v], shown_r[v] = new_c, r
            if cost < best[0]:
                best = (cost, dict(coloring), dict(rooms))
        else:
            coloring[v] = old_c
        T *= alpha

    cost, coloring_b, rooms_b = best
    # sinkronkan state replay ke solusi terbaik (juga menutup gerakan netral yang tidak dicatat)
    for v in coloring_b:
        if coloring_b[v] != shown_c.get(v) or rooms_b.get(v) != shown_r.get(v):
            trace.record(P, "move", f"Finalisasi solusi terbaik: {v} → slot {coloring_b[v] + 1}, ruang {rooms_b[v]}",
                         vertex=v, color=coloring_b[v], room=rooms_b[v], data={"from": shown_c.get(v), "cost": cost})
    trace.record(P, "done", f"Selesai. Penalti terbaik = {cost}.", data={"cost": cost})
    return coloring_b, rooms_b
