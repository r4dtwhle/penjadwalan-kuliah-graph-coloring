"""Komponen visual: tema, graf konflik (Plotly) & tabel jadwal (HTML)."""
from __future__ import annotations

import html
from pathlib import Path

import networkx as nx
import plotly.graph_objects as go
import plotly.io as pio

from scheduler.core.models import Dataset

STATIC = Path(__file__).resolve().parent / "static"

# Salinan hex dari token di static/tokens.css (Plotly tidak bisa membaca CSS variable).
TOKENS = {
    "paper": "#edf0f4", "paper2": "#dde2e7", "paper3": "#fbfeff",
    "ink": "#0a0d13", "muted": "#565b64", "rule": "#b9bec5",
    "accent": "#2055e1", "amber": "#f4b522", "error": "#be2323",
}
FONT = "Chivo Mono, ui-monospace, monospace"
# Urutan kategorikal tetap (lolos validator dataviz pada latar paper3).
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
# Lebih dari 8 slot: warna diulang dengan bentuk simpul berbeda (encoding gabungan warna × bentuk),
# dan nomor slot selalu tertulis di simpul.
SHAPES = ["circle", "square", "diamond", "triangle-up"]
UNCOLORED = TOKENS["paper2"]

pio.templates["wayfind"] = go.layout.Template(layout=dict(
    font=dict(family=FONT, color=TOKENS["ink"], size=12),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=TOKENS["paper3"],
    colorway=SERIES,
    title=dict(font=dict(size=13, color=TOKENS["ink"]), x=0, xanchor="left"),
    xaxis=dict(gridcolor=TOKENS["paper2"], linecolor=TOKENS["ink"], zeroline=False,
               tickfont=dict(color=TOKENS["muted"]), title=dict(font=dict(color=TOKENS["muted"]))),
    yaxis=dict(gridcolor=TOKENS["paper2"], linecolor=TOKENS["ink"], zeroline=False,
               tickfont=dict(color=TOKENS["muted"]), title=dict(font=dict(color=TOKENS["muted"]))),
    legend=dict(orientation="h", y=-0.2, font=dict(color=TOKENS["muted"])),
    hoverlabel=dict(bgcolor=TOKENS["ink"], font=dict(family=FONT, color=TOKENS["paper"]), bordercolor=TOKENS["ink"]),
    margin=dict(l=8, r=8, t=40, b=8),
))
pio.templates.default = "wayfind"


def css() -> str:
    """Isi <style> untuk seluruh dashboard: token, dasar, lalu lapisan Streamlit."""
    return "".join((STATIC / f).read_text(encoding="utf-8") for f in ("app.css", "tokens.css", "base.css"))


def slot_color(c: int | None) -> str:
    return UNCOLORED if c is None else SERIES[c % len(SERIES)]


