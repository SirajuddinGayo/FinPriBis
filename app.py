from datetime import date
import re
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Laporan Keuangan Lengkap", page_icon="📊", layout="centered"
)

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


# --- 1. FUNGSI CERDAS PEMECAH TEKS / SUARA ---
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


# --- 2. FUNGSI TEBAK KATEGORI OTOMATIS SESUAI STANDAR AKUNTANSI ---
def tebak_kategori_otomatis(teks, jenis, daftar_opsi):
  t = teks.lower()
  if not t.strip():
    return daftar_opsi[0]

  if jenis == "Pemasukan":
    aturan = [
        (
            [
                "gaji",
                "honor",
                "tunjangan",
                "upah",
                "thr",
                "insentif",
                "pensiun",
            ],
            "Pendapatan Gaji / Honor",
        ),
        (
            [
                "jual",
                "omzet",
                "laku",
                "pesanan",
                "order",
                "pelanggan",
                "penjualan",
                "terjual",
                "kopi",
                "plafon",
                "warung",
                "toko",
            ],
            "Pendapatan Penjualan / Omzet",
        ),
        (
            ["jasa", "komisi", "bagi hasil", "fee", "royalti", "konsultasi"],
            "Pendapatan Jasa / Komisi / Bagi Hasil",
        ),
        (
            ["piutang", "bayar utang", "cicilan masuk", "pelunasan dari"],
            "Penerimaan Piutang",
        ),
        (
            ["modal", "suntik", "investasi masuk", "setor modal"],
            "Penambahan Modal",
        ),
        (
            ["pinjam", "utang baru", "kredit", "pencairan", "kur"],
            "Penerimaan Pinjaman / Utang",
        ),
    ]
  else:
    aturan = [
        (
            [
                "bahan",
                "baku",
                "kulakan",
                "stok",
                "barang dagang",
                "gula",
                "susu",
                "biji kopi",
                "kemasan",
                "cup",
                "plastik",
                "pvc",
                "hollow",
                "sekrup",
                "hpp",
            ],
            "HPP / Bahan Baku & Barang Dagang",
        ),
        (
            ["gaji", "upah", "karyawan", "barista", "tukang", "lembur", "bonus"],
            "Beban Gaji / Upah",
        ),
        (
            [
                "sewa",
                "listrik",
                "token",
                "pln",
                "air",
                "pdam",
                "internet",
                "wifi",
                "kuota",
                "pulsa",
            ],
            "Beban Sewa, Listrik, Air & Internet",
        ),
        (
            [
                "bensin",
                "bbm",
                "pertalite",
                "pertamax",
                "solar",
                "ongkir",
                "kirim",
                "kurir",
                "parkir",
                "tol",
                "ojek",
                "grab",
                "gojek",
            ],
            "Beban Transportasi & BBM",
        ),
        (
            [
                "iklan",
                "ads",
                "promosi",
                "brosur",
                "spanduk",
                "endorse",
                "diskon",
            ],
            "Beban Pemasaran & Promosi",
        ),
        (
            [
                "servis",
                "service",
                "perbaikan",
                "atk",
                "kertas",
                "tinta",
                "sabun",
                "pel",
                "sapu",
                "perlengkapan",
            ],
            "Beban Perlengkapan & Pemeliharaan",
        ),
        (
            [
                "makan",
                "minum",
                "sayur",
                "beras",
                "lauk",
                "jajan",
                "rumah tangga",
                "pribadi",
                "keluarga",
                "sekolah",
                "obat",
            ],
            "Belanja Harian & Konsumsi Pribadi",
        ),
        (
            [
                "mesin",
                "peralatan",
                "kulkas",
                "kompor",
                "meja",
                "kursi",
                "laptop",
                "hp",
                "motor",
                "mobil",
                "aset",
                "etalase",
            ],
            "Pembelian Aset / Peralatan",
        ),
        (
            ["cicilan", "angsuran", "bayar utang", "lunasi", "kredit"],
            "Pembayaran Utang / Cicilan",
        ),
        (
            ["pinjamkan", "kasih pinjam", "kasbon"],
            "Pemberian Piutang",
        ),
        (
            ["prive", "ambil uang", "tarik dana", "keperluan pemilik"],
            "Prive / Penarikan Pribadi",
        ),
    ]

  for kata_kunci_list, target_kat in aturan:
    if target_kat in daftar_opsi:
      for kata in kata_kunci_list:
        if kata in t:
          return target_kat

  return daftar_opsi[0]


# --- INISIALISASI MEMORI & BAGAN AKUN STANDAR AKUNTANSI ---
if "daftar_entitas" not in st.session_state:
  st.session_state.daftar_entitas = ["Pribadi", "Usaha 1", "Usaha 2", "Usaha 3"]

if "kategori_masuk" not in st.session_state:
  st.session_state.kategori_masuk = [
      "Pendapatan Penjualan / Omzet",
      "Pendapatan Gaji / Honor",
      "Pendapatan Jasa / Komisi / Bagi Hasil",
      "Pendapatan Lain-lain",
      "Penerimaan Piutang",
      "Penambahan Modal",
      "Penerimaan Pinjaman / Utang",
  ]

if "kategori_keluar" not in st.session_state:
  st.session_state.kategori_keluar = [
      "HPP / Bahan Baku & Barang Dagang",
      "Beban Gaji / Upah",
      "Beban Sewa, Listrik, Air & Internet",
      "Beban Transportasi & BBM",
      "Beban Pemasaran & Promosi",
      "Beban Perlengkapan & Pemeliharaan",
      "Belanja Harian & Konsumsi Pribadi",
      "Pembelian Aset / Peralatan",
      "Pembayaran Utang / Cicilan",
      "Pemberian Piutang",
      "Prive / Penarikan Pribadi",
  ]

if "data_transaksi" not in st.session_state:
  st.session_state.data_transaksi = []

if "menu_aktif" not in st.session_state:
  st.session_state.menu_aktif = "beranda"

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
# MENU 0: BERANDA
# ==========================================
if st.session_state.menu_aktif == "beranda":
  if st.session_state.get("pesan_sukses"):
    st.success(st.session_state.pesan_sukses)
    st.session_state.pesan_sukses = ""

  col_m1, col_m2 = st.columns(2)
  with col_m1:
    if st.button(
        "📝 Jurnal Umum\n(Catat & Riwayat)",
        use_container_width=True,
        type="primary",
    ):
      st.session_state.menu_aktif = "jurnal"
      st.rerun()
