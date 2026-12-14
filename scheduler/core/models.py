"""Model data penjadwalan kuliah."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict


@dataclass
class Course:
    code: str
    name: str
    lecturer: str
    groups: list[str]          # kelas/rombel yang mengikuti, mis. ["IF-1A"]
    students: int

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Room:
    name: str
    capacity: int

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Timeslot:
    index: int
    day: str
    period: str               # mis. "07:00-09:30"
    period_index: int         # urutan jam dalam sehari (0 = pagi)

    @property
    def label(self) -> str:
        return f"{self.day} {self.period}"


@dataclass
class Dataset:
    name: str
    courses: list[Course]
    rooms: list[Room]
    days: list[str]
    periods: list[str]
    # soft constraint
    max_per_day_per_group: int = 2
    late_periods: int = 1      # n jam terakhir tiap hari dianggap "sore" (dihindari)

    timeslots: list[Timeslot] = field(default_factory=list)

    def __post_init__(self):
        if not self.timeslots:
            self.timeslots = build_timeslots(self.days, self.periods)

    def course(self, code: str) -> Course:
        return self._course_map()[code]

    def _course_map(self) -> dict[str, Course]:
        return {c.code: c for c in self.courses}

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "days": self.days,
            "periods": self.periods,
            "max_per_day_per_group": self.max_per_day_per_group,
            "late_periods": self.late_periods,
            "courses": [c.to_dict() for c in self.courses],
            "rooms": [r.to_dict() for r in self.rooms],
        }

    @staticmethod
    def from_dict(d: dict) -> "Dataset":
        return Dataset(
            name=d.get("name", "dataset"),
            courses=[Course(**c) for c in d["courses"]],
            rooms=[Room(**r) for r in d["rooms"]],
            days=list(d["days"]),
            periods=list(d["periods"]),
            max_per_day_per_group=int(d.get("max_per_day_per_group", 2)),
            late_periods=int(d.get("late_periods", 1)),
        )


def build_timeslots(days: list[str], periods: list[str]) -> list[Timeslot]:
    """Urutan slot dibuat *interleaved* per hari (Senin-1, Selasa-1, ..., Senin-2, ...).

    Warna ke-k dipetakan ke slot ke-k, sehingga warna-warna awal tersebar ke
    hari yang berbeda dan pagi lebih dulu terisi daripada sore.
    """
    slots = []
    idx = 0
    for p_i, p in enumerate(periods):
        for d in days:
            slots.append(Timeslot(index=idx, day=d, period=p, period_index=p_i))
            idx += 1
    return slots
