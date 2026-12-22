import re


def ekstrak_transaksi(teks):
  teks_asli = teks.strip()
  teks_kecil = teks_asli.lower()
  nominal = 0
  jumlah = "-"
  sisa_teks = teks_asli

  pola_uang = (
      r"(?:rp\.?\s*)?(\d+(?:[.,]\d+)?)\s*(juta|jt|ribu|rb|ratus)?\b|rp\.?\s*(\d+(?:[.,]\d+)*)"
  )
  for m in re.finditer(pola_uang, teks_kecil):
    angka_str = m.group(1) or m.group(3)
    pengali = m.group(2)
    punya_rp = "rp" in m.group(0)
    angka_bersih = float(angka_str.replace(".", "").replace(",", "."))

    if pengali in ["juta", "jt"]:
      nominal = int(angka_bersih * 1_000_000)
      sisa_teks = sisa_teks[: m.start()] + " " + sisa_teks[m.end() :]
      break
    elif pengali in ["ribu", "rb"]:
      nominal = int(angka_bersih * 1_000)
      sisa_teks = sisa_teks[: m.start()] + " " + sisa_teks[m.end() :]
      break
    elif pengali == "ratus":
      nominal = int(angka_bersih * 100)
      sisa_teks = sisa_teks[: m.start()] + " " + sisa_teks[m.end() :]
      break
    elif punya_rp or angka_bersih >= 500:
      nominal = int(angka_bersih)
      sisa_teks = sisa_teks[: m.start()] + " " + sisa_teks[m.end() :]
      break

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
  return (rincian if rincian else teks_asli), jumlah, nominal


def tebak_kategori(teks, jenis, daftar_opsi):
  t = teks.lower()
  if not t.strip():
    return daftar_opsi[0]

  aturan = (
      [
          (
              ["gaji", "honor", "tunjangan", "upah", "thr"],
              "Pendapatan Gaji / Honor",
          ),
          (
              ["jual", "omzet", "laku", "pesanan", "order", "kopi", "plafon"],
              "Pendapatan Penjualan / Omzet",
          ),
          (
              ["jasa", "komisi", "bagi hasil", "fee"],
              "Pendapatan Jasa / Komisi / Bagi Hasil",
          ),
          (["piutang", "pelunasan"], "Penerimaan Piutang"),
          (["modal", "suntik", "investasi"], "Penambahan Modal"),
          (["pinjam", "utang", "kredit"], "Penerimaan Pinjaman / Utang"),
      ]
      if jenis == "Pemasukan"
      else [
          (
              ["bahan", "baku", "kulakan", "stok", "gula", "susu", "pvc"],
              "HPP / Bahan Baku & Barang Dagang",
          ),
          (["gaji", "upah", "karyawan", "tukang"], "Beban Gaji / Upah"),
          (
              ["sewa", "listrik", "token", "air", "internet", "wifi", "kuota"],
              "Beban Sewa, Listrik, Air & Internet",
          ),
          (
              ["bensin", "bbm", "ongkir", "kirim", "parkir", "tol"],
              "Beban Transportasi & BBM",
          ),
          (["iklan", "ads", "promosi", "spanduk"], "Beban Pemasaran & Promosi"),
          (
              ["servis", "perbaikan", "atk", "sabun", "perlengkapan"],
              "Beban Perlengkapan & Pemeliharaan",
          ),
          (
              ["makan", "minum", "sayur", "beras", "lauk", "pribadi"],
              "Belanja Harian & Konsumsi Pribadi",
          ),
          (
              ["mesin", "peralatan", "kulkas", "laptop", "motor", "aset"],
              "Pembelian Aset / Peralatan",
          ),
          (["cicilan", "angsuran", "bayar utang"], "Pembayaran Utang / Cicilan"),
          (["pinjamkan", "kasbon"], "Pemberian Piutang"),
          (["prive", "ambil uang", "tarik dana"], "Prive / Penarikan Pribadi"),
      ]
  )

  for kata_list, target in aturan:
    if target in daftar_opsi and any(k in t for k in kata_list):
      return target
  return daftar_opsi[0]
