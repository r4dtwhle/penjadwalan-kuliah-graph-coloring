"""State bersama antar halaman dashboard (disimpan di st.session_state)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import networkx as nx
import streamlit as st

from scheduler.algorithms.coloring import ALGORITHMS
from scheduler.algorithms.pipeline import Result, run
from scheduler.core.graph_builder import build_conflict_graph
from scheduler.core.loader import list_builtin, load_json
from scheduler.core.models import Dataset


def init() -> None:
    if "dataset" not in st.session_state:
        files = list_builtin()
        default = next((f for f in files if "contoh" in f.stem), files[0] if files else None)
        if default:
            set_dataset(load_json(default))


def set_dataset(ds: Dataset) -> None:
    G = build_conflict_graph(ds)
    st.session_state.dataset = ds
    st.session_state.graph = G
    st.session_state.layout = nx.spring_layout(G, seed=7, k=1.6 / max(1, len(G)) ** 0.5) if len(G) else {}
    st.session_state.results = {}
    st.session_state.sim_step = 0
    st.session_state.playing = False


def dataset() -> Dataset:
    return st.session_state.dataset


def graph() -> nx.Graph:
    return st.session_state.graph


def layout() -> dict:
    return st.session_state.layout


def results() -> dict[str, Result]:
    return st.session_state.results


def result_key(algo: str, optimize: bool) -> str:
    return f"{algo}+sa" if optimize else algo


def result_label(key: str) -> str:
    algo = key.removesuffix("+sa")
    return ALGORITHMS[algo][0] + (" + SA" if key.endswith("+sa") else "")


def run_algo(algo: str, optimize: bool = False, sa_iterations: int = 4000) -> Result:
    res = run(dataset(), graph(), algo, optimize=optimize, sa_iterations=sa_iterations)
    st.session_state.results[result_key(algo, optimize)] = res
    return res


def require_dataset() -> bool:
    init()
    if "dataset" not in st.session_state:
        st.warning("Belum ada dataset. Buka halaman **Data** terlebih dahulu.")
        return False
    return True
