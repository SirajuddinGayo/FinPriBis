from datetime import date
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Kas Terpadu", page_icon="💰", layout="centered")

if "daftar_entitas" not in st.session_state:
  st.session_state.daftar_entitas = ["Pribadi", "Usaha 1", "Usaha 2", "Usaha 3"]

if "data_transaksi" not in st.session_state:
  st.session_state.data_transaksi = []

st.title("💰 Kas Terpadu")
st.caption("Laporan Keuangan Lengkap: Pribadi & Multi-Usaha (Tahap 1)")

with st.expander("⚙️ Kelola Daftar Entitas / Usaha"):
  col_tambah1, col_tambah2 = st.columns([3, 1])
  with col_tambah1:
    entitas_baru = st.text_input(
        "Nama Usaha Baru",
        placeholder="Contoh: Usaha 4 / Toko",
        label_visibility="collapsed",
    )
  with col_tambah2:
    if st.button("Tambah", use_container_width=True):
      if entitas_baru and entitas_baru not in st.session_state.daftar_entitas:
        st.session_state.daftar_entitas.append(entitas_baru)
        st.success(f"'{entitas_baru}' ditambahkan!")
        st.rerun()

  opsi_hapus = [e for e in st.session_state.daftar_entitas if e != "Pribadi"]
  if opsi_hapus:
    col_hapus1, col_hapus2 = st.columns([3, 1])
    with col_hapus1:
      entitas_dihapus = st.selectbox(
          "Hapus Entitas", opsi_hapus, label_visibility="collapsed"
      )
    with col_hapus2:
      if st.button("Hapus", use_container_width=True):
        st.session_state.daftar_entitas.remove(entitas_dihapus)
        st.warning(f"'{entitas_dihapus}' dihapus!")
        st.rerun()

st.divider()

st.subheader("📝 Catat Transaksi Baru")

with st.form("form_transaksi", clear_on_submit=True):
  tanggal = st.date_input("Tanggal", value=date.today())
  entitas = st.selectbox("Sumber / Entitas", st.session_state.daftar_entitas)
  jenis = st.radio(
      "Jenis Transaksi", ["Pemasukan", "Pengeluaran"], horizontal=True
  )

  kategori = st.selectbox(
      "Kategori",
      [
          "Gaji / Pendapatan Tetap",
          "Omzet / Penjualan Usaha",
          "Bagi Hasil",
          "Belanja Harian / Konsumsi",
          "Modal / Bahan Baku Usaha",
          "Operasional (Listrik, Kuota, Transport)",
          "Lain-lain",
      ],
  )

  nominal = st.number_input("Nominal (Rp)", min_value=0, step=5000, format="%d")
  catatan = st.text_input(
      "Catatan Singkat", placeholder="Misal: Belanja sayur / Omzet pagi"
  )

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
      st.success("Transaksi berhasil dicatat (sementara)!")
    else:
      st.error("Nominal harus lebih dari 0.")

st.divider()

st.subheader("📋 Riwayat Input (Simulasi)")
if st.session_state.data_transaksi:
  df = pd.DataFrame(st.session_state.data_transaksi)
  df_tampil = df.copy()
  df_tampil["Nominal"] = df_tampil["Nominal"].apply(lambda x: f"Rp {x:,.0f}")
  st.dataframe(df_tampil, use_container_width=True, hide_index=True)
else:
  st.info("Belum ada transaksi. Silakan coba input lewat form di atas.")
