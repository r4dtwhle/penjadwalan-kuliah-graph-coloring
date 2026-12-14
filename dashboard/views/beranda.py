import streamlit as st

from dashboard import state

st.title("Penjadwalan kuliah dengan pewarnaan graf")
st.html("<p class='wf-lead'>Mata kuliah jadi simpul, bentrok jadi sisi, slot waktu jadi warna. "
        "Algoritma greedy mewarnai simpul satu per satu, lalu membagikan ruang.</p>")

st.html("""
<div class="wf-route">
  <div><b>1</b><strong>Data</strong><span>Pilih dataset bawaan, buat acak, atau unggah CSV.</span></div>
  <div><b>2</b><strong>Graf konflik</strong><span>Lihat mata kuliah mana saja yang bentrok.</span></div>
  <div><b>3</b><strong>Simulasi</strong><span>Putar algoritma langkah demi langkah.</span></div>
  <div><b>4</b><strong>Hasil jadwal</strong><span>Cek tabel jadwal dan unduh CSV.</span></div>
  <div><b>5</b><strong>Perbandingan</strong><span>Adu semua algoritma pada data yang sama.</span></div>
</div>
""")

b1, b2, _ = st.columns([1, 1, 3])
b1.page_link("views/simulasi.py", label="Mulai simulasi", icon=":material/play_arrow:")
b2.page_link("views/data.py", label="Ganti data", icon=":material/table:")

st.divider()
c1, c2 = st.columns(2, gap="large")
with c1:
    st.subheader("Algoritma")
    st.markdown("""
| Algoritma | Simpul berikutnya dipilih dari |
|---|---|
| Greedy dasar | urutan input (pembanding) |
| Welsh–Powell | derajat terbesar, isi satu slot sampai penuh |
| DSatur | simpul yang paling terdesak (*saturation degree*) |
| RLF | satu slot dibangun maksimal sekaligus |
| Exact backtracking | pencarian optimal, untuk data kecil |
| + Simulated Annealing | perbaikan soft constraint setelahnya |
""")
with c2:
    st.subheader("Aturan jadwal")
    st.markdown("""
**Wajib dipenuhi**
- Satu dosen tidak mengajar dua MK di slot yang sama
- Satu kelas tidak punya dua MK di slot yang sama
- Satu ruang untuk satu MK per slot, kapasitas cukup
- Slot yang dipakai tidak melebihi slot tersedia

**Diusahakan**
- Hindari jam terakhir
- Batas MK per kelas per hari
- Maksimal 2 MK per dosen per hari
""")

if state.require_dataset():
    ds = state.dataset()
    st.caption(f"Dataset aktif: {ds.name}, {len(ds.courses)} MK, {len(ds.rooms)} ruang, "
               f"{len(ds.days)} hari × {len(ds.periods)} jam = {len(ds.timeslots)} slot.")
