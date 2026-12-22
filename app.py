from datetime import date
import re
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Kas Terpadu", page_icon="💰", layout="centered")

st.markdown(
    """
    <style>
        .block-container { padding-top: 1.5rem; padding-bottom: 1.5rem; }
        div[data-testid="stVerticalBlock"] > div { gap: 0.45rem; }
        h1 { font-size: 1.6rem !important; margin-bottom: 0 !important; }
        h3 { font-size: 1.15rem !important; margin-top: 0.2rem !important; margin-bottom: 0.2rem !important; }
    </style>
""",
    unsafe_allow_html=True,
)


# --- FUNGSI CERDAS PEMECAH TEKS / SUARA ---
def ekstrak_transaksi(teks):
  teks_asli = teks.strip()
  teks_kecil = teks_asli.lower()
  nominal = 0
  jumlah = "-"
  sisa_teks = teks_asli

  pola_uang = (
      r"(?:rp\.?\s*)?(\d+(?:[.,]\d+)?)\s*(juta|jt|ribu|rb|ratus)?\b|rp\.?\s*(\d+(?:[.,]\d+)*)"
  )
  kandidat_uang = list(re.finditer(pola_uang, teks_kecil))

  match_uang_terpilih = None
  for m in kandidat_uang:
    angka_str = m.group(1) or m.group(3)
    pengali = m.group(2)
    punya_rp = "rp" in m.group(0)
    angka_bersih = float(angka_str.replace(".", "").replace(",", "."))

    if pengali in ["juta", "jt"]:
      nominal = int(angka_bersih * 1_000_000)
      match_uang_terpilih = m
      break
    elif pengali in ["ribu", "rb"]:
      nominal = int(angka_bersih * 1_000)
      match_uang_terpilih = m
      break
    elif pengali == "ratus":
      nominal = int(angka_bersih * 100)
      match_uang_terpilih = m
      break
    elif punya_rp or angka_bersih >= 500:
      nominal = int(angka_bersih)
      match_uang_terpilih = m
      break

  if match_uang_terpilih:
    sisa_teks = (
        sisa_teks[: match_uang_terpilih.start()]
        + " "
        + sisa_teks[match_uang_terpilih.end() :]
    )

  pola_jumlah = r"\b(\d+(?:[.,]\d+)?)\s*(kg|gram|gr|ons|liter|ltr|ml|pcs|buah|biji|bungkus|bks|pak|pack|dus|box|kotak|botol|cup|gelas|porsi|ekor|ikat|karung|zak|sak|lembar|batang|meter|m|unit|set|jam|hari|kali|x)\b"
  match_jml = re.search(pola_jumlah, sisa_teks, flags=re.IGNORECASE)
  if match_jml:
    jumlah = f"{match_jml.group(1)} {match_jml.group(2)}"
    sisa_teks = (
        sisa_teks[: match_jml.start()] + " " + sisa_teks[match_jml.end() :]
    )

  rincian = re.sub(
      r"\b(harga|seharga|senilai|total|rp\.?|rupiah)\b",
      "",
      sisa_teks,
      flags=re.IGNORECASE,
  )
  rincian = re.sub(r"\s+", " ", rincian).strip(" ,.-")
  if not rincian:
    rincian = teks_asli

  return rincian, jumlah, nominal


# --- INISIALISASI MEMORI ---
if "daftar_entitas" not in st.session_state:
  st.session_state.daftar_entitas = ["Pribadi", "Usaha 1", "Usaha 2", "Usaha 3"]

if "daftar_kategori" not in st.session_state:
  st.session_state.daftar_kategori = [
      "Gaji / Tetap",
      "Omzet Usaha",
      "Bagi Hasil",
      "Belanja Harian",
      "Bahan Baku",
      "Operasional",
      "Lain-lain",
  ]

if "data_transaksi" not in st.session_state:
  st.session_state.data_transaksi = []

if "halaman" not in st.session_state:
  st.session_state.halaman = "input"

st.title("💰 Kas Terpadu")
st.caption("Laporan Keuangan Pribadi & Multi-Usaha")

