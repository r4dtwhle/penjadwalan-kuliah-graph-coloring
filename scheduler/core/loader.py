"""Membaca & memvalidasi dataset (JSON atau CSV)."""
from __future__ import annotations

import io
import json
from pathlib import Path

import pandas as pd

from .models import Course, Dataset, Room

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

DEFAULT_DAYS = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat"]
DEFAULT_PERIODS = ["07:00-09:30", "09:40-12:10", "13:00-15:30", "15:40-18:10"]


def list_builtin() -> list[Path]:
    return sorted(DATA_DIR.glob("*.json"))


def load_json(path_or_text) -> Dataset:
    if isinstance(path_or_text, Path):
        d = json.loads(path_or_text.read_text(encoding="utf-8"))
    else:
        d = json.loads(path_or_text)
    return Dataset.from_dict(d)


def save_json(ds: Dataset, path: Path) -> None:
    path.write_text(json.dumps(ds.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")


def courses_from_df(df: pd.DataFrame) -> list[Course]:
    """Kolom: code, name, lecturer, groups (pisah ';'), students."""
    need = {"code", "name", "lecturer", "groups", "students"}
    miss = need - set(c.strip().lower() for c in df.columns)
    if miss:
        raise ValueError(f"Kolom mata kuliah kurang: {', '.join(sorted(miss))}")
    df = df.rename(columns={c: c.strip().lower() for c in df.columns})
    out = []
    for _, r in df.iterrows():
        if pd.isna(r["code"]) or str(r["code"]).strip() == "":
            continue
        groups = [g.strip() for g in str(r["groups"]).split(";") if g.strip()]
        out.append(Course(code=str(r["code"]).strip(), name=str(r["name"]).strip(),
                          lecturer=str(r["lecturer"]).strip(), groups=groups,
                          students=int(r["students"])))
    return out


def rooms_from_df(df: pd.DataFrame) -> list[Room]:
    df = df.rename(columns={c: c.strip().lower() for c in df.columns})
    if not {"name", "capacity"} <= set(df.columns):
        raise ValueError("Kolom ruangan harus: name, capacity")
    return [Room(name=str(r["name"]).strip(), capacity=int(r["capacity"]))
            for _, r in df.iterrows() if str(r["name"]).strip()]


def load_csv(courses_bytes: bytes, rooms_bytes: bytes, name="upload",
             days=None, periods=None) -> Dataset:
    c = courses_from_df(pd.read_csv(io.BytesIO(courses_bytes)))
    r = rooms_from_df(pd.read_csv(io.BytesIO(rooms_bytes)))
    return Dataset(name=name, courses=c, rooms=r,
                   days=days or DEFAULT_DAYS, periods=periods or DEFAULT_PERIODS)


def validate_dataset(ds: Dataset) -> list[str]:
    """Kembalikan daftar masalah input (kosong = valid)."""
    issues = []
    codes = [c.code for c in ds.courses]
    dup = {c for c in codes if codes.count(c) > 1}
    if dup:
        issues.append(f"Kode mata kuliah duplikat: {', '.join(sorted(dup))}")
    if not ds.rooms:
        issues.append("Belum ada ruangan.")
    if not ds.days or not ds.periods:
        issues.append("Hari/jam belum diisi.")
    maxcap = max((r.capacity for r in ds.rooms), default=0)
    for c in ds.courses:
        if c.students <= 0:
            issues.append(f"{c.code}: jumlah mahasiswa harus > 0")
        if c.students > maxcap:
            issues.append(f"{c.code}: {c.students} mhs melebihi ruang terbesar ({maxcap})")
        if not c.groups:
            issues.append(f"{c.code}: belum punya kelas/rombel")
    return issues
