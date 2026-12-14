"""Entry point dashboard: `streamlit run dashboard/app.py`."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

st.set_page_config(page_title="Penjadwalan Kuliah", page_icon=":material/calendar_month:", layout="wide")

from dashboard import state, viz  # noqa: E402

st.html(f"<style>{viz.css()}</style>")
state.init()

V = ROOT / "dashboard" / "views"
pg = st.navigation({
    "": [st.Page(V / "beranda.py", title="Beranda", default=True)],
    "Langkah": [
        st.Page(V / "data.py", title="1  Data"),
        st.Page(V / "graf.py", title="2  Graf konflik"),
        st.Page(V / "simulasi.py", title="3  Simulasi"),
        st.Page(V / "hasil.py", title="4  Hasil jadwal"),
        st.Page(V / "perbandingan.py", title="5  Perbandingan"),
    ],
})

summary = st.sidebar.empty()


def draw_summary() -> None:
    """Diisi sesudah halaman jalan, supaya dataset & jumlah hasil yang baru diubah halaman ikut tampil."""
    if "dataset" not in st.session_state:
        return
    ds = state.dataset()
    rows = [("Mata kuliah", len(ds.courses)), ("Ruang", len(ds.rooms)), ("Slot waktu", len(ds.timeslots))]
    if state.results():
        rows.append(("Hasil tersimpan", len(state.results())))
    with summary.container():
        st.markdown(f"**{ds.name}**")
        st.html(viz.facts(rows))


try:
    pg.run()
finally:  # juga saat halaman memanggil st.stop()
    draw_summary()
