import sys
from pathlib import Path

import networkx as nx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scheduler.algorithms.base import Trace  # noqa: E402
from scheduler.algorithms.coloring import ALGORITHMS  # noqa: E402
from scheduler.algorithms.pipeline import replay_states, run  # noqa: E402
from scheduler.core.generator import generate  # noqa: E402
from scheduler.core.graph_builder import build_conflict_graph  # noqa: E402
from scheduler.core.models import Dataset  # noqa: E402
from scheduler.evaluation.validator import validate  # noqa: E402

COLORING_ALGOS = list(ALGORITHMS)


def is_proper(G, col):
    return all(col[u] != col[v] for u, v in G.edges()) and set(col) == set(G.nodes)


@pytest.mark.parametrize("algo", COLORING_ALGOS)
@pytest.mark.parametrize("seed", range(5))
def test_coloring_is_proper_on_random_graphs(algo, seed):
    G = nx.gnp_random_graph(25, 0.3, seed=seed)
    G = nx.relabel_nodes(G, {i: f"v{i}" for i in G})
    col = ALGORITHMS[algo][1](G, Trace())
    assert is_proper(G, col)


@pytest.mark.parametrize("algo", COLORING_ALGOS)
def test_known_chromatic_numbers(algo):
    fn = ALGORITHMS[algo][1]
    K5 = nx.relabel_nodes(nx.complete_graph(5), str)
    assert max(fn(K5, Trace()).values()) + 1 == 5
    bip = nx.relabel_nodes(nx.complete_bipartite_graph(4, 4), str)
    k = max(fn(bip, Trace()).values()) + 1
    assert k == 2 or algo == "greedy"        # greedy dasar boleh lebih buruk (bergantung urutan)


def test_exact_is_not_worse_than_greedy():
    G = nx.relabel_nodes(nx.gnp_random_graph(18, 0.4, seed=3), str)
    exact = max(ALGORITHMS["exact"][1](G, Trace()).values()) + 1
    for a in ("greedy", "welsh_powell", "dsatur", "rlf"):
        assert exact <= max(ALGORITHMS[a][1](G, Trace()).values()) + 1


def test_conflict_graph_edges():
    ds = generate(15, 4, 3, 3, seed=1)
    G = build_conflict_graph(ds)
    for a in ds.courses:
        for b in ds.courses:
            if a.code < b.code:
                should = a.lecturer == b.lecturer or bool(set(a.groups) & set(b.groups))
                assert G.has_edge(a.code, b.code) == should


@pytest.mark.parametrize("algo", ["greedy", "welsh_powell", "dsatur", "rlf"])
@pytest.mark.parametrize("optimize", [False, True])
def test_pipeline_valid_schedule(algo, optimize):
    ds = generate(30, 10, 8, 5, seed=1)
    G = build_conflict_graph(ds)
    res = run(ds, G, algo, optimize=optimize, sa_iterations=1500)
    hard = [v for v in validate(ds, G, res.coloring, res.rooms) if v["jenis"] != "slot tidak cukup"]
    assert hard == []
    # replay trace harus menghasilkan state akhir yang sama
    col, rooms = replay_states(res.trace)[-1]
    assert col == res.coloring and rooms == res.rooms


def test_optimizer_never_increases_penalty():
    ds = generate(40, 12, 8, 6, seed=5)
    G = build_conflict_graph(ds)
    base = run(ds, G, "dsatur")
    opt = run(ds, G, "dsatur", optimize=True, sa_iterations=3000)
    assert opt.metrics["penalti_soft"] <= base.metrics["penalti_soft"] or base.metrics["mk_di_luar_slot"] > 0
    assert opt.metrics["pelanggaran_hard"] <= base.metrics["pelanggaran_hard"]


def test_room_shortage_forces_move():
    from scheduler.core.models import Course, Room
    # 3 MK tidak saling bentrok → 1 slot, tapi hanya 1 ruang → harus dipisah ke 3 slot
    ds = Dataset("t", [Course("A", "a", "L1", ["G1"], 10), Course("B", "b", "L2", ["G2"], 10),
                       Course("C", "c", "L3", ["G3"], 10)], [Room("R", 20)], ["Senin"], ["1", "2", "3"])
    G = build_conflict_graph(ds)
    res = run(ds, G, "dsatur")
    assert res.initial_slots == 1
    assert res.metrics["slot_dipakai"] == 3 and res.metrics["valid"]
