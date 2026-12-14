import html
import time

import streamlit as st

from dashboard import state, viz
from scheduler.algorithms.coloring import ALGORITHMS
from scheduler.algorithms.pipeline import replay_states

st.title("Simulasi")
st.html("<p class='wf-lead'>Pilih algoritma, jalankan, lalu putar ulang setiap langkahnya.</p>")
if not state.require_dataset():
    st.stop()

ds, G = state.dataset(), state.graph()
ss = st.session_state

# ---------------- pilih & jalankan algoritma ----------------
c1, c2, c3, c4 = st.columns([3, 1.6, 1.2, 1], vertical_alignment="bottom")
algo = c1.selectbox("Algoritma", list(ALGORITHMS), format_func=lambda k: ALGORITHMS[k][0])
opt = c2.toggle("Simulated Annealing", help="Optimasi soft constraint setelah greedy")
sa_it = c3.number_input("Iterasi SA", 500, 50000, 3000, step=500, disabled=not opt)
if algo == "exact" and len(G) > 40:
    st.warning("Exact backtracking bisa lama untuk graf besar (dibatasi 5 detik).")
if c4.button("Jalankan", type="primary", use_container_width=True):
    state.run_algo(algo, opt, sa_it)
    ss.sim_key = state.result_key(algo, opt)
    ss.sim_step = 0
    ss.playing = False

key = ss.get("sim_key")
if key not in state.results():
    st.info("Belum ada yang diputar. Pilih algoritma lalu tekan Jalankan: setiap langkahnya direkam dan "
            "bisa diputar ulang di sini.")
    st.stop()

res = state.results()[key]
steps = res.trace.steps
if ss.get("_states_key") != (key, id(res)):
    ss._states = replay_states(res.trace)
    ss._states_key = (key, id(res))
states = ss._states
N = len(steps)
if "_next_step" in ss:          # dipasang oleh autoplay sebelum widget slider dibuat
    ss.sim_step = ss.pop("_next_step")
ss.sim_step = min(ss.get("sim_step", 0), N)


# ---------------- kontrol replay ----------------
def go(delta=None, to=None):
    ss.sim_step = max(0, min(N, to if to is not None else ss.sim_step + delta))
    if to is not None or delta < 0:
        ss.playing = False


def next_phase():
    cur = steps[ss.sim_step - 1].phase if ss.sim_step else steps[0].phase
    i = ss.sim_step
    while i < N and steps[i].phase == cur:
        i += 1
    go(to=i)


def toggle():
    if ss.sim_step >= N:
        ss.sim_step = 0
    ss.playing = not ss.playing


st.divider()
b = st.columns([0.7, 0.7, 1.3, 0.7, 0.7, 1.5, 2.4], vertical_alignment="center")
b[0].button("", icon=":material/first_page:", on_click=go, kwargs={"to": 0}, use_container_width=True,
            help="Ke awal")
b[1].button("", icon=":material/chevron_left:", on_click=go, kwargs={"delta": -1}, use_container_width=True,
            help="Mundur satu langkah")
b[2].button("Jeda" if ss.playing else "Putar", icon=":material/pause:" if ss.playing else ":material/play_arrow:",
            on_click=toggle, use_container_width=True, type="primary")
b[3].button("", icon=":material/chevron_right:", on_click=go, kwargs={"delta": 1}, use_container_width=True,
            help="Maju satu langkah")
b[4].button("", icon=":material/last_page:", on_click=go, kwargs={"to": N}, use_container_width=True,
            help="Ke akhir")
b[5].button("Fase berikutnya", on_click=next_phase, use_container_width=True)
speed = b[6].select_slider("Kecepatan", ["0.25x", "0.5x", "1x", "2x", "4x", "10x"], value="2x",
                           label_visibility="collapsed")
st.slider("Langkah", 0, max(N, 1), key="sim_step", label_visibility="collapsed", disabled=N == 0)

