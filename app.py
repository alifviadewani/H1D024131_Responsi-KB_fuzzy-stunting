import numpy as np
import streamlit as st

st.set_page_config(page_title="Fuzzy – Risiko Stunting", page_icon="🔵", layout="centered")

st.markdown("""
<style>
    .stApp { background: #0b1120; color: #e2e8f0; }
    .title-badge {
        display: inline-block; background: rgba(13,148,136,.15);
        border: 1px solid rgba(13,148,136,.35); border-radius: 99px;
        padding: 4px 14px; font-size: 12px; font-weight: 700;
        letter-spacing: .1em; text-transform: uppercase; color: #2dd4bf;
        margin-bottom: 8px;
    }
    .result-box {
        padding: 18px 22px; border-radius: 14px; margin: 12px 0;
        font-size: 18px; font-weight: 700; text-align: center;
        border: 1px solid rgba(255,255,255,.1);
    }
    .score-info { text-align: center; color: #64748b; font-size: 14px; margin-bottom: 12px; }
    .rec-item { padding: 8px 0; border-bottom: 1px solid #1f3060; font-size: 14px; color: #e2e8f0; }
    .rule-row { font-size: 13px; padding: 5px 0; border-bottom: 1px solid #1a2540; }
    .fired   { color: #2dd4bf; font-weight: 600; }
    .notfire { color: #475569; }
</style>
""", unsafe_allow_html=True)

WHO_REF = [
    (0,  49.9, 3.3, 49.1, 3.2),(3,  61.4, 6.0, 59.8, 5.6),(6,  67.6, 7.9, 65.7, 7.3),
    (9,  72.3, 9.2, 70.1, 8.6),(12, 75.7,10.2, 74.0, 9.5),(15, 79.1,11.0, 77.5,10.2),
    (18, 82.3,11.7, 80.7,10.8),(21, 85.1,12.3, 83.7,11.4),(24, 87.8,12.7, 86.4,12.1),
    (30, 92.7,14.0, 91.4,13.3),(36, 96.1,14.7, 95.1,14.1),(42, 99.9,15.7, 98.7,14.9),
    (48,103.3,16.7,102.7,15.8),(54,106.7,17.6,106.0,16.8),(60,110.0,18.7,109.4,17.7),
]

def interpolate_who(usia, gender):
    gi = 0 if gender == "Laki-laki" else 1
    lo, hi = WHO_REF[0], WHO_REF[-1]
    for i in range(len(WHO_REF)-1):
        if WHO_REF[i][0] <= usia <= WHO_REF[i+1][0]:
            lo, hi = WHO_REF[i], WHO_REF[i+1]; break
    t = 0 if lo[0]==hi[0] else (usia-lo[0])/(hi[0]-lo[0])
    return {"tb": lo[1+gi*2]+t*(hi[1+gi*2]-lo[1+gi*2]), "bb": lo[2+gi*2]+t*(hi[2+gi*2]-lo[2+gi*2])}

def trapesium(x, a, b, c, d):
    if x<=a or x>=d: return 0.0
    if b<=x<=c:      return 1.0
    if a<x<b:        return (x-a)/(b-a)
    return (d-x)/(d-c)

def fuzz_tb(p):
    return {"Sangat Pendek":trapesium(p,0,0,80,88),"Pendek":trapesium(p,83,88,93,98),
            "Normal":trapesium(p,95,100,105,108),"Tinggi":trapesium(p,105,110,999,999)}

def fuzz_bb(p):
    return {"Sangat Kurang":trapesium(p,0,0,65,75),"Kurang":trapesium(p,68,76,87,95),
            "Normal":trapesium(p,90,97,112,118),"Lebih":trapesium(p,113,120,999,999)}

RULES = [
    ("Sangat Pendek","Sangat Kurang",96,"Sangat Tinggi"),("Sangat Pendek","Kurang",88,"Sangat Tinggi"),
    ("Sangat Pendek","Normal",72,"Tinggi"),("Sangat Pendek","Lebih",60,"Tinggi"),
    ("Pendek","Sangat Kurang",82,"Sangat Tinggi"),("Pendek","Kurang",65,"Tinggi"),
    ("Pendek","Normal",45,"Sedang"),("Pendek","Lebih",40,"Sedang"),
    ("Normal","Sangat Kurang",50,"Sedang"),("Normal","Kurang",35,"Sedang"),
    ("Normal","Normal",10,"Rendah"),("Normal","Lebih",22,"Rendah"),
    ("Tinggi","Sangat Kurang",30,"Sedang"),("Tinggi","Kurang",18,"Rendah"),
    ("Tinggi","Normal",5,"Rendah"),("Tinggi","Lebih",5,"Rendah"),
]

def inferensi(tb_mem, bb_mem):
    fired, sw, swy = [], 0.0, 0.0
    for tc,bc,crisp,risiko in RULES:
        w = min(tb_mem[tc], bb_mem[bc])
        fired.append({"tc":tc,"bc":bc,"crisp":crisp,"risiko":risiko,"w":w,"fired":w>0.001})
        if w>0.001: sw+=w; swy+=w*crisp
    return (swy/sw if sw>0 else 0.0), fired

