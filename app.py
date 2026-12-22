from datetime import date
import re
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Kas Terpadu", page_icon="💰", layout="centered")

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


# --- FUNGSI CERDAS PEMECAH TEKS / SUARA ---
def ekstrak_transaksi(teks):
  teks_asli = teks.strip()
  teks_kecil = teks_asli.lower()
  nominal = 0
  jumlah = "-"
  sisa_teks = teks_asli

  # 1. Cari Nominal Uang (mendukung Rp, titik/koma, ribu, rb, juta, jt, ratus)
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

  # 2. Cari Jumlah & Satuan (angka yang diikuti satuan barang/volume)
  pola_jumlah = r"\b(\d+(?:[.,]\d+)?)\s*(kg|gram|gr|ons|liter|ltr|ml|pcs|buah|biji|bungkus|bks|pak|pack|dus|box|kotak|botol|cup|gelas|porsi|ekor|ikat|karung|zak|sak|lembar|batang|meter|m|unit|set|jam|hari|kali|x)\b"
  match_jml = re.search(pola_jumlah, sisa_teks, flags=re.IGNORECASE)
  if match_jml:
    jumlah = f"{match_jml.group(1)} {match_jml.group(2)}"
    sisa_teks = (
        sisa_teks[: match_jml.start()] + " " + sisa_teks[match_jml.end() :]
    )

  # 3. Bersihkan sisa kata penghubung untuk dijadikan Rincian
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


if "daftar_entitas" not in st.session_state:
  st.session_state.daftar_entitas = ["Pribadi", "Usaha 1", "Usaha 2", "Usaha 3"]

if "data_transaksi" not in st.session_state:
  st.session_state.data_transaksi = []

st.title("💰 Kas Terpadu")
st.caption("Laporan Keuangan Pribadi & Multi-Usaha")

# --- BAGIAN 1: KELOLA ENTITAS ---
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

# --- BAGIAN 2: FORM INPUT CERDAS (KETIK / SUARA) ---
with st.form("form_transaksi", clear_on_submit=True):
  col1, col2 = st.columns(2)
  with col1:
    tanggal = st.date_input("Tanggal", value=date.today())
  with col2:
    entitas = st.selectbox("Sumber / Entitas", st.session_state.daftar_entitas)

  jenis = st.radio(
      "Jenis Transaksi", ["Pemasukan", "Pengeluaran"], horizontal=True
  )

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
        st.success(
            f"Tersimpan: **{rincian}** | Jml: **{jumlah}** | **Rp"
            f" {nominal:,.0f}**"
        )
      else:
        st.error(
            "Nominal uang belum terbaca. Sertakan angka rupiah (misal: 50 ribu"
            " atau Rp 50000)."
        )
    else:
      st.error("Silakan ketik atau ucapkan transaksi terlebih dahulu.")

# --- BAGIAN 3: PREVIEW TABEL ---
if st.session_state.data_transaksi:
  st.subheader("📋 Riwayat Input")
  df = pd.DataFrame(st.session_state.data_transaksi)
  df["Nominal"] = df["Nominal"].apply(lambda x: f"Rp {x:,.0f}")
  st.dataframe(df, use_container_width=True, hide_index=True)
