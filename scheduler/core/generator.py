"""Generator dataset acak (untuk eksperimen skala kecil/sedang/besar)."""
from __future__ import annotations

import random

from .loader import DEFAULT_DAYS, DEFAULT_PERIODS
from .models import Course, Dataset, Room

TOPICS = ["Algoritma", "Basis Data", "Jaringan", "Kecerdasan Buatan", "Statistika",
          "Kalkulus", "Pemrograman Web", "Sistem Operasi", "Grafika", "Etika Profesi",
          "Struktur Data", "Matematika Diskrit", "Rekayasa Perangkat Lunak", "Keamanan Siber",
          "Data Mining", "Interaksi Manusia Komputer", "Mobile Programming", "Cloud Computing",
          "Pembelajaran Mesin", "Arsitektur Komputer"]
NAMES = ["Andi", "Budi", "Citra", "Dewi", "Eko", "Fitri", "Gilang", "Hana", "Irfan",
         "Joko", "Kartika", "Lukman", "Maya", "Nanda", "Oki", "Putri", "Rizal", "Sari"]


def generate(n_courses=20, n_lecturers=8, n_groups=6, n_rooms=4, seed=42,
             name=None, days=None, periods=None) -> Dataset:
    rng = random.Random(seed)
    lecturers = [f"Dr. {NAMES[i % len(NAMES)]}" + (f" {i // len(NAMES) + 1}" if i >= len(NAMES) else "")
                 for i in range(n_lecturers)]
    semesters = ["1", "3", "5", "7"]
    groups = [f"IF-{semesters[i % 4]}{chr(65 + i // 4)}" for i in range(n_groups)]

    courses = []
    for i in range(n_courses):
        topic = TOPICS[i % len(TOPICS)]
        suffix = f" {i // len(TOPICS) + 1}" if i >= len(TOPICS) else ""
        k = 1 if rng.random() < 0.7 else 2           # 30% mata kuliah gabungan 2 kelas
        g = rng.sample(groups, k)
        students = sum(rng.randint(25, 45) for _ in g)
        courses.append(Course(code=f"MK{i + 1:03d}", name=topic + suffix,
                              lecturer=rng.choice(lecturers), groups=g, students=students))

    caps = [40, 50, 60, 80, 100, 120]
    rooms = [Room(name=f"R{101 + i}", capacity=caps[min(i, len(caps) - 1)] if i < 3 else rng.choice(caps))
             for i in range(n_rooms)]
    # pastikan ada ruang yang cukup besar
    need = max(c.students for c in courses)
    if max(r.capacity for r in rooms) < need:
        rooms[-1].capacity = need
    return Dataset(name=name or f"acak-{n_courses}mk-seed{seed}", courses=courses, rooms=rooms,
                   days=days or DEFAULT_DAYS, periods=periods or DEFAULT_PERIODS)