def risiko_style(s):
    if s<30:  return "✅ Risiko RENDAH",        "#0d2e1a","#34d399"
    if s<55:  return "⚠️ Risiko SEDANG",        "#2d2000","#fbbf24"
    if s<78:  return "🔴 Risiko TINGGI",        "#2d0f0f","#f87171"
    return        "🚨 Risiko SANGAT TINGGI","#2a0d1e","#f472b6"

def rekomendasi(score, tb_pct, bb_pct):
    r=[]
    if tb_pct<90: r.append("📍 Konsultasi ke Puskesmas/Posyandu untuk pemantauan pertumbuhan rutin.")
    if bb_pct<80: r.append("🥩 Tingkatkan asupan gizi – MPASI berkualitas (protein, zat besi, zinc).")
    if score>=55: r.append("🏥 Anak terindikasi stunting – segera rujuk ke tenaga gizi/dokter anak.")
    if score>=78: r.append("🚨 Periksakan kondisi menyeluruh & laporkan ke program gizi nasional.")
    r.append("💉 Tetap imunisasi sesuai jadwal dan jaga kebersihan/sanitasi.")
    if score<30: r.append("🌟 Pertumbuhan baik – pertahankan pola makan bergizi seimbang!")
    return r

st.markdown('<div class="title-badge">🔵 Logika Fuzzy – Mamdani</div>', unsafe_allow_html=True)
st.title("Deteksi Risiko Stunting Balita")
st.caption("Berdasarkan data antropometri & standar WHO Growth Reference 2006")
st.divider()

col1, col2 = st.columns(2)
with col1:
    usia   = st.number_input("Usia Anak (bulan)", min_value=0, max_value=60, value=12, step=1)
    tb     = st.number_input("Tinggi Badan (cm)", min_value=30.0, max_value=140.0, value=75.0, step=0.1)
with col2:
    gender = st.selectbox("Jenis Kelamin", ["Laki-laki","Perempuan"])
    bb     = st.number_input("Berat Badan (kg)", min_value=1.0, max_value=40.0, value=9.5, step=0.1)

st.markdown("")
if st.button("🔍 Analisis Risiko Stunting", use_container_width=True, type="primary"):
    ref    = interpolate_who(usia, gender)
    tb_pct = (tb/ref["tb"])*100
    bb_pct = (bb/ref["bb"])*100
    tb_mem = fuzz_tb(tb_pct)
    bb_mem = fuzz_bb(bb_pct)
    score, fired_rules = inferensi(tb_mem, bb_mem)
    label, bg, fg = risiko_style(score)

    st.markdown("---")
    st.subheader("📊 Hasil Analisis")
    st.markdown(f'<div class="result-box" style="background:{bg};color:{fg}">{label}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="score-info">Skor: <b>{score:.1f}/100</b> | TB: {tb}cm ({tb_pct:.1f}% median) | BB: {bb}kg ({bb_pct:.1f}% median)</div>', unsafe_allow_html=True)
    st.progress(int(score))

    st.markdown("---")
    st.subheader("🔬 Nilai Fuzzifikasi")
    colA, colB = st.columns(2)
    with colA:
        st.markdown("**TB/U – Tinggi vs Usia**")
        for cat, val in tb_mem.items():
            st.markdown(f"`{cat}`"); st.progress(float(val), text=f"{val*100:.0f}%")
    with colB:
        st.markdown("**BB/U – Berat vs Usia**")
        for cat, val in bb_mem.items():
            st.markdown(f"`{cat}`"); st.progress(float(val), text=f"{val*100:.0f}%")

    st.markdown("---")
    st.subheader("⚙️ Rule Inference (Mamdani)")
    active = sum(1 for r in fired_rules if r["fired"])
    st.caption(f"{active} dari {len(fired_rules)} rule aktif")
    for i, r in enumerate(fired_rules):
        css = "fired" if r["fired"] else "notfire"
        mark = "✅" if r["fired"] else "⬜"
        st.markdown(f'<div class="rule-row"><span class="{css}">{mark} R{i+1}: IF TB=<em>{r["tc"]}</em> AND BB=<em>{r["bc"]}</em> THEN <b>{r["risiko"]}</b> ({r["crisp"]}) | α={r["w"]:.3f}</span></div>', unsafe_allow_html=True)

    with st.expander("📋 Referensi Median WHO"):
        st.markdown(f"- **TB median {gender} usia {usia} bln:** {ref['tb']:.1f} cm → pasien {tb_pct:.1f}% median\n- **BB median {gender} usia {usia} bln:** {ref['bb']:.1f} kg → pasien {bb_pct:.1f}% median")

    st.markdown("---")
    st.subheader("💡 Rekomendasi")
    for r in rekomendasi(score, tb_pct, bb_pct):
        st.markdown(f'<div class="rec-item">{r}</div>', unsafe_allow_html=True)
    st.warning("⚠️ Sistem ini bersifat **pendukung keputusan**. Konsultasikan dengan dokter/bidan/ahli gizi.")