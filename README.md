# Penjadwalan Kuliah dengan Graph Coloring (Greedy)

Mata kuliah = **simpul**, bentrok (dosen sama / kelas sama) = **sisi**, slot waktu = **warna**.
Jadwal dibuat dengan algoritma pewarnaan graf greedy, lalu ruang dibagikan secara greedy *best-fit*,
dan seluruh proses bisa diputar ulang langkah demi langkah di dashboard Streamlit.

![Simulasi: graf konflik yang sedang diwarnai dan papan langkah](docs/screenshots/simulasi.png)

<details>
<summary>Screenshot halaman lain</summary>

**Beranda**
![Beranda](docs/screenshots/beranda.png)

**Graf konflik**
![Graf konflik](docs/screenshots/graf-konflik.png)

**Hasil jadwal**
![Hasil jadwal](docs/screenshots/hasil-jadwal.png)

**Perbandingan algoritma**
![Perbandingan algoritma](docs/screenshots/perbandingan.png)

</details>

Screenshot diambil dari dataset `contoh-prodi-if` (16 MK, 3 ruang, 15 slot).

## Menjalankan

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\make_datasets.py      # (opsional) buat ulang dataset contoh
.\.venv\Scripts\python.exe -m pytest -q                 # unit test
.\.venv\Scripts\streamlit.exe run dashboard\app.py      # dashboard
```

Dashboard terbuka di http://localhost:8501 (port bawaan Streamlit).

## Struktur

```
scheduler/
  core/        models.py, loader.py (JSON/CSV + validasi), generator.py, graph_builder.py
  algorithms/  base.py (Trace/Step), coloring.py (5 algoritma), room_assign.py,
               optimizer.py (Simulated Annealing), pipeline.py (alur lengkap + replay)
  evaluation/  validator.py (hard constraint), metrics.py (soft constraint & ringkasan)
dashboard/
  app.py       entry point: navigasi, ringkasan dataset di sidebar, memuat CSS
  state.py     state bersama antar halaman (st.session_state)
  viz.py       tema grafik Plotly, graf konflik, legenda slot, tabel jadwal
  views/       beranda, data, graf, simulasi, hasil, perbandingan
  static/      tokens.css (warna, font, jarak), base.css, app.css (gaya dashboard)
.streamlit/    config.toml (tema Streamlit, nilainya sama dengan tokens.css)
data/          dataset bawaan (JSON)
docs/          screenshots/ untuk README
tests/         pytest
```

## Dashboard

Halaman di sidebar mengikuti urutan kerja:

| Halaman | Isi |
|---|---|
| Beranda | alur 5 langkah, tombol ke Simulasi dan Data, ringkasan algoritma dan aturan jadwal |
| 1 Data | pilih dataset bawaan, generate acak, atau unggah CSV/JSON; tabel bisa diedit langsung; unduh JSON |
| 2 Graf konflik | angka ringkas graf (bentrok, slot minimal/maksimal), graf interaktif, daftar bentrok, grafik jumlah bentrok per MK |
| 3 Simulasi | jalankan algoritma lalu putar ulang langkahnya; papan langkah menampilkan fase, nomor langkah, aksi, dan pesan; log 10 langkah terakhir; jadwal sementara |
| 4 Hasil jadwal | status dan metrik, tabel jadwal hari × jam (filter per kelas/dosen/ruang), pemeriksaan aturan wajib, unduh CSV dan step trace |
| 5 Perbandingan | semua algoritma pada dataset aktif (tabel + grafik slot, penalti, waktu) dan eksperimen skala dengan dataset acak |

Kontrol simulasi: ke awal, mundur, Putar/Jeda, maju, ke akhir, *Fase berikutnya*, kecepatan, dan
slider langkah. Pada graf, warna simpul = slot waktu dan nomor slotnya tertulis di simpul (`s3`);
jika slot lebih dari 8, warna diulang dengan bentuk simpul berbeda.

### Tampilan

Tema minimalis bergaya papan jadwal: latar abu-abu terang, teks hampir hitam, font **Chivo Mono**,
garis tepi tegas tanpa sudut membulat. Biru hanya untuk tombol utama dan hal yang sedang aktif;
kuning untuk angka di papan langkah. Font dimuat dari Google Fonts, jadi tanpa internet tampilan
memakai font monospace bawaan.

Mengubah warna atau font: ubah `dashboard/static/tokens.css`, lalu samakan nilai hex di
`.streamlit/config.toml` dan `TOKENS` di `dashboard/viz.py` (Plotly tidak bisa membaca variabel CSS).
Perubahan `config.toml` baru terlihat setelah Streamlit dijalankan ulang.

## Alur

1. Input data → validasi
2. Bangun conflict graph
3. Pewarnaan graf (Greedy / Welsh–Powell / DSatur / RLF / Exact) → slot waktu
4. Greedy room assignment (best-fit), MK yang tidak dapat ruang dipindah ke slot lain yang aman
5. Validator hard constraint → metrik
6. (Opsional) Simulated Annealing untuk soft constraint
7. Dashboard: replay step trace, tabel jadwal, perbandingan algoritma

## Algoritma

| Algoritma | Ide | Kompleksitas |
|---|---|---|
| Greedy dasar | urutan input, slot terkecil yang bebas | O(V + E) |
| Welsh–Powell | urut derajat menurun, isi satu warna sampai habis | O(V²) |
| DSatur | pilih simpul dengan saturation degree terbesar | O(V²) |
| RLF | bangun kelas warna maksimal satu per satu | O(V³) |
| Exact backtracking | branch & bound, batas waktu 5 dtk (pembanding) | eksponensial |
| Simulated Annealing | perbaiki soft constraint, hard tetap terjaga | O(iterasi · V) |

## Step trace

Setiap algoritma memanggil `trace.record(...)`. Event `assign`, `room_assign`, `move` mengubah state;
event lain (`order`, `pick`, `try`, `new_color`, `exclude`, `room_fail`, `bound`) hanya penjelasan.
`pipeline.replay_states(trace)` menghasilkan state per langkah, yang diputar ulang di halaman **Simulasi**,
dan dapat diekspor sebagai JSON dari halaman **Hasil jadwal**. Di papan langkah, nama event ditampilkan
dalam bahasa Indonesia: `assign` = pasang, `try` = ditolak, `pick` = pilih, `order` = urutan,
`new_color` = slot baru, `room_assign` = ruang, `room_fail` = gagal, `move` = pindah, `exclude` = lewati,
`bound` = batas, `done` = selesai.

## Format CSV

- Mata kuliah: `code,name,lecturer,groups,students`. Jika ada beberapa kelas, pisahkan dengan `;` (mis. `IF-1A;IF-1B`).
- Ruang: `name,capacity`
