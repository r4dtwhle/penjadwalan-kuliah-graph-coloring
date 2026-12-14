"""Interface algoritma + perekam langkah (step trace) untuk replay di dashboard."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict


@dataclass
class Step:
    step: int
    phase: str                 # "coloring" | "room" | "optimize"
    action: str                # order | pick | try | assign | new_color | room_assign | room_fail | move | ...
    message: str
    vertex: str | None = None
    color: int | None = None
    room: str | None = None
    blocked_by: list[str] = field(default_factory=list)
    data: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


class Trace:
    """Algoritma memanggil `record()` setiap mengambil keputusan.

    Event `assign`, `move` dan `room_assign` mengubah state; event lain hanya
    penjelasan. Dashboard memutar ulang event ini tanpa menjalankan ulang algoritma.
    """

    def __init__(self, limit: int = 20000):
        self.steps: list[Step] = []
        self.limit = limit
        self.truncated = False

    def record(self, phase: str, action: str, message: str, **kw) -> None:
        if len(self.steps) >= self.limit:
            self.truncated = True
            return
        self.steps.append(Step(step=len(self.steps) + 1, phase=phase, action=action,
                               message=message, **kw))

    def __len__(self):
        return len(self.steps)

    def to_list(self) -> list[dict]:
        return [s.to_dict() for s in self.steps]


def first_free_color(G, v, coloring, trace: Trace | None, phase="coloring", start=0) -> int:
    """Cari warna terkecil yang tidak dipakai tetangga v (inti strategi greedy)."""
    c = start
    while True:
        blocked = sorted(u for u in G[v] if coloring.get(u) == c)
        if not blocked:
            return c
        if trace is not None:
            trace.record(phase, "try", f"Slot {c + 1} tidak bisa untuk {v}: bentrok dengan {', '.join(blocked)}",
                         vertex=v, color=c, blocked_by=blocked)
        c += 1
