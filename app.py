from datetime import date
import json
import gspread
from mesin import ekstrak_transaksi, tebak_kategori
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
            padding: 16px; border-radius: 14px; text-align: center; color: white; margin-bottom: 10px;
        }
        .banner-judul h1 { color: #fff !important; font-size: 1.55rem !important; margin: 0 !important; }
        .banner-judul p { color: #e0f2fe !important; font-size: 0.85rem !important; margin: 4px 0 0 0 !important; }
    </style>
    <div class="banner-judul">
        <h1>📊 Laporan Keuangan Lengkap</h1>
        <p>Sistem Akuntansi Pribadi & Multi-Usaha (Kas Terpadu)</p>
    </div>
""",
    unsafe_allow_html=True,
)

HEADER_KOLOM = [
    "Tanggal",
    "Entitas",
    "Jenis",
    "Kategori",
    "Rincian",
    "Jumlah",
    "Nominal",
]


@st.cache_resource
def get_worksheet():
  raw_secret = st.secrets["gcp_service_account"]
  if isinstance(raw_secret, str):
    creds = json.loads(raw_secret, strict=False)
  else:
    creds = dict(raw_secret)
  if "private_key" in creds:
    creds["private_key"] = creds["private_key"].replace("\\n", "\n")
  gc = gspread.service_account_from_dict(creds)
  sh = gc.open("KasTerpadu_DB")
  ws = sh.sheet1
  if not ws.row_values(1):
    ws.append_row(HEADER_KOLOM)
  return ws


def muat_data_gsheet():
  ws = get_worksheet()
  records = ws.get_all_records()
  for r in records:
    r["Tanggal"] = str(r.get("Tanggal", ""))
    r["Nominal"] = int(float(r.get("Nominal", 0) or 0))
  return records


def simpan_data_gsheet(baris_dict):
  ws = get_worksheet()
  ws.append_row(
      [
          baris_dict["Tanggal"],
          baris_dict["Entitas"],
          baris_dict["Jenis"],
          baris_dict["Kategori"],
          baris_dict["Rincian"],
          baris_dict["Jumlah"],
          baris_dict["Nominal"],
      ],
      value_input_option="USER_ENTERED",
  )


if "daftar_entitas" not in st.session_state:
  st.session_state.daftar_entitas = ["Pribadi", "Usaha 1", "Usaha 2", "Usaha 3"]
if "kat_masuk" not in st.session_state:
  st.session_state.kat_masuk = [
      "Pendapatan Penjualan / Omzet",
      "Pendapatan Gaji / Honor",
      "Pendapatan Jasa / Komisi / Bagi Hasil",
      "Pendapatan Lain-lain",
      "Penerimaan Piutang",
      "Penambahan Modal",
      "Penerimaan Pinjaman / Utang",
  ]
if "kat_keluar" not in st.session_state:
  st.session_state.kat_keluar = [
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
  try:
    st.session_state.data_transaksi = muat_data_gsheet()
  except Exception as e:
    st.error(f"Gagal terhubung ke Google Sheets KasTerpadu_DB: {e}")
    st.session_state.data_transaksi = []

if "menu" not in st.session_state:
  st.session_state.menu = "beranda"


def btn_home():
  if st.button("🏠 Kembali ke Beranda & Grafik", use_container_width=True):
    st.session_state.menu = "beranda"
    st.rerun()


if st.session_state.menu == "beranda":
  if st.session_state.get("msg"):
    st.success(st.session_state.msg)
    st.session_state.msg = ""

  c1, c2 = st.columns(2)
  with c1:
    if st.button(
        "📝 Jurnal Umum\n(Catat & Riwayat)",
        use_container_width=True,
        type="primary",
    ):
      st.session_state.menu = "jurnal"
      st.rerun()
    if st.button("💸 Arus Kas\n(Cash Flow)", use_container_width=True):
      st.session_state.menu = "aruskas"
      st.rerun()
  with c2:
    if st.button("📊 Laba Rugi\n(Untung / Rugi)", use_container_width=True):
      st.session_state.menu = "labarugi"
      st.rerun()
    if st.button("⚖️ Neraca\n(Aset, Utang, Modal)", use_container_width=True):
      st.session_state.menu = "neraca"
      st.rerun()

  st.divider()
  st.subheader("📈 Grafik Total & Per Unit Usaha")
  pilih = st.selectbox(
      "Filter",
      ["Semua Unit Usaha (Total)"] + st.session_state.daftar_entitas,
      label_visibility="collapsed",
  )

  if not st.session_state.data_transaksi:
    st.info(
        "Belum ada transaksi. Tekan **📝 Jurnal Umum** di atas untuk mulai"
        " mencatat."
    )
  else:
    df = pd.DataFrame(st.session_state.data_transaksi)
    df_f = (
        df
        if pilih == "Semua Unit Usaha (Total)"
        else df[df["Entitas"] == pilih]
    )
    m_tot = df_f[df_f["Jenis"] == "Pemasukan"]["Nominal"].sum()
    k_tot = df_f[df_f["Jenis"] == "Pengeluaran"]["Nominal"].sum()

    m1, m2, m3 = st.columns(3)
    m1.metric("Pemasukan", f"Rp {m_tot:,.0f}")
    m2.metric("Pengeluaran", f"Rp {k_tot:,.0f}")
    m3.metric("Selisih", f"Rp {m_tot - k_tot:,.0f}")

    if not df_f.empty:
      kolom_grup = (
          "Entitas" if pilih == "Semua Unit Usaha (Total)" else "Kategori"
      )
      st.bar_chart(
          df_f.groupby([kolom_grup, "Jenis"])["Nominal"]
          .sum()
          .unstack(fill_value=0)
      )

elif st.session_state.menu == "jurnal":
  btn_home()
  st.subheader("📝 Jurnal Umum")

  with st.expander("⚙️ Kelola Usaha & Kategori"):
    a1, a2 = st.columns([3, 1])
    e_baru = a1.text_input(
        "Entitas", placeholder="Usaha baru...", label_visibility="collapsed"
    )
    if (
        a2.button("Tambah", key="ae", use_container_width=True)
        and e_baru
        and e_baru not in st.session_state.daftar_entitas
    ):
      st.session_state.daftar_entitas.append(e_baru)
      st.rerun()

    hps_e = [e for e in st.session_state.daftar_entitas if e != "Pribadi"]
    if hps_e:
      b1, b2 = st.columns([3, 1])
      e_del = b1.selectbox(
          "DelE", hps_e, key="de", label_visibility="collapsed"
      )
      if b2.button("Hapus", key="bde", use_container_width=True):
        st.session_state.daftar_entitas.remove(e_del)
        st.rerun()

    st.divider()
    t_kat = st.radio("Akun:", ["Pemasukan", "Pengeluaran"], horizontal=True)
    lst_k = (
        st.session_state.kat_masuk
        if t_kat == "Pemasukan"
        else st.session_state.kat_keluar
    )
    k1, k2 = st.columns([3, 1])
    k_baru = k1.text_input(
        "Kat", placeholder="Kategori baru...", label_visibility="collapsed"
    )
    if (
        k2.button("Tambah", key="ak", use_container_width=True)
        and k_baru
        and k_baru not in lst_k
    ):
      lst_k.append(k_baru)
      st.rerun()
    if len(lst_k) > 1:
      k3, k4 = st.columns([3, 1])
      k_del = k3.selectbox(
          "DelK", lst_k, key="dk", label_visibility="collapsed"
      )
      if k4.button("Hapus", key="bdk", use_container_width=True):
        lst_k.remove(k_del)
        st.rerun()

  c1, c2 = st.columns(2)
  tgl = c1.date_input("Tanggal", value=date.today())
  ent = c2.selectbox("Sumber / Entitas", st.session_state.daftar_entitas)
  jns = st.radio(
      "Jenis Transaksi", ["Pemasukan", "Pengeluaran"], horizontal=True
  )
  teks_in = st.text_input(
      "🎙️ Ketik / Suara Transaksi", placeholder="Contoh: Beli gula 5 kg 85 ribu"
  )

  opsi_k = (
      st.session_state.kat_masuk
      if jns == "Pemasukan"
      else st.session_state.kat_keluar
  )
  saran = tebak_kategori(teks_in, jns, opsi_k)
  kat = st.selectbox(
      "Kategori Akun (Otomatis — Ubah jika perlu)",
      opsi_k,
      index=opsi_k.index(saran),
  )

  if st.button(
      "💾 Proses & Simpan ke Jurnal", use_container_width=True, type="primary"
  ):
    rincian, jml, nom = ekstrak_transaksi(teks_in)
    if nom > 0:
      transaksi_baru = {
          "Tanggal": str(tgl),
          "Entitas": ent,
          "Jenis": jns,
          "Kategori": kat,
          "Rincian": rincian,
          "Jumlah": jml,
          "Nominal": nom,
      }
      try:
        with st.spinner("Menyimpan ke Google Sheets..."):
          simpan_data_gsheet(transaksi_baru)
        st.session_state.data_transaksi.append(transaksi_baru)
        st.session_state.msg = (
            f"✅ Tersimpan ke Cloud: **{rincian}** ({jml}) — **Rp {nom:,.0f}**"
            f" [{kat}]"
        )
        st.session_state.menu = "beranda"
        st.rerun()
      except Exception as e:
        st.error(f"Gagal menyimpan ke Google Sheets: {e}")
    else:
      st.error("Nominal belum terbaca. Sertakan angka rupiah.")

  if st.session_state.data_transaksi:
    df_j = pd.DataFrame(st.session_state.data_transaksi)
    df_j["Nominal"] = df_j["Nominal"].apply(lambda x: f"Rp {x:,.0f}")
    st.dataframe(df_j, use_container_width=True, hide_index=True)

elif st.session_state.menu == "labarugi":
  btn_home()
  st.subheader("📊 Laporan Laba Rugi")
  if not st.session_state.data_transaksi:
    st.info("Belum ada data transaksi.")
  else:
    df = pd.DataFrame(st.session_state.data_transaksi)
    p_ent = st.selectbox(
        "Entitas", ["Semua Unit Usaha"] + st.session_state.daftar_entitas
    )
    if p_ent != "Semua Unit Usaha":
      df = df[df["Entitas"] == p_ent]
    akun_neraca = [
        "Penambahan Modal",
        "Penerimaan Pinjaman / Utang",
        "Pembayaran Utang / Cicilan",
        "Penerimaan Piutang",
        "Pemberian Piutang",
        "Pembelian Aset / Peralatan",
        "Prive / Penarikan Pribadi",
    ]
    df_lr = df[~df["Kategori"].isin(akun_neraca)]
    pend = df_lr[df_lr["Jenis"] == "Pemasukan"]["Nominal"].sum()
    beban = df_lr[df_lr["Jenis"] == "Pengeluaran"]["Nominal"].sum()
    st.write(f"• Total Pendapatan: **Rp {pend:,.0f}**")
