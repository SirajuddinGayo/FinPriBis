from datetime import date
import re
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Laporan Keuangan Lengkap", page_icon="📊", layout="centered"
)

# CSS Tampilan Berwarna, Modern & Nyaman di HP
st.markdown(
    """
    <style>
        .block-container { padding-top: 1.2rem; padding-bottom: 1.5rem; }
        div[data-testid="stVerticalBlock"] > div { gap: 0.45rem; }
        .banner-judul {
            background: linear-gradient(135deg, #0f4c81 0%, #1b8a5a 100%);
            padding: 18px 15px;
            border-radius: 14px;
            text-align: center;
            color: white;
            margin-bottom: 10px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.12);
        }
        .banner-judul h1 {
            color: #ffffff !important;
            font-size: 1.65rem !important;
            margin: 0 !important;
            font-weight: 800;
            letter-spacing: 0.5px;
        }
        .banner-judul p {
            color: #e0f2fe !important;
            font-size: 0.9rem !important;
            margin: 4px 0 0 0 !important;
        }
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
      "Modal Awal",
      "Utang / Cicilan",
      "Piutang",
      "Lain-lain",
  ]

if "data_transaksi" not in st.session_state:
  st.session_state.data_transaksi = []

if "menu_aktif" not in st.session_state:
  st.session_state.menu_aktif = "beranda"

# --- HEADER BANNER BERWARNA ---
st.markdown(
    """
    <div class="banner-judul">
        <h1>📊 Laporan Keuangan Lengkap</h1>
        <p>Sistem Akuntansi Pribadi & Multi-Usaha (Kas Terpadu)</p>
    </div>
""",
    unsafe_allow_html=True,
)


def tombol_beranda():
  if st.button("🏠 Kembali ke Beranda & Grafik", use_container_width=True):
    st.session_state.menu_aktif = "beranda"
    st.rerun()


# ==========================================
# MENU 0: BERANDA (PILIHAN LAPORAN + GRAFIK TOTAL)
# ==========================================
if st.session_state.menu_aktif == "beranda":
  if st.session_state.get("pesan_sukses"):
    st.success(st.session_state.pesan_sukses)
    st.session_state.pesan_sukses = ""

  # 1. Tombol Pilihan Menu Laporan Keuangan
  col_m1, col_m2 = st.columns(2)
  with col_m1:
    if st.button(
        "📝 Jurnal Umum\n(Catat & Riwayat)",
        use_container_width=True,
        type="primary",
    ):
      st.session_state.menu_aktif = "jurnal"
      st.rerun()
    if st.button("💸 Arus Kas\n(Cash Flow)", use_container_width=True):
      st.session_state.menu_aktif = "aruskas"
      st.rerun()
  with col_m2:
    if st.button("📊 Laba Rugi\n(Untung / Rugi)", use_container_width=True):
      st.session_state.menu_aktif = "labarugi"
      st.rerun()
    if st.button("⚖️ Neraca\n(Aset, Utang, Modal)", use_container_width=True):
      st.session_state.menu_aktif = "neraca"
      st.rerun()

  st.divider()

  # 2. Grafik Total Semua Unit Usaha & Filter Usaha Tertentu
  st.subheader("📈 Grafik Total & Per Unit Usaha")
  opsi_filter = ["Semua Unit Usaha (Total)"] + st.session_state.daftar_entitas
  pilih_usaha = st.selectbox(
      "🔍 Tampilkan Data:", opsi_filter, label_visibility="collapsed"
  )

  if not st.session_state.data_transaksi:
    st.info(
        "Belum ada transaksi. Tekan tombol **📝 Jurnal Umum** di atas untuk"
        " mulai mencatat agar grafik muncul di sini."
    )
  else:
    df = pd.DataFrame(st.session_state.data_transaksi)
    if pilih_usaha == "Semua Unit Usaha (Total)":
      df_tampil = df
    else:
      df_tampil = df[df["Entitas"] == pilih_usaha]

    masuk = df_tampil[df_tampil["Jenis"] == "Pemasukan"]["Nominal"].sum()
    keluar = df_tampil[df_tampil["Jenis"] == "Pengeluaran"]["Nominal"].sum()

    m1, m2, m3 = st.columns(3)
    m1.metric("Pemasukan", f"Rp {masuk:,.0f}")
    m2.metric("Pengeluaran", f"Rp {keluar:,.0f}")
    m3.metric("Selisih / Saldo", f"Rp {masuk - keluar:,.0f}")

    if not df_tampil.empty:
      if pilih_usaha == "Semua Unit Usaha (Total)":
        st.caption("Perbandingan Pemasukan vs Pengeluaran per Unit Usaha:")
        chart_ent = (
            df_tampil.groupby(["Entitas", "Jenis"])["Nominal"]
            .sum()
            .unstack(fill_value=0)
        )
        st.bar_chart(chart_ent)
      else:
        st.caption(f"Rincian Grafik {pilih_usaha} per Kategori:")
        chart_kat = (
            df_tampil.groupby(["Kategori", "Jenis"])["Nominal"]
            .sum()
            .unstack(fill_value=0)
        )
        st.bar_chart(chart_kat)

      with st.expander("📋 Lihat Ringkasan Riwayat Transaksi"):
        df_tabel = df_tampil.copy()
        df_tabel["Nominal"] = df_tabel["Nominal"].apply(lambda x: f"Rp {x:,.0f}")
        st.dataframe(df_tabel, use_container_width=True, hide_index=True)
    else:
      st.warning(f"Belum ada transaksi tercatat untuk **{pilih_usaha}**.")

# ==========================================
# MENU 1: JURNAL UMUM (INPUT & RIWAYAT)
# ==========================================
elif st.session_state.menu_aktif == "jurnal":
  tombol_beranda()
  st.subheader("📝 Jurnal Umum (Catat Transaksi)")

  with st.expander("⚙️ Kelola Entitas / Usaha & Kategori"):
    st.markdown("**1. Daftar Entitas / Usaha**")
    c1, c2 = st.columns([3, 1])
    with c1:
      ent_baru = st.text_input(
          "Tambah Entitas",
          placeholder="Nama usaha baru...",
          label_visibility="collapsed",
      )
    with c2:
      if st.button("Tambah", key="add_e", use_container_width=True):
        if ent_baru and ent_baru not in st.session_state.daftar_entitas:
          st.session_state.daftar_entitas.append(ent_baru)
          st.rerun()

    opsi_hps_e = [e for e in st.session_state.daftar_entitas if e != "Pribadi"]
    if opsi_hps_e:
      c3, c4 = st.columns([3, 1])
      with c3:
        ent_hps = st.selectbox(
            "Hapus Entitas",
            opsi_hps_e,
            key="del_e",
            label_visibility="collapsed",
        )
      with c4:
        if st.button("Hapus", key="btn_de", use_container_width=True):
          st.session_state.daftar_entitas.remove(ent_hps)
          st.rerun()

    st.divider()
    st.markdown("**2. Daftar Kategori (Tak Terbatas)**")
    k1, k2 = st.columns([3, 1])
    with k1:
      kat_baru = st.text_input(
          "Tambah Kategori",
          placeholder="Kategori baru...",
          label_visibility="collapsed",
      )
    with k2:
      if st.button("Tambah", key="add_k", use_container_width=True):
        if kat_baru and kat_baru not in st.session_state.daftar_kategori:
          st.session_state.daftar_kategori.append(kat_baru)
          st.rerun()

    if len(st.session_state.daftar_kategori) > 1:
      k3, k4 = st.columns([3, 1])
      with k3:
        kat_hps = st.selectbox(
            "Hapus Kategori",
            st.session_state.daftar_kategori,
            key="del_k",
            label_visibility="collapsed",
        )
      with k4:
        if st.button("Hapus", key="btn_dk", use_container_width=True):
          st.session_state.daftar_kategori.remove(kat_hps)
          st.rerun()

  with st.form("form_jurnal", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
      tanggal = st.date_input("Tanggal", value=date.today())
    with col2:
      entitas = st.selectbox("Sumber / Entitas", st.session_state.daftar_entitas)

    jenis = st.radio(
        "Jenis Transaksi", ["Pemasukan", "Pengeluaran"], horizontal=True
    )
    kategori = st.selectbox("Kategori Akun", st.session_state.daftar_kategori)
    input_cerdas = st.text_input(
        "🎙️ Ketik atau Tekan Mikrofon Keyboard HP",
        placeholder="Contoh: Beli gula 5 kg Rp 85 ribu",
    )