i = ss.sim_step
coloring, rooms = states[i]
cur = steps[i - 1] if i > 0 else None

# ---------------- papan langkah ----------------
PHASE = {"coloring": "Pewarnaan slot waktu", "room": "Penempatan ruang", "optimize": "Simulated Annealing"}
ACTION = {"assign": "pasang", "try": "ditolak", "pick": "pilih", "order": "urutan", "new_color": "slot baru",
          "room_assign": "ruang", "room_fail": "gagal", "move": "pindah", "exclude": "lewati",
          "bound": "batas", "done": "selesai"}
GOOD, BAD = {"assign", "room_assign", "move", "done"}, {"try", "room_fail", "exclude"}

left, right = st.columns([3, 2], gap="large")
with left:
    fig = viz.graph_figure(G, state.layout(), coloring, focus=cur.vertex if cur else None,
                           blocked=cur.blocked_by if cur else None, ds=ds, height=540)
    st.plotly_chart(fig, use_container_width=True, key="simgraph")
    n_used = (max(coloring.values()) + 1) if coloring else 0
    st.html(viz.slot_legend(n_used, ds))

with right:
    if cur:
        tag_cls = "is-ok" if cur.action in GOOD else ("is-bad" if cur.action in BAD else "")
        order = ""
        if cur.action == "order" and cur.data.get("order"):
            o = cur.data["order"]
            order = (f"<div class='wf-order'>Urutan: {html.escape(', '.join(o[:40]))}"
                     f"{' dan seterusnya' if len(o) > 40 else ''}</div>")
        board = (f"<div class='wf-plate-head'><span class='wf-phase'>{PHASE.get(cur.phase, cur.phase)}</span>"
                 f"<span class='wf-tag {tag_cls}'>{ACTION.get(cur.action, cur.action)}</span></div>"
                 f"<div class='wf-fig'>{i}<small> / {N}</small></div>"
                 f"<div class='wf-msg'>{html.escape(cur.message)}</div>{order}")
    else:
        board = (f"<div class='wf-plate-head'><span class='wf-phase'>Kondisi awal</span></div>"
                 f"<div class='wf-fig'>0<small> / {N}</small></div>"
                 "<div class='wf-msg'>Semua simpul belum diwarnai. Tekan Putar atau maju satu langkah.</div>")
    st.html(f"<div class='wf-plate'>{board}</div>")

    m = st.columns(2)
    m[0].metric("MK terjadwal", f"{len(coloring)} / {len(G)}")
    m[1].metric("Slot dipakai", len(set(coloring.values())))

    lo = max(0, i - 10)
    rows = "".join(
        f"<tr class='{'is-current' if s.step == i else ''}'><td class='num'>{s.step}</td>"
        f"<td class='act'>{ACTION.get(s.action, s.action)}</td><td>{html.escape(s.message)}</td></tr>"
        for s in reversed(steps[lo:i]))
    st.html("<table class='wf-log'><thead><tr><th></th><th>Aksi</th><th>Langkah terakhir</th></tr></thead>"
            f"<tbody>{rows or '<tr><td></td><td></td><td>Belum ada langkah.</td></tr>'}</tbody></table>")

with st.expander("Jadwal sementara pada langkah ini"):
    st.html(viz.timetable_html(ds, coloring, rooms, highlight=cur.vertex if cur else None))

if i == N and N:
    m = res.metrics
    st.success(f"Selesai. Slot dipakai {m['slot_dipakai']} dari {m['slot_tersedia']}, "
               f"pelanggaran hard {m['pelanggaran_hard']}, penalti soft {m['penalti_soft']}. "
               "Detailnya ada di Hasil jadwal.")

# ---------------- autoplay ----------------
if ss.playing:
    if ss.sim_step >= N:
        ss.playing = False
    else:
        mult = float(speed.removesuffix("x"))
        time.sleep(0.6 / mult)
        ss._next_step = ss.sim_step + 1
        st.rerun()
