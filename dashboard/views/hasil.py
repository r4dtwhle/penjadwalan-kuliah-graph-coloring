import json

import pandas as pd
import streamlit as st

from dashboard import state, viz

st.title("Hasil jadwal")
if not state.require_dataset():
    st.stop()

ds, G = state.dataset(), state.graph()
if not state.results():
    st.info("Belum ada hasil. Jalankan algoritma di Simulasi atau Perbandingan, lalu kembali ke sini.")
    st.stop()

keys = list(state.results())
default = keys.index(st.session_state.get("sim_key")) if st.session_state.get("sim_key") in keys else 0
key = st.selectbox("Hasil algoritma", keys, index=default, format_func=state.result_label)
res = state.results()[key]
m = res.metrics

c = st.columns(6)
c[0].metric("Status", "Valid" if m["valid"] else "Tidak valid")
c[1].metric("Slot dipakai", f"{m['slot_dipakai']} / {m['slot_tersedia']}")
c[2].metric("Pelanggaran hard", m["pelanggaran_hard"])
c[3].metric("Penalti soft", m["penalti_soft"])
c[4].metric("Utilisasi ruang", f"{m['utilisasi_ruang_%']}%")
c[5].metric("Waktu", f"{m['runtime_ms']} ms")
with st.expander("Rincian penalti dan waktu"):
    st.html(viz.facts([(f"Penalti {k.replace('_', ' ')}", v) for k, v in res.soft.items() if k != "total"]
                      + [(f"Waktu {k}", f"{v} ms") for k, v in res.runtime_ms.items()]))

# ---------------- filter ----------------
f1, f2 = st.columns([1, 3])
by = f1.selectbox("Tampilkan per", ["Semua", "Kelas", "Dosen", "Ruang"])
flt = None
if by == "Kelas":
    v = f2.selectbox("Kelas", sorted({g for c_ in ds.courses for g in c_.groups}))
    flt = lambda c_: v in c_.groups  # noqa: E731
elif by == "Dosen":
    v = f2.selectbox("Dosen", sorted({c_.lecturer for c_ in ds.courses}))
    flt = lambda c_: c_.lecturer == v  # noqa: E731
elif by == "Ruang":
    v = f2.selectbox("Ruang", [r.name for r in ds.rooms])
    flt = lambda c_: res.rooms.get(c_.code) == v  # noqa: E731

st.html(viz.timetable_html(ds, res.coloring, res.rooms, flt))

# ---------------- pelanggaran ----------------
st.subheader("Pemeriksaan aturan wajib")
if res.violations:
    st.dataframe(pd.DataFrame(res.violations), use_container_width=True, hide_index=True)
else:
    st.success("Tidak ada bentrok dosen/kelas, tidak ada ruang ganda, kapasitas cukup, semua di slot tersedia.")

# ---------------- ekspor ----------------
rows = []
for c_ in ds.courses:
    s = res.coloring.get(c_.code)
    ts = ds.timeslots[s] if s is not None and s < len(ds.timeslots) else None
    rows.append({"kode": c_.code, "nama": c_.name, "dosen": c_.lecturer, "kelas": ";".join(c_.groups),
                 "mhs": c_.students, "slot": (s + 1) if s is not None else None,
                 "hari": ts.day if ts else "-", "jam": ts.period if ts else "-",
                 "ruang": res.rooms.get(c_.code)})
df = pd.DataFrame(rows).sort_values(["slot", "kode"])
with st.expander("Tabel jadwal (list)"):
    st.dataframe(df, use_container_width=True, hide_index=True)
e1, e2, _ = st.columns([1, 1, 2])
e1.download_button("Unduh jadwal (CSV)", df.to_csv(index=False), icon=":material/download:", file_name=f"jadwal_{key}.csv",
                   mime="text/csv")
e2.download_button("Unduh step trace (JSON)", icon=":material/download:", data=
                   json.dumps({"algo": key, "metrics": m, "steps": res.trace.to_list()}, indent=1,
                              ensure_ascii=False),
                   file_name=f"trace_{key}.json", mime="application/json")
