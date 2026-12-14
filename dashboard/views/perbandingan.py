import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st

from dashboard import state, viz
from scheduler.algorithms.coloring import ALGORITHMS
from scheduler.algorithms.pipeline import run
from scheduler.core.generator import generate
from scheduler.core.graph_builder import build_conflict_graph, graph_summary

st.title("Perbandingan algoritma")
if not state.require_dataset():
    st.stop()

ds, G = state.dataset(), state.graph()
tab1, tab2 = st.tabs(["Dataset aktif", "Eksperimen skala (dataset acak)"])

with tab1:
    c1, c2, c3 = st.columns([4, 1.6, 1], vertical_alignment="bottom")
    default = [k for k in ALGORITHMS if k != "exact" or len(G) <= 40]
    algos = c1.multiselect("Algoritma", list(ALGORITHMS), default=default,
                           format_func=lambda k: ALGORITHMS[k][0])
    opt = c2.toggle("Juga dengan SA", value=True)
    if c3.button("Jalankan semua", type="primary", use_container_width=True):
        with st.spinner("Menjalankan…"):
            for a in algos:
                state.run_algo(a, False)
                if opt:
                    state.run_algo(a, True)

    if state.results():
        lb = graph_summary(G)["clique_maks (batas bawah slot)"]
        rows = []
        for k, r in state.results().items():
            m = r.metrics
            rows.append({"Algoritma": state.result_label(k), "Slot (pewarnaan)": m["slot_pewarnaan"],
                         "Slot akhir": m["slot_dipakai"], "Valid": "ya" if m["valid"] else "tidak",
                         "Pelanggaran hard": m["pelanggaran_hard"], "Penalti soft": m["penalti_soft"],
                         "Utilisasi ruang %": m["utilisasi_ruang_%"], "Waktu (ms)": m["runtime_ms"],
                         "Langkah": m["langkah"]})
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.caption(f"Batas bawah (clique terbesar): {lb} slot. Slot tersedia: {len(ds.timeslots)}. "
                   "Slot pewarnaan adalah hasil murni pewarnaan graf; slot akhir sesudah penyesuaian ruang dan optimasi.")
        ink = viz.TOKENS["ink"]
        cols = [("Slot (pewarnaan)", "Jumlah slot, makin kecil makin baik"), ("Penalti soft", "Penalti soft"),
                ("Waktu (ms)", "Waktu (ms)")]
        fig = make_subplots(rows=1, cols=3, shared_yaxes=True, horizontal_spacing=0.04,
                            subplot_titles=[t_ for _, t_ in cols])
        for j, (col, _) in enumerate(cols, start=1):
            fig.add_trace(go.Bar(x=df[col], y=df["Algoritma"], orientation="h", marker_color=ink,
                                 hovertemplate="%{y}: %{x}<extra></extra>"), row=1, col=j)
        fig.add_vline(x=lb, line_dash="dash", line_color=viz.TOKENS["accent"], row=1, col=1,
                      annotation_text=f"batas bawah {lb}", annotation_font_color=viz.TOKENS["accent"])
        fig.update_yaxes(autorange="reversed")
        fig.update_xaxes(rangemode="tozero")
        fig.update_layout(showlegend=False, height=60 + 34 * len(df), bargap=0.35, margin=dict(l=8, r=8, t=40, b=8))
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Belum ada hasil. Pilih algoritma lalu tekan Jalankan semua.")

with tab2:
    st.markdown("Uji bagaimana jumlah slot & waktu tiap algoritma berubah ketika jumlah mata kuliah bertambah. "
                "Rasio dosen/kelas/ruang mengikuti jumlah MK.")
    c = st.columns(4)
    sizes_txt = c[0].text_input("Jumlah MK", "20, 40, 60, 80, 100")
    reps = c[1].number_input("Ulangan per ukuran (seed)", 1, 20, 3)
    algos2 = c[2].multiselect("Algoritma ", [k for k in ALGORITHMS if k != "exact"],
                              default=[k for k in ALGORITHMS if k != "exact"],
                              format_func=lambda k: ALGORITHMS[k][0])
    if c[3].button("Jalankan eksperimen", type="primary"):
        sizes = [int(x) for x in sizes_txt.split(",") if x.strip().isdigit()]
        rows = []
        bar = st.progress(0.0)
        total = len(sizes) * reps
        done = 0
        for n in sizes:
            for s in range(reps):
                d = generate(n, max(3, n // 3), max(2, n // 4), max(2, n // 5), seed=s)
                g = build_conflict_graph(d)
                for a in algos2:
                    r = run(d, g, a, trace_limit=0)
                    rows.append({"MK": n, "seed": s, "Algoritma": ALGORITHMS[a][0],
                                 "Slot": r.metrics["slot_pewarnaan"], "Waktu (ms)": r.runtime_ms["coloring"]})
                done += 1
                bar.progress(done / total)
        st.session_state.exp_df = pd.DataFrame(rows)
    if "exp_df" in st.session_state:
        agg = st.session_state.exp_df.groupby(["MK", "Algoritma"], as_index=False).mean(numeric_only=True)
        e1, e2 = st.columns(2)
        e1.plotly_chart(px.line(agg, x="MK", y="Slot", color="Algoritma", markers=True,
                                title="Rata-rata jumlah slot vs jumlah MK"), use_container_width=True)
        e2.plotly_chart(px.line(agg, x="MK", y="Waktu (ms)", color="Algoritma", markers=True,
                                title="Rata-rata waktu pewarnaan (ms)"), use_container_width=True)
        st.dataframe(agg.round(2), use_container_width=True, hide_index=True)
        st.download_button("Unduh hasil eksperimen (CSV)", st.session_state.exp_df.to_csv(index=False), icon=":material/download:",
                           file_name="eksperimen.csv", mime="text/csv")
