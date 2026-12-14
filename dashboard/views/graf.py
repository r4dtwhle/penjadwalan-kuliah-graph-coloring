import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard import state, viz
from scheduler.core.graph_builder import graph_summary

st.title("Graf konflik")
st.html("<p class='wf-lead'>Dua mata kuliah terhubung bila dosennya sama atau kelasnya sama. Simpul yang lebih besar punya lebih banyak bentrok.</p>")
if not state.require_dataset():
    st.stop()

ds, G = state.dataset(), state.graph()
s = graph_summary(G)
LABEL = {"simpul": "Mata kuliah", "sisi": "Bentrok", "densitas": "Densitas", "derajat_maks": "Bentrok maks",
         "derajat_rata2": "Bentrok rata-rata", "clique_maks (batas bawah slot)": "Slot minimal",
         "batas_atas_greedy (Δ+1)": "Slot maksimal"}
HELP = {"clique_maks (batas bawah slot)": "Clique terbesar: batas bawah jumlah slot",
        "batas_atas_greedy (Δ+1)": "Derajat maksimum + 1: batas atas hasil greedy"}
cols = st.columns(len(s))
for col, (k, v) in zip(cols, s.items()):
    col.metric(LABEL.get(k, k.replace("_", " ")), v, help=HELP.get(k))

st.caption("Arahkan kursor ke simpul untuk detailnya.")
c1, c2 = st.columns([3, 2], gap="large")
with c1:
    focus = st.selectbox("Sorot mata kuliah", ["(tidak ada)"] + sorted(G.nodes))
    f = None if focus == "(tidak ada)" else focus
    st.plotly_chart(viz.graph_figure(G, state.layout(), focus=f, blocked=list(G[f]) if f else None, ds=ds),
                    use_container_width=True)
with c2:
    st.subheader("Daftar bentrok")
    rows = [{"MK 1": u, "MK 2": v, "Alasan": "; ".join(d["reasons"])} for u, v, d in G.edges(data=True)]
    df = pd.DataFrame(rows)
    if f is not None and not df.empty:
        df = df[(df["MK 1"] == f) | (df["MK 2"] == f)]
    st.dataframe(df, use_container_width=True, height=300, hide_index=True)
    deg = pd.DataFrame({"MK": list(G.nodes), "Derajat": [G.degree(v) for v in G.nodes]}) \
        .sort_values("Derajat", ascending=False)
    st.plotly_chart(px.bar(deg, x="MK", y="Derajat", title="Jumlah bentrok per MK (urutan Welsh–Powell)",
                           height=260, color_discrete_sequence=[viz.TOKENS["ink"]]).update_layout(margin=dict(l=0, r=0, t=40, b=0), bargap=0.25),
                    use_container_width=True)
