"""Greedy room assignment (best-fit) + perbaikan bila ruang di suatu slot habis."""
from __future__ import annotations

from collections import defaultdict

import networkx as nx

from ..core.models import Dataset
from .base import Trace

P = "room"


def best_fit_room(students: int, rooms_sorted, used: set) -> str | None:
    """Ruang terkecil yang masih muat dan belum dipakai di slot itu."""
    for r in rooms_sorted:
        if r.name not in used and r.capacity >= students:
            return r.name
    return None


def assign_rooms(ds: Dataset, G: nx.Graph, coloring: dict, trace: Trace) -> tuple[dict, dict]:
    coloring = dict(coloring)
    rooms_sorted = sorted(ds.rooms, key=lambda r: (r.capacity, r.name))
    students = {c.code: c.students for c in ds.courses}
    used: dict[int, set] = defaultdict(set)
    rooms: dict = {}
    pending: list = []

    by_slot = defaultdict(list)
    for v, c in coloring.items():
        by_slot[c].append(v)

    trace.record(P, "order", "Fase ruang: per slot, MK peserta terbanyak dapat ruang terkecil yang muat (best-fit).")
    for c in sorted(by_slot):
        for v in sorted(by_slot[c], key=lambda x: (-students[x], x)):
            r = best_fit_room(students[v], rooms_sorted, used[c])
            if r:
                used[c].add(r)
                rooms[v] = r
                trace.record(P, "room_assign", f"{v} ({students[v]} mhs) → ruang {r} di slot {c + 1}",
                             vertex=v, color=c, room=r)
            else:
                pending.append(v)
                trace.record(P, "room_fail", f"Slot {c + 1}: tidak ada ruang kosong yang muat untuk {v} "
                                             f"({students[v]} mhs) → akan dipindah", vertex=v, color=c)

    # Perbaikan greedy: pindahkan MK ke slot lain yang bebas bentrok & ada ruangnya.
    n_slots = len(ds.timeslots)
    for v in sorted(pending, key=lambda x: (-students[x], x)):
        old = coloring[v]
        target = None
        c = 0
        while target is None:
            if c != old and all(coloring.get(u) != c for u in G[v]):
                r = best_fit_room(students[v], rooms_sorted, used[c])
                if r:
                    target = (c, r)
            c += 1
            if c > n_slots + len(coloring):     # pengaman
                break
        if target is None:      # tidak ada ruang yang muat sama sekali → dilaporkan validator
            continue
        c, r = target
        coloring[v] = c
        used[c].add(r)
        rooms[v] = r
        trace.record(P, "move", f"{v} dipindah slot {old + 1} → slot {c + 1}, ruang {r}",
                     vertex=v, color=c, room=r, data={"from": old})
    return coloring, rooms
