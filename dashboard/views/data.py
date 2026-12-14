import json

import pandas as pd
import streamlit as st

from dashboard import state
from scheduler.core.generator import generate
from scheduler.core.loader import (courses_from_df, list_builtin, load_csv, load_json, rooms_from_df,
                                   validate_dataset)
from scheduler.core.models import Dataset

st.title("Data")
st.html("<p class='wf-lead'>Pilih sumber data. Tabel di bawah bisa diedit langsung.</p>")
state.init()

src = st.radio("Sumber data", ["Dataset bawaan", "Generate acak", "Upload CSV / JSON"], horizontal=True)

if src == "Dataset bawaan":
    files = list_builtin()
    if files:
        f = st.selectbox("Pilih dataset", files, format_func=lambda p: p.stem)
        if st.button("Muat dataset", type="primary"):
            state.set_dataset(load_json(f))
            st.success(f"Dataset {f.stem} dimuat.")
    else:
        st.warning("Folder data/ kosong.")

elif src == "Generate acak":
    c = st.columns(5)
    n_c = c[0].number_input("Mata kuliah", 5, 200, 30)
    n_l = c[1].number_input("Dosen", 2, 60, 10)
    n_g = c[2].number_input("Kelas/rombel", 1, 40, 8)
    n_r = c[3].number_input("Ruang", 1, 40, 5)
    seed = c[4].number_input("Seed", 0, 99999, 42)
    if st.button("Generate", type="primary"):
        state.set_dataset(generate(n_c, n_l, n_g, n_r, seed))
        st.success("Dataset acak dibuat.")

else:
    st.markdown("**CSV mata kuliah**: `code,name,lecturer,groups,students` (beberapa kelas dipisah `;`)  \n"
                "**CSV ruang**: `name,capacity`, atau satu file **JSON** hasil unduhan dari halaman ini.")
    j = st.file_uploader("Dataset JSON", type="json")
    c1, c2 = st.columns(2)
    fc = c1.file_uploader("CSV mata kuliah", type="csv")
    fr = c2.file_uploader("CSV ruang", type="csv")
    if st.button("Muat upload", type="primary"):
        try:
            if j:
                state.set_dataset(load_json(j.getvalue().decode("utf-8")))
                st.success("Data dimuat.")
            elif fc and fr:
                state.set_dataset(load_csv(fc.getvalue(), fr.getvalue(), name=fc.name.removesuffix(".csv")))
                st.success("Data dimuat.")
            else:
                st.error("Upload JSON, atau kedua CSV.")
        except Exception as e:  # noqa: BLE001
            st.error(f"Gagal membaca file: {e}")

if not state.require_dataset():
    st.stop()

ds = state.dataset()
st.divider()
st.subheader(f"Dataset aktif: {ds.name}")
st.caption("Tambah atau hapus baris, lalu tekan Terapkan perubahan untuk membangun ulang graf.")

with st.form("edit"):
    c1, c2 = st.columns([3, 1])
    cdf = pd.DataFrame([{**c.to_dict(), "groups": ";".join(c.groups)} for c in ds.courses])
    cdf = c1.data_editor(cdf, num_rows="dynamic", use_container_width=True, key="ed_courses", height=420,
                         column_config={"code": "Kode", "name": "Nama MK", "lecturer": "Dosen",
                                        "groups": "Kelas (pisah ;)",
                                        "students": st.column_config.NumberColumn("Mhs", min_value=1)})
    rdf = c2.data_editor(pd.DataFrame([r.to_dict() for r in ds.rooms]), num_rows="dynamic",
                         use_container_width=True, key="ed_rooms", height=420,
                         column_config={"name": "Ruang",
                                        "capacity": st.column_config.NumberColumn("Kapasitas", min_value=1)})
    c3, c4, c5, c6 = st.columns([2, 3, 1, 1])
    days = c3.text_input("Hari (pisah koma)", ", ".join(ds.days))
    periods = c4.text_input("Jam (pisah koma)", ", ".join(ds.periods))
    maxg = c5.number_input("Maks MK/kelas/hari", 1, 10, ds.max_per_day_per_group)
    late = c6.number_input("Jam sore (n terakhir)", 0, 5, ds.late_periods)
    if st.form_submit_button("Terapkan perubahan", type="primary"):
        try:
            new = Dataset(name=ds.name, courses=courses_from_df(cdf), rooms=rooms_from_df(rdf),
                          days=[d.strip() for d in days.split(",") if d.strip()],
                          periods=[p.strip() for p in periods.split(",") if p.strip()],
                          max_per_day_per_group=int(maxg), late_periods=int(late))
            state.set_dataset(new)
            st.rerun()
        except Exception as e:  # noqa: BLE001
            st.error(f"Data tidak valid: {e}")

issues = validate_dataset(ds)
if issues:
    st.error("**Masalah pada data:**\n\n" + "\n".join(f"- {i}" for i in issues))
else:
    st.success(f"Data valid: {len(ds.courses)} MK, {len(ds.rooms)} ruang, {len(ds.timeslots)} slot waktu.")

st.download_button("Unduh dataset (JSON)", json.dumps(ds.to_dict(), indent=2, ensure_ascii=False),
                   file_name=f"{ds.name}.json", mime="application/json",
                   icon=":material/download:")
