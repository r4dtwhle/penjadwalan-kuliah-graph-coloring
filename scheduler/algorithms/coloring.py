"""Algoritma pewarnaan graf (warna = slot waktu).

Semua fungsi bertanda tangan sama: `f(G, trace) -> dict[vertex, color]`.
"""
from __future__ import annotations

import time

import networkx as nx

from .base import Trace, first_free_color

P = "coloring"


# --------------------------------------------------------------------------- #
# 1. Greedy dasar (First Fit) — urutan sesuai input
# --------------------------------------------------------------------------- #
def greedy_basic(G: nx.Graph, trace: Trace) -> dict:
    order = list(G.nodes)
    trace.record(P, "order", "Urutan simpul = urutan input data (tanpa heuristik).",
                 data={"order": order})
    coloring: dict = {}
    for v in order:
        trace.record(P, "pick", f"Ambil {v} (urutan berikutnya).", vertex=v)
        c = first_free_color(G, v, coloring, trace)
        coloring[v] = c
        trace.record(P, "assign", f"{v} → slot {c + 1}", vertex=v, color=c)
    return coloring


# --------------------------------------------------------------------------- #
# 2. Welsh–Powell — urut derajat menurun, warnai per warna
# --------------------------------------------------------------------------- #
def welsh_powell(G: nx.Graph, trace: Trace) -> dict:
    order = sorted(G.nodes, key=lambda v: (-G.degree(v), str(v)))
    trace.record(P, "order", "Urutkan simpul berdasarkan derajat (jumlah bentrok) terbesar.",
                 data={"order": order, "degree": {v: G.degree(v) for v in order}})
    coloring: dict = {}
    c = 0
    while len(coloring) < len(order):
        trace.record(P, "new_color", f"Buka slot {c + 1}: telusuri daftar dari atas.", color=c)
        members: list = []
        for v in order:
            if v in coloring:
                continue
            blocked = sorted(u for u in G[v] if u in members)
            if blocked:
                trace.record(P, "try", f"{v} dilewati: bertetangga dengan {', '.join(blocked)} di slot {c + 1}",
                             vertex=v, color=c, blocked_by=blocked)
                continue
            coloring[v] = c
            members.append(v)
            trace.record(P, "assign", f"{v} (derajat {G.degree(v)}) → slot {c + 1}", vertex=v, color=c)
        c += 1
    return coloring


# --------------------------------------------------------------------------- #
# 3. DSatur — pilih simpul dengan saturation degree tertinggi
# --------------------------------------------------------------------------- #
def dsatur(G: nx.Graph, trace: Trace) -> dict:
    trace.record(P, "order", "DSatur: urutan ditentukan dinamis — pilih simpul dengan jumlah "
                             "warna berbeda di tetangganya (saturation) terbanyak.")
    coloring: dict = {}
    sat: dict = {v: set() for v in G.nodes}
    uncolored = set(G.nodes)
    while uncolored:
        v = max(uncolored, key=lambda x: (len(sat[x]),
                                          sum(1 for u in G[x] if u in uncolored),
                                          -_ord(G, x)))
        deg_u = sum(1 for u in G[v] if u in uncolored)
        trace.record(P, "pick", f"Ambil {v}: saturation={len(sat[v])}, derajat sisa={deg_u}",
                     vertex=v, data={"saturation": len(sat[v]), "degree_uncolored": deg_u})
        c = first_free_color(G, v, coloring, trace)
        coloring[v] = c
        uncolored.discard(v)
        for u in G[v]:
            sat[u].add(c)
        trace.record(P, "assign", f"{v} → slot {c + 1}", vertex=v, color=c)
    return coloring