# ==========================================
# HALAMAN 1: FORM INPUT & PENGATURAN
# ==========================================
if st.session_state.halaman == "input":
  # 1. Kelola Entitas & Kategori Tanpa Batas
  with st.expander("⚙️ Kelola Entitas / Usaha & Kategori"):
    st.markdown("**1. Daftar Entitas / Usaha**")
    c1, c2 = st.columns([3, 1])
    with c1:
      entitas_baru = st.text_input(
          "Tambah Entitas",
          placeholder="Nama usaha baru...",
          label_visibility="collapsed",
      )
    with c2:
      if st.button("Tambah", key="btn_add_ent", use_container_width=True):
        if entitas_baru and entitas_baru not in st.session_state.daftar_entitas:
          st.session_state.daftar_entitas.append(entitas_baru)
          st.rerun()

    opsi_hapus_ent = [
        e for e in st.session_state.daftar_entitas if e != "Pribadi"
    ]
    if opsi_hapus_ent:
      c3, c4 = st.columns([3, 1])
      with c3:
        entitas_dihapus = st.selectbox(
            "Hapus Entitas",
            opsi_hapus_ent,
            key="sel_del_ent",
            label_visibility="collapsed",
        )
      with c4:
        if st.button("Hapus", key="btn_del_ent", use_container_width=True):
          st.session_state.daftar_entitas.remove(entitas_dihapus)
          st.rerun()

    st.divider()
    st.markdown("**2. Daftar Kategori (Tak Terbatas)**")
    k1, k2 = st.columns([3, 1])
    with k1:
      kat_baru = st.text_input(
          "Tambah Kategori",
          placeholder="Nama kategori baru...",
          label_visibility="collapsed",
      )
    with k2:
      if st.button("Tambah", key="btn_add_kat", use_container_width=True):
        if kat_baru and kat_baru not in st.session_state.daftar_kategori:
          st.session_state.daftar_kategori.append(kat_baru)
          st.rerun()

    if len(st.session_state.daftar_kategori) > 1:
      k3, k4 = st.columns([3, 1])
      with k3:
        kat_dihapus = st.selectbox(
            "Hapus Kategori",
            st.session_state.daftar_kategori,
            key="sel_del_kat",
            label_visibility="collapsed",
        )
      with k4:
        if st.button("Hapus", key="btn_del_kat", use_container_width=True):
          st.session_state.daftar_kategori.remove(kat_dihapus)
          st.rerun()

  # 2. Form Input Transaksi
  with st.form("form_transaksi", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
      tanggal = st.date_input("Tanggal", value=date.today())
    with col2:
      entitas = st.selectbox("Sumber / Entitas", st.session_state.daftar_entitas)

    jenis = st.radio(
        "Jenis Transaksi", ["Pemasukan", "Pengeluaran"], horizontal=True
    )
    kategori = st.selectbox("Kategori", st.session_state.daftar_kategori)

    input_cerdas = st.text_input(
        "🎙️ Ketik atau Tekan Mikrofon Keyboard HP",
        placeholder="Contoh: Beli gula 5 kg Rp 85 ribu",
    )

    submit = st.form_submit_button(
        "💾 Proses & Simpan", use_container_width=True, type="primary"
    )

    if submit:
      if input_cerdas.strip():
        rincian, jumlah, nominal = ekstrak_transaksi(input_cerdas)
        if nominal > 0:
          st.session_state.data_transaksi.append({
              "Tanggal": str(tanggal),
              "Entitas": entitas,
              "Jenis": jenis,
              "Kategori": kategori,
              "Rincian": rincian,
              "Jumlah": jumlah,
              "Nominal": nominal,
          })
          st.session_state.pesan_sukses = (
              f"✅ Tersimpan: **{rincian}** ({jumlah}) — **Rp {nominal:,.0f}**"
          )
          st.session_state.halaman = "laporan"
          st.rerun()
        else:
          st.error(
              "Nominal uang belum terbaca. Sertakan angka rupiah (misal: 50"
              " ribu atau Rp 50000)."
          )
      else:
        st.error("Silakan ketik atau ucapkan transaksi terlebih dahulu.")

  # Tombol pintas melihat laporan jika sudah ada data sebelumnya
  if st.session_state.data_transaksi:
    if st.button("📊 Lihat Rekap & Diagram", use_container_width=True):
      st.session_state.pesan_sukses = ""
      st.session_state.halaman = "laporan"
      st.rerun()

# ==========================================
# HALAMAN 2: REKAP DIAGRAM & RIWAYAT
# ==========================================
elif st.session_state.halaman == "laporan":
  if st.button("⬅️ Back / Input Transaksi Lagi", use_container_width=True):
    st.session_state.halaman = "input"
    st.rerun()

  if st.session_state.get("pesan_sukses"):
    st.success(st.session_state.pesan_sukses)

  df = pd.DataFrame(st.session_state.data_transaksi)

  # Filter Entitas
  opsi_filter = ["Semua Entitas"] + st.session_state.daftar_entitas
  pilih_entitas = st.selectbox("🔍 Filter Laporan", opsi_filter)
  if pilih_entitas != "Semua Entitas":
    df_filter = df[df["Entitas"] == pilih_entitas]
  else:
    df_filter = df

  # Hitung Ringkasan Angka
  total_masuk = df_filter[df_filter["Jenis"] == "Pemasukan"]["Nominal"].sum()
  total_keluar = df_filter[df_filter["Jenis"] == "Pengeluaran"]["Nominal"].sum()
  saldo = total_masuk - total_keluar

  m1, m2, m3 = st.columns(3)
  m1.metric("Pemasukan", f"Rp {total_masuk:,.0f}")
  m2.metric("Pengeluaran", f"Rp {total_keluar:,.0f}")
  m3.metric("Selisih / Saldo", f"Rp {saldo:,.0f}")

  st.divider()

  # Diagram Batang per Entitas
  st.subheader("📊 Diagram Pemasukan vs Pengeluaran")
  if not df_filter.empty:
    chart_entitas = (
        df_filter.groupby(["Entitas", "Jenis"])["Nominal"]
        .sum()
        .unstack(fill_value=0)
    )
    st.bar_chart(chart_entitas)

    st.subheader("📈 Diagram per Kategori")
    chart_kat = df_filter.groupby("Kategori")["Nominal"].sum()
    st.bar_chart(chart_kat)
  else:
    st.info("Belum ada data pada entitas ini.")

  st.divider()

  # Tabel Riwayat
  st.subheader("📋 Riwayat Transaksi")
  if not df_filter.empty:
    df_tampil = df_filter.copy()
    df_tampil["Nominal"] = df_tampil["Nominal"].apply(lambda x: f"Rp {x:,.0f}")
    st.dataframe(df_tampil, use_container_width=True, hide_index=True)

  if st.button(
      "⬅️ Back / Input Lagi",
      key="btn_back_bawah",
      use_container_width=True,
      type="primary",
  ):
    st.session_state.halaman = "input"
    st.rerun()