def slot_shape(c: int | None) -> str:
    return "circle" if c is None else SHAPES[(c // len(SERIES)) % len(SHAPES)]


def graph_figure(G: nx.Graph, pos: dict, coloring: dict | None = None, focus: str | None = None,
                 blocked: list[str] | None = None, height: int = 560, ds: Dataset | None = None) -> go.Figure:
    coloring = coloring or {}
    blocked = set(blocked or [])
    fig = go.Figure()

    ex, ey, hx, hy = [], [], [], []
    for u, v in G.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        hot = focus is not None and ((u == focus and v in blocked) or (v == focus and u in blocked))
        (hx if hot else ex).extend([x0, x1, None])
        (hy if hot else ey).extend([y0, y1, None])
    fig.add_trace(go.Scatter(x=ex, y=ey, mode="lines", line=dict(width=1, color=TOKENS["rule"]),
                             hoverinfo="skip", showlegend=False))
    if hx:
        fig.add_trace(go.Scatter(x=hx, y=hy, mode="lines", line=dict(width=2.5, color=TOKENS["accent"]),
                                 hoverinfo="skip", showlegend=False))

    nodes = list(G.nodes)
    hover, text = [], []
    for v in nodes:
        d = G.nodes[v]
        slot = coloring.get(v)
        slot_txt = "belum" if slot is None else (
            f"{slot + 1} ({ds.timeslots[slot].label})" if ds and slot < len(ds.timeslots) else f"{slot + 1}")
        hover.append(f"<b>{v}</b> {html.escape(d.get('name', ''))}<br>Dosen: {html.escape(d.get('lecturer', ''))}"
                     f"<br>Kelas: {', '.join(d.get('groups', []))}<br>Mahasiswa: {d.get('students', '')}"
                     f"<br>Bentrok: {G.degree(v)}<br>Slot: {slot_txt}")
        text.append(v if slot is None else f"{v}<br>s{slot + 1}")
    fig.add_trace(go.Scatter(
        x=[pos[v][0] for v in nodes], y=[pos[v][1] for v in nodes], mode="markers+text",
        text=text, textposition="middle center", textfont=dict(size=9, color=TOKENS["ink"]),
        marker=dict(size=[30 + 1.6 * G.degree(v) for v in nodes],
                    color=[slot_color(coloring.get(v)) for v in nodes],
                    symbol=[slot_shape(coloring.get(v)) for v in nodes],
                    line=dict(width=[4 if v == focus else (2.5 if v in blocked else 1) for v in nodes],
                              color=[TOKENS["ink"] if v == focus else (TOKENS["accent"] if v in blocked
                                                                         else TOKENS["ink"]) for v in nodes])),
        hovertext=hover, hoverinfo="text", showlegend=False))
    fig.update_layout(height=height, margin=dict(l=4, r=4, t=4, b=4),
                      xaxis=dict(visible=False), yaxis=dict(visible=False, scaleanchor="x"), dragmode="pan")
    return fig


def slot_legend(n: int, ds: Dataset | None = None) -> str:
    items = []
    for c in range(n):
        lab = f"Slot {c + 1}"
        warn = False
        if ds and c < len(ds.timeslots):
            lab += f" {ds.timeslots[c].label}"
        elif ds:
            lab += " di luar slot tersedia"
            warn = True
        shape = slot_shape(c)
        cls = "is-round" if shape == "circle" else ""
        items.append(f"<span{' class=is-warn' if warn else ''}><i class='{cls}' "
                     f"style='background:var(--series-{c % len(SERIES) + 1})'></i>{html.escape(lab)}</span>")
    return f"<div class='wf-legend'>{''.join(items)}</div>"


def facts(rows: list[tuple[str, object]]) -> str:
    return "<dl class='wf-facts'>" + "".join(
        f"<dt>{html.escape(str(k))}</dt><dd>{html.escape(str(v))}</dd>" for k, v in rows) + "</dl>"


def timetable_html(ds: Dataset, coloring: dict, rooms: dict, flt=None, highlight: str | None = None) -> str:
    """Tabel jam × hari. `flt(course) -> bool` untuk filter."""
    cells, overflow = {}, []
    for c in ds.courses:
        if c.code not in coloring or (flt and not flt(c)):
            continue
        s = coloring[c.code]
        if s >= len(ds.timeslots):
            overflow.append(c)
            continue
        ts = ds.timeslots[s]
        cells.setdefault((ts.period, ts.day), []).append(c)

    def chip(c):
        room = rooms.get(c.code) or "tanpa ruang"
        cls = "wf-chip is-focus" if c.code == highlight else "wf-chip"
        return (f"<div class='{cls}'><b>{c.code}</b><b class='wf-room'>{html.escape(room)}</b>"
                f"<span title='{html.escape(c.name)}'>{html.escape(c.name)}</span>"
                f"<span>{html.escape(c.lecturer)}, {', '.join(c.groups)}</span></div>")

    out = ["<table class='wf-tt'><thead><tr><th>Jam</th>"
           + "".join(f"<th>{html.escape(d)}</th>" for d in ds.days) + "</tr></thead><tbody>"]
    for p in ds.periods:
        out.append(f"<tr><td class='wf-tt-time'>{html.escape(p)}</td>")
        for d in ds.days:
            out.append("<td>" + "".join(chip(c) for c in sorted(cells.get((p, d), []), key=lambda x: x.code))
                       + "</td>")
        out.append("</tr>")
    out.append("</tbody></table>")
    if overflow:
        out.append("<p class='wf-overflow'>Tidak muat di slot tersedia: "
                   + ", ".join(f"{c.code} (slot {coloring[c.code] + 1})" for c in overflow) + "</p>")
    return "".join(out)
