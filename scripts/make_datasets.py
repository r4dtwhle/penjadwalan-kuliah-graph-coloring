"""Membuat dataset bawaan di folder data/.  Jalankan: python scripts/make_datasets.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scheduler.core.generator import generate  # noqa: E402
from scheduler.core.loader import DATA_DIR, save_json  # noqa: E402
from scheduler.core.models import Course, Dataset, Room  # noqa: E402

DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat"]


def contoh() -> Dataset:
    C = Course
    courses = [
        C("IF101", "Algoritma & Pemrograman", "Dr. Andi", ["IF-1A"], 40),
        C("IF102", "Matematika Diskrit", "Dr. Budi", ["IF-1A", "IF-1B"], 75),
        C("IF103", "Pengantar TI", "Dr. Citra", ["IF-1B"], 38),
        C("IF104", "Algoritma & Pemrograman", "Dr. Andi", ["IF-1B"], 38),
        C("IF105", "Kalkulus", "Dr. Budi", ["IF-1A"], 40),
        C("IF201", "Struktur Data", "Dr. Andi", ["IF-3A"], 35),
        C("IF202", "Basis Data", "Dr. Dewi", ["IF-3A", "IF-3B"], 70),
        C("IF203", "Statistika", "Dr. Budi", ["IF-3B"], 36),
        C("IF204", "Sistem Operasi", "Dr. Eko", ["IF-3A"], 35),
        C("IF205", "Pemrograman Web", "Dr. Citra", ["IF-3B"], 36),
        C("IF301", "Kecerdasan Buatan", "Dr. Dewi", ["IF-5A"], 42),
        C("IF302", "Jaringan Komputer", "Dr. Eko", ["IF-5A"], 42),
        C("IF303", "Rekayasa Perangkat Lunak", "Dr. Citra", ["IF-5A"], 42),
        C("IF304", "Data Mining", "Dr. Dewi", ["IF-5A"], 42),
        C("IF305", "Keamanan Siber", "Dr. Eko", ["IF-3B", "IF-5A"], 78),
        C("IF106", "Pengantar TI", "Dr. Citra", ["IF-1A"], 40),
    ]
    rooms = [Room("R101", 40), Room("R102", 45), Room("Aula", 90)]
    return Dataset("contoh-prodi-if", courses, rooms, DAYS,
                   ["07:30-10:00", "10:15-12:45", "13:30-16:00"], max_per_day_per_group=2, late_periods=1)


if __name__ == "__main__":
    DATA_DIR.mkdir(exist_ok=True)
    sets = [contoh(),
            generate(30, 10, 8, 5, seed=1, name="acak-sedang-30mk"),
            generate(80, 25, 16, 10, seed=2, name="acak-besar-80mk"),
            generate(40, 8, 6, 3, seed=3, name="acak-padat-40mk")]
    for ds in sets:
        save_json(ds, DATA_DIR / f"{ds.name}.json")
        print("ditulis", ds.name, len(ds.courses), "MK")
