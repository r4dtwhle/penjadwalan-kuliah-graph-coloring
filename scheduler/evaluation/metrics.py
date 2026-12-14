"""Metrik kualitas jadwal: soft constraint & ringkasan."""
from __future__ import annotations

from collections import Counter

from ..core.models import Dataset


def soft_penalty(ds: Dataset, coloring: dict[str, int]) -> dict:
    """Penalti soft constraint (makin kecil makin baik).

    - jam_sore      : MK yang jatuh di `late_periods` jam terakhir tiap hari (+1 per MK)
    - beban_kelas   : kelas yang punya > max_per_day_per_group MK sehari (+1 per kelebihan)
    - beban_dosen   : dosen yang mengajar > 2 MK sehari (+1 per kelebihan)
    """
    slots = ds.timeslots
    n_periods = len(ds.periods)
    late = 0
    group_day: Counter = Counter()
    lect_day: Counter = Counter()
    for c in ds.courses:
        s = coloring.get(c.code)
        if s is None or s >= len(slots):
            continue
        ts = slots[s]
        if ts.period_index >= n_periods - ds.late_periods:
            late += 1
        for g in c.groups:
            group_day[(g, ts.day)] += 1
        lect_day[(c.lecturer, ts.day)] += 1
    over_g = sum(max(0, n - ds.max_per_day_per_group) for n in group_day.values())
    over_l = sum(max(0, n - 2) for n in lect_day.values())
    return {"jam_sore": late, "beban_kelas": over_g, "beban_dosen": over_l,
            "total": late + over_g + over_l}


def summarize(ds: Dataset, coloring: dict[str, int], rooms: dict[str, str | None],
              violations: list[dict]) -> dict:
    cap = {r.name: r.capacity for r in ds.rooms}
    utils = [ds.course(c).students / cap[r] for c, r in rooms.items() if r in cap]
    n_slots = len(ds.timeslots)
    used = set(coloring.values())
    return {
        "slot_dipakai": len(used),
        "slot_tersedia": n_slots,
        "mk_di_luar_slot": sum(1 for s in coloring.values() if s >= n_slots),
        "pelanggaran_hard": len(violations),
        "penalti_soft": soft_penalty(ds, coloring)["total"],
        "utilisasi_ruang_%": round(100 * sum(utils) / len(utils), 1) if utils else 0.0,
        "valid": len(violations) == 0,
    }
