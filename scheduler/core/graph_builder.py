"""Membangun conflict graph: simpul = mata kuliah, sisi = bentrok."""
from __future__ import annotations

from itertools import combinations

import networkx as nx

from .models import Dataset


def build_conflict_graph(ds: Dataset) -> nx.Graph:
    G = nx.Graph()
    for c in ds.courses:
        G.add_node(c.code, name=c.name, lecturer=c.lecturer, groups=c.groups, students=c.students)
    for a, b in combinations(ds.courses, 2):
        reasons = []
        if a.lecturer == b.lecturer:
            reasons.append(f"dosen sama ({a.lecturer})")
        shared = sorted(set(a.groups) & set(b.groups))
        if shared:
            reasons.append(f"kelas sama ({', '.join(shared)})")
        if reasons:
            G.add_edge(a.code, b.code, reasons=reasons)
    return G


def graph_summary(G: nx.Graph) -> dict:
    n = G.number_of_nodes()
    degs = [d for _, d in G.degree()]
    clique = max((len(c) for c in nx.find_cliques(G)), default=0) if n else 0
    return {
        "simpul": n,
        "sisi": G.number_of_edges(),
        "densitas": round(nx.density(G), 3) if n > 1 else 0.0,
        "derajat_maks": max(degs, default=0),
        "derajat_rata2": round(sum(degs) / n, 2) if n else 0,
        # batas bawah jumlah slot: ukuran clique terbesar
        "clique_maks (batas bawah slot)": clique,
        # batas atas Brooks/greedy: Δ + 1
        "batas_atas_greedy (Δ+1)": max(degs, default=0) + 1,
    }