# --------------------------------------------------------------------------- #
# 4. RLF (Recursive Largest First) — bangun satu kelas warna sampai penuh
# --------------------------------------------------------------------------- #
def rlf(G: nx.Graph, trace: Trace) -> dict:
    trace.record(P, "order", "RLF: isi satu slot sebanyak mungkin, lalu pindah ke slot berikutnya.")
    coloring: dict = {}
    U = set(G.nodes)
    c = 0
    while U:
        trace.record(P, "new_color", f"Buka slot {c + 1}.", color=c)
        v = max(U, key=lambda x: (sum(1 for u in G[x] if u in U), -_ord(G, x)))
        coloring[v] = c
        trace.record(P, "assign", f"{v} (derajat terbesar di sisa graf) → slot {c + 1}", vertex=v, color=c)
        X = {u for u in G[v] if u in U}            # tidak boleh masuk slot ini
        cand = U - X - {v}
        if X:
            trace.record(P, "exclude", f"Tetangga {v} dikeluarkan dari slot {c + 1}: {', '.join(sorted(X))}",
                         vertex=v, color=c, blocked_by=sorted(X))
        while cand:
            # pilih kandidat yang paling banyak bertetangga dengan X (agar X "terkunci" bersama)
            u = max(cand, key=lambda x: (sum(1 for w in G[x] if w in X),
                                         -sum(1 for w in G[x] if w in cand), -_ord(G, x)))
            coloring[u] = c
            cand.discard(u)
            nb = {w for w in G[u] if w in cand}
            cand -= nb
            X |= nb
            trace.record(P, "assign", f"{u} → slot {c + 1} (tetangga di himpunan terkunci: "
                                      f"{sum(1 for w in G[u] if w in X)})", vertex=u, color=c)
        U = {x for x in U if x not in coloring}
        c += 1
    return coloring


# --------------------------------------------------------------------------- #
# 5. Exact backtracking (branch & bound) — pembanding optimal untuk data kecil
# --------------------------------------------------------------------------- #
def exact_backtracking(G: nx.Graph, trace: Trace, time_limit: float = 5.0) -> dict:
    best = dsatur(G, Trace(limit=0))
    best_k = max(best.values(), default=-1) + 1
    trace.record(P, "bound", f"Batas atas awal dari DSatur: {best_k} slot.", data={"k": best_k})
    clique = max(nx.find_cliques(G), key=len, default=[])
    lb = len(clique)
    trace.record(P, "bound", f"Batas bawah (clique terbesar): {lb} slot → {', '.join(sorted(clique))}",
                 data={"lb": lb})
    deadline = time.perf_counter() + time_limit
    nodes = list(G.nodes)
    timed_out = False

    def search(coloring, k_used, sat):
        nonlocal best, best_k, timed_out
        if time.perf_counter() > deadline:
            timed_out = True
            return
        if len(coloring) == len(nodes):
            if k_used < best_k:
                best, best_k = dict(coloring), k_used
                trace.record(P, "bound", f"Solusi lebih baik ditemukan: {best_k} slot.", data={"k": best_k})
            return
        v = max((x for x in nodes if x not in coloring),
                key=lambda x: (len(sat[x]), G.degree(x)))
        for c in range(min(k_used + 1, best_k - 1)):
            if any(coloring.get(u) == c for u in G[v]):
                continue
            coloring[v] = c
            added = [u for u in G[v] if c not in sat[u]]
            for u in added:
                sat[u].add(c)
            search(coloring, max(k_used, c + 1), sat)
            for u in added:
                sat[u].discard(c)
            del coloring[v]
            if best_k <= lb or timed_out:
                return

    if best_k > lb:
        search({}, 0, {v: set() for v in nodes})
    optimal = (best_k == lb) or not timed_out
    trace.record(P, "bound", ("Terbukti optimal" if optimal else "Batas waktu habis, belum terbukti optimal")
                 + f": {best_k} slot.", data={"k": best_k, "optimal": optimal})
    for v in sorted(best, key=lambda x: best[x]):
        trace.record(P, "assign", f"{v} → slot {best[v] + 1}", vertex=v, color=best[v])
    return best


def _ord(G, x):
    """Indeks urutan simpul (untuk tie-break deterministik)."""
    if not hasattr(G, "_ord_cache"):
        G._ord_cache = {v: i for i, v in enumerate(G.nodes)}
    return G._ord_cache[x]


ALGORITHMS = {
    "greedy": ("Greedy Dasar (First Fit)", greedy_basic),
    "welsh_powell": ("Welsh–Powell", welsh_powell),
    "dsatur": ("DSatur", dsatur),
    "rlf": ("RLF (Recursive Largest First)", rlf),
    "exact": ("Exact Backtracking (pembanding)", exact_backtracking),
}
