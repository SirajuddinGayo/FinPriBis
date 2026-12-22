from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Kas Terpadu", page_icon="💰", layout="centered")

# CSS khusus untuk memadatkan jarak kosong di layar HP tanpa mengecilkan huruf
st.markdown(
    """
    <style>
        .block-container { padding-top: 1.5rem; padding-bottom: 1rem; }
        div[data-testid="stVerticalBlock"] > div { gap: 0.4rem; }
        h1 { font-size: 1.6rem !important; margin-bottom: 0 !important; }
        h3 { font-size: 1.15rem !important; margin-top: 0.2rem !important; margin-bottom: 0.2rem !important; }
    </style>
""",
    unsafe_allow_html=True,
)

if "daftar_entitas" not in st.session_state:
  st.session_state.daftar_entitas = ["Pribadi", "Usaha 1", "Usaha 2", "Usaha 3"]

if "data_transaksi" not in st.session_state:
  st.session_state.data_transaksi = []

st.title("💰 Kas Terpadu")
st.caption("Laporan Keuangan Pribadi & Multi-Usaha")

# --- BAGIAN 1: KELOLA ENTITAS (RINGKAS) ---
with st.expander("⚙️ Kelola Daftar Entitas / Usaha"):
  c1, c2 = st.columns([3, 1])
  with c1:
    entitas_baru = st.text_input(
        "Tambah",
        placeholder="Nama usaha baru...",
        label_visibility="collapsed",
    )
  with c2:
    if st.button("Tambah", use_container_width=True):
      if entitas_baru and entitas_baru not in st.session_state.daftar_entitas:
        st.session_state.daftar_entitas.append(entitas_baru)
        st.rerun()

  opsi_hapus = [e for e in st.session_state.daftar_entitas if e != "Pribadi"]
  if opsi_hapus:
    c3, c4 = st.columns([3, 1])
    with c3:
      entitas_dihapus = st.selectbox(
          "Hapus", opsi_hapus, label_visibility="collapsed"
      )
    with c4:
      if st.button("Hapus", use_container_width=True):
        st.session_state.daftar_entitas.remove(entitas_dihapus)
        st.rerun()

# --- BAGIAN 2: FORM INPUT COMPACT (2 KOLOM SEJAJAR) ---
with st.form("form_transaksi", clear_on_submit=True):
  col1, col2 = st.columns(2)
  with col1:
    tanggal = st.date_input("Tanggal", value=date.today())
  with col2:
    entitas = st.selectbox("Sumber / Entitas", st.session_state.daftar_entitas)

  jenis = st.radio(
      "Jenis Transaksi", ["Pemasukan", "Pengeluaran"], horizontal=True
  )

  col3, col4 = st.columns(2)
  with col3:
    kategori = st.selectbox(
        "Kategori",
        [
            "Gaji / Tetap",
            "Omzet Usaha",
            "Bagi Hasil",
            "Belanja Harian",
            "Bahan Baku",
            "Operasional",
            "Lain-lain",
        ],
    )
  with col4:
    nominal = st.number_input("Nominal (Rp)", min_value=0, step=5000, format="%d")

  catatan = st.text_input("Catatan", placeholder="Keterangan singkat...")

  submit = st.form_submit_button(
      "💾 Simpan Transaksi", use_container_width=True, type="primary"
  )

  if submit:
    if nominal > 0:
      st.session_state.data_transaksi.append({
          "Tanggal": str(tanggal),
          "Entitas": entitas,
          "Jenis": jenis,
          "Kategori": kategori,
          "Nominal": nominal,
          "Catatan": catatan,
      })
      st.success("Tersimpan!")
    else:
      st.error("Nominal harus > 0")

# --- BAGIAN 3: PREVIEW TABEL ---
if st.session_state.data_transaksi:
  st.subheader("📋 Riwayat Input")
  df = pd.DataFrame(st.session_state.data_transaksi)
  df["Nominal"] = df["Nominal"].apply(lambda x: f"Rp {x:,.0f}")
  st.dataframe(df, use_container_width=True, hide_index=True)
