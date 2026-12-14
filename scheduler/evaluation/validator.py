"""Pemeriksa hard constraint jadwal."""
from __future__ import annotations

from collections import defaultdict

import networkx as nx

from ..core.models import Dataset


def validate(ds: Dataset, G: nx.Graph, coloring: dict[str, int],
             rooms: dict[str, str | None]) -> list[dict]:
    """Kembalikan daftar pelanggaran hard constraint (kosong = jadwal valid)."""
    out = []
    n_slots = len(ds.timeslots)
    cap = {r.name: r.capacity for r in ds.rooms}

    for c in ds.courses:
        if c.code not in coloring:
            out.append({"jenis": "belum terjadwal", "mk": c.code, "detail": "tidak punya slot"})
            continue
        if coloring[c.code] >= n_slots:
            out.append({"jenis": "slot tidak cukup", "mk": c.code,
                        "detail": f"butuh slot ke-{coloring[c.code] + 1}, tersedia {n_slots}"})
        r = rooms.get(c.code)
        if r is None:
            out.append({"jenis": "tanpa ruang", "mk": c.code, "detail": "tidak dapat ruang"})
        elif cap.get(r, 0) < c.students:
            out.append({"jenis": "kapasitas", "mk": c.code,
                        "detail": f"{c.students} mhs > kapasitas {r} ({cap.get(r, 0)})"})

    for u, v, d in G.edges(data=True):
        if u in coloring and coloring.get(u) == coloring.get(v):
            out.append({"jenis": "bentrok", "mk": f"{u} & {v}",
                        "detail": "; ".join(d.get("reasons", []))})

    used = defaultdict(list)
    for code, s in coloring.items():
        if rooms.get(code):
            used[(s, rooms[code])].append(code)
    for (s, r), codes in used.items():
        if len(codes) > 1:
            out.append({"jenis": "ruang ganda", "mk": " & ".join(codes),
                        "detail": f"ruang {r} di slot {s + 1} dipakai {len(codes)} MK"})
    return out
