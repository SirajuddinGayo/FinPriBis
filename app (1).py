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

DEFAULT_ENTITAS = ["Pribadi", "Usaha 1", "Usaha 2", "Usaha 3"]
DEFAULT_KAT_MASUK = [
    "Pendapatan Penjualan / Omzet",
    "Pendapatan Gaji / Honor",
    "Pendapatan Jasa / Komisi / Bagi Hasil",
    "Pendapatan Lain-lain",
    "Penerimaan Piutang",
    "Penambahan Modal",
    "Penerimaan Pinjaman / Utang",
]
DEFAULT_KAT_KELUAR = [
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
AKUN_NERACA = [
    "Penambahan Modal",
    "Penerimaan Pinjaman / Utang",
    "Pembayaran Utang / Cicilan",
    "Penerimaan Piutang",
    "Pemberian Piutang",
    "Pembelian Aset / Peralatan",
    "Prive / Penarikan Pribadi",
]


@st.cache_resource
def get_spreadsheet():
  raw_secret = st.secrets["gcp_service_account"]
  if isinstance(raw_secret, str):
    creds = json.loads(raw_secret, strict=False)
  else:
    creds = dict(raw_secret)
  if "private_key" in creds:
    creds["private_key"] = creds["private_key"].replace("\\n", "\n")
  gc = gspread.service_account_from_dict(creds)
  return gc.open("KasTerpadu_DB")


def get_ws_transaksi():
  sh = get_spreadsheet()
  ws = sh.sheet1
  baris_1 = ws.row_values(1)
  if not baris_1:
    ws.append_row(HEADER_KOLOM)
  elif baris_1 != HEADER_KOLOM:
    ws.insert_row(HEADER_KOLOM, index=1)
  return ws


def get_ws_pengaturan():
  sh = get_spreadsheet()
  try:
    ws = sh.worksheet("Pengaturan")
  except gspread.WorksheetNotFound:
    ws = sh.add_worksheet(title="Pengaturan", rows=100, cols=2)
    ws.append_row(["Tipe", "Nilai"])
    baris_awal = (
        [["Entitas", e] for e in DEFAULT_ENTITAS]
        + [["KatMasuk", k] for k in DEFAULT_KAT_MASUK]
        + [["KatKeluar", k] for k in DEFAULT_KAT_KELUAR]
    )
    ws.append_rows(baris_awal)
  return ws


def muat_semua_dari_gsheet():
  ws_tx = get_ws_transaksi()
  semua_baris = ws_tx.get_all_values()
  records = []
  for idx, row in enumerate(semua_baris):
    if idx == 0:
      continue
    if len(row) < 7:
      continue
    nom_str = str(row[6]).strip().replace("Rp", "").replace(".", "").replace(",", "").strip()
    if not nom_str.isdigit():
      continue
    bersih = {
        "Tanggal": str(row[0]).strip(),
        "Entitas": str(row[1]).strip() or "Pribadi",
        "Jenis": str(row[2]).strip(),
        "Kategori": str(row[3]).strip(),
        "Rincian": str(row[4]).strip(),
        "Jumlah": str(row[5]).strip() or "-",
        "Nominal": int(nom_str),
    }
    if bersih["Jenis"] in ["Pemasukan", "Pengeluaran"] and bersih["Nominal"] > 0:
      records.append(bersih)

  ws_cfg = get_ws_pengaturan()
  cfg_rows = ws_cfg.get_all_values()
  entitas = [
      str(r[1]).strip()
      for r in cfg_rows[1:]
      if len(r) >= 2 and str(r[0]).strip() == "Entitas" and str(r[1]).strip()
  ]
  kat_masuk = [
      str(r[1]).strip()
      for r in cfg_rows[1:]
      if len(r) >= 2 and str(r[0]).strip() == "KatMasuk" and str(r[1]).strip()
  ]
  kat_keluar = [
      str(r[1]).strip()
      for r in cfg_rows[1:]
      if len(r) >= 2 and str(r[0]).strip() == "KatKeluar" and str(r[1]).strip()
  ]

  if not entitas:
    entitas = list(DEFAULT_ENTITAS)
  if "Pribadi" not in entitas:
    entitas.insert(0, "Pribadi")
  for r in records:
    e_tx = r["Entitas"]
    if e_tx and e_tx not in entitas:
      entitas.append(e_tx)

  if not kat_masuk:
    kat_masuk = list(DEFAULT_KAT_MASUK)
  if not kat_keluar:
    kat_keluar = list(DEFAULT_KAT_KELUAR)

  return records, entitas, kat_masuk, kat_keluar


def simpan_pengaturan_gsheet(entitas, kat_masuk, kat_keluar):
  ws_cfg = get_ws_pengaturan()
  ws_cfg.clear()
  baris = (
      [["Tipe", "Nilai"]]
      + [["Entitas", e] for e in entitas]
      + [["KatMasuk", k] for k in kat_masuk]
      + [["KatKeluar", k] for k in kat_keluar]
  )
  ws_cfg.update(baris)


def simpan_data_gsheet(baris_dict):
  ws = get_ws_transaksi()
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


if "inisialisasi_cloud" not in st.session_state:
  try:
    tx, ent_list, km_list, kk_list = muat_semua_dari_gsheet()
    st.session_state.data_transaksi = tx
    st.session_state.daftar_entitas = ent_list
    st.session_state.kat_masuk = km_list
    st.session_state.kat_keluar = kk_list
    st.session_state.inisialisasi_cloud = True
  except Exception as e:
    st.error(f"Gagal terhubung ke Google Sheets KasTerpadu_DB: {e}")
    st.session_state.data_transaksi = []
    st.session_state.daftar_entitas = list(DEFAULT_ENTITAS)
    st.session_state.kat_masuk = list(DEFAULT_KAT_MASUK)
    st.session_state.kat_keluar = list(DEFAULT_KAT_KELUAR)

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
    if st.button("🤝 Bagi Hasil\n(Profit Sharing)", use_container_width=True):
      st.session_state.menu = "bagihasil"
      st.rerun()
  with c2:
    if st.button("📊 Laba Rugi\n(Untung / Rugi)", use_container_width=True):
      st.session_state.menu = "labarugi"
      st.rerun()
    if st.button("⚖️ Neraca\n(Aset, Utang, Modal)", use_container_width=True):
      st.session_state.menu = "neraca"
      st.rerun()
    if st.button("👷 Penggajian\n(Upah & Kasbon)", use_container_width=True):
      st.session_state.menu = "gaji"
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
    for col in HEADER_KOLOM:
      if col not in df.columns:
        df[col] = 0 if col == "Nominal" else ""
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

  with st.expander("⚙️ Kelola Usaha & Kategori (Tersimpan Permanen)"):
    a1, a2 = st.columns([3, 1])
    e_baru = a1.text_input(
        "Entitas", placeholder="Nama usaha baru...", label_visibility="collapsed"
    )
    if (
        a2.button("Tambah", key="ae", use_container_width=True)
        and e_baru.strip()
        and e_baru.strip() not in st.session_state.daftar_entitas
    ):
      st.session_state.daftar_entitas.append(e_baru.strip())
      try:
        simpan_pengaturan_gsheet(
            st.session_state.daftar_entitas,
            st.session_state.kat_masuk,
            st.session_state.kat_keluar,
        )
      except Exception as e:
        st.error(f"Gagal simpan pengaturan: {e}")
      st.rerun()

    hps_e = [e for e in st.session_state.daftar_entitas if e != "Pribadi"]
    if hps_e:
      b1, b2 = st.columns([3, 1])
      e_del = b1.selectbox(
          "DelE", hps_e, key="de", label_visibility="collapsed"
      )
      if b2.button("Hapus", key="bde", use_container_width=True):
        st.session_state.daftar_entitas.remove(e_del)
        try:
          simpan_pengaturan_gsheet(
              st.session_state.daftar_entitas,
              st.session_state.kat_masuk,
              st.session_state.kat_keluar,
          )
        except Exception as e:
          st.error(f"Gagal simpan pengaturan: {e}")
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
        and k_baru.strip()
        and k_baru.strip() not in lst_k
    ):
      lst_k.append(k_baru.strip())
      try:
        simpan_pengaturan_gsheet(
            st.session_state.daftar_entitas,
            st.session_state.kat_masuk,
            st.session_state.kat_keluar,
        )
      except Exception as e:
        st.error(f"Gagal simpan pengaturan: {e}")
      st.rerun()
    if len(lst_k) > 1:
      k3, k4 = st.columns([3, 1])
      k_del = k3.selectbox(
          "DelK", lst_k, key="dk", label_visibility="collapsed"
      )
      if k4.button("Hapus", key="bdk", use_container_width=True):
        lst_k.remove(k_del)
        try:
          simpan_pengaturan_gsheet(
              st.session_state.daftar_entitas,
              st.session_state.kat_masuk,
              st.session_state.kat_keluar,
          )
        except Exception as e:
          st.error(f"Gagal simpan pengaturan: {e}")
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
    df_lr = df[~df["Kategori"].isin(AKUN_NERACA)]
    pend = df_lr[df_lr["Jenis"] == "Pemasukan"]["Nominal"].sum()
    beban = df_lr[df_lr["Jenis"] == "Pengeluaran"]["Nominal"].sum()
    st.write(f"• Total Pendapatan: **Rp {pend:,.0f}**")
    st.write(f"• Total Beban: **Rp {beban:,.0f}**")
    st.success(f"💰 Laba / Surplus Bersih: **Rp {pend - beban:,.0f}**")

elif st.session_state.menu == "aruskas":
  btn_home()
  st.subheader("💸 Laporan Arus Kas")
  if not st.session_state.data_transaksi:
    st.info("Belum ada data transaksi.")
  else:
    df = pd.DataFrame(st.session_state.data_transaksi)
    kas = df.groupby(["Entitas", "Jenis"])["Nominal"].sum().unstack(fill_value=0)
    for col in ["Pemasukan", "Pengeluaran"]:
      if col not in kas.columns:
        kas[col] = 0
    kas["Arus Kas Bersih"] = kas["Pemasukan"] - kas["Pengeluaran"]
    st.dataframe(kas, use_container_width=True)

elif st.session_state.menu == "neraca":
  btn_home()
  st.subheader("⚖️ Laporan Neraca")
  if not st.session_state.data_transaksi:
    st.info("Belum ada data transaksi.")
  else:
    df = pd.DataFrame(st.session_state.data_transaksi)
    df_lr = df[~df["Kategori"].isin(AKUN_NERACA)]
    laba_ditahan = (
        df_lr[df_lr["Jenis"] == "Pemasukan"]["Nominal"].sum()
        - df_lr[df_lr["Jenis"] == "Pengeluaran"]["Nominal"].sum()
    )

    kas_tot = (
        df[df["Jenis"] == "Pemasukan"]["Nominal"].sum()
        - df[df["Jenis"] == "Pengeluaran"]["Nominal"].sum()
    )
    aset = df[df["Kategori"] == "Pembelian Aset / Peralatan"]["Nominal"].sum()
    piutang = (
        df[df["Kategori"] == "Pemberian Piutang"]["Nominal"].sum()
        - df[df["Kategori"] == "Penerimaan Piutang"]["Nominal"].sum()
    )
    utang = (
        df[df["Kategori"] == "Penerimaan Pinjaman / Utang"]["Nominal"].sum()
        - df[df["Kategori"] == "Pembayaran Utang / Cicilan"]["Nominal"].sum()
    )
    modal = (
        df[df["Kategori"] == "Penambahan Modal"]["Nominal"].sum()
        - df[df["Kategori"] == "Prive / Penarikan Pribadi"]["Nominal"].sum()
    )
    tot_aset = kas_tot + aset + piutang
    tot_pasiva = utang + modal + laba_ditahan

    n1, n2 = st.columns(2)
    with n1:
      st.markdown("**AKTIVA (Harta)**")
      st.write(f"• Kas & Setara Kas: **Rp {kas_tot:,.0f}**")
      st.write(f"• Aset / Peralatan: **Rp {aset:,.0f}**")
      st.write(f"• Piutang Usaha: **Rp {piutang:,.0f}**")
      st.info(f"**Total Aktiva: Rp {tot_aset:,.0f}**")
    with n2:
      st.markdown("**PASIVA (Utang & Modal)**")
      st.write(f"• Utang / Pinjaman: **Rp {utang:,.0f}**")
      st.write(f"• Modal Bersih: **Rp {modal:,.0f}**")
      st.write(f"• Laba Ditahan: **Rp {laba_ditahan:,.0f}**")
      st.info(f"**Total Pasiva: Rp {tot_pasiva:,.0f}**")

elif st.session_state.menu == "bagihasil":
  btn_home()
  st.subheader("🤝 Perhitungan & Jurnal Bagi Hasil")

  opsi_usaha = [e for e in st.session_state.daftar_entitas if e != "Pribadi"]
  if not opsi_usaha:
    opsi_usaha = st.session_state.daftar_entitas

  ent_bh = st.selectbox("Pilih Unit Usaha", opsi_usaha)
  c_t1, c_t2 = st.columns(2)
  tgl_mulai = c_t1.date_input(
      "Dari Tanggal", value=date.today().replace(day=1)
  )
  tgl_akhir = c_t2.date_input("Sampai Tanggal", value=date.today())

  laba_bersih = 0
  if st.session_state.data_transaksi:
    df = pd.DataFrame(st.session_state.data_transaksi)
    df_u = df[
        (df["Entitas"] == ent_bh)
        & (df["Tanggal"] >= str(tgl_mulai))
        & (df["Tanggal"] <= str(tgl_akhir))
        & (~df["Kategori"].isin(AKUN_NERACA))
    ]
    pend_u = df_u[df_u["Jenis"] == "Pemasukan"]["Nominal"].sum()
    beban_u = df_u[df_u["Jenis"] == "Pengeluaran"]["Nominal"].sum()
    laba_bersih = int(pend_u - beban_u)

  st.info(f"💰 Laba Bersih **{ent_bh}** periode ini: **Rp {laba_bersih:,.0f}**")
  dasar_bagi = st.number_input(
      "Nominal Laba yang Dibagikan (Rp)",
      min_value=0,
      value=max(0, laba_bersih),
      step=50000,
  )

  jml_pihak = st.number_input(
      "Jumlah Pihak Penerima", min_value=2, max_value=5, value=2, step=1
  )
  daftar_pihak = []
  total_persen = 0

  for i in range(int(jml_pihak)):
    p1, p2 = st.columns([2, 1])
    default_nama = (
        "Pemodal / Owner"
        if i == 0
        else ("Pengelola" if i == 1 else f"Pihak {i+1}")
    )
    default_persen = (
        60
        if (jml_pihak == 2 and i == 0)
        else (40 if (jml_pihak == 2 and i == 1) else 0)
    )
    nama_p = p1.text_input(
        f"Nama Pihak {i+1}", value=default_nama, key=f"bh_n_{i}"
    )
    persen_p = p2.number_input(
        "Porsi (%)",
        min_value=0,
        max_value=100,
        value=default_persen,
        key=f"bh_p_{i}",
    )
    hak_rp = int(round(dasar_bagi * persen_p / 100))
    daftar_pihak.append((nama_p, persen_p, hak_rp))
    total_persen += persen_p

  st.divider()
  for nama_p, persen_p, hak_rp in daftar_pihak:
    st.write(f"• **{nama_p}** ({persen_p}%): **Rp {hak_rp:,.0f}**")

  if total_persen != 100:
    st.warning(
        f"Total persentase saat ini **{total_persen}%** (harus pas **100%**)."
    )
  elif dasar_bagi > 0:
    tgl_catat_bh = st.date_input(
        "Tanggal Pencatatan Jurnal", value=date.today(), key="tgl_bh_save"
    )
    if st.button(
        "💾 Catat Pembagian ke Jurnal", use_container_width=True, type="primary"
    ):
      try:
        with st.spinner("Menyimpan jurnal bagi hasil ke Google Sheets..."):
          for nama_p, persen_p, hak_rp in daftar_pihak:
            if hak_rp > 0:
              tx_bh = {
                  "Tanggal": str(tgl_catat_bh),
                  "Entitas": ent_bh,
                  "Jenis": "Pengeluaran",
                  "Kategori": "Prive / Penarikan Pribadi",
                  "Rincian": f"Bagi Hasil {ent_bh} - {nama_p} ({persen_p}%)",
                  "Jumlah": "1 paket",
                  "Nominal": hak_rp,
              }
              simpan_data_gsheet(tx_bh)
              st.session_state.data_transaksi.append(tx_bh)
        st.session_state.msg = (
            f"✅ Bagi hasil **{ent_bh}** sebesar **Rp {dasar_bagi:,.0f}**"
            " berhasil dicatat ke Jurnal!"
        )
        st.session_state.menu = "beranda"
        st.rerun()
      except Exception as e:
        st.error(f"Gagal menyimpan bagi hasil: {e}")

elif st.session_state.menu == "gaji":
  btn_home()
  st.subheader("👷 Penggajian & Upah Karyawan")

  c1, c2 = st.columns(2)
  tgl_gaji = c1.date_input("Tanggal Bayar", value=date.today())
  ent_gaji = c2.selectbox(
      "Unit Usaha", st.session_state.daftar_entitas, key="ent_gaji"
  )

  nama_karyawan = st.text_input(
      "Nama Karyawan / Tukang", placeholder="Contoh: Bang Rudi"
  )
  keterangan_periode = st.text_input(
      "Keterangan Periode / Kerja",
      placeholder="Contoh: Gaji Minggu 1 / Borongan Plafon",
  )

  g1, g2, g3 = st.columns(3)
  gaji_pokok = g1.number_input(
      "Gaji / Upah Pokok", min_value=0, value=0, step=50000
  )
  tunjangan = g2.number_input(
      "Bonus / Lembur", min_value=0, value=0, step=25000
  )
  potongan = g3.number_input(
      "Potongan Kasbon", min_value=0, value=0, step=25000
  )

  gaji_bersih = max(0, int(gaji_pokok + tunjangan - potongan))
  st.success(f"💵 Total Gaji Diterima (Take Home Pay): **Rp {gaji_bersih:,.0f}**")

  if st.button(
      "💾 Simpan Penggajian ke Jurnal", use_container_width=True, type="primary"
  ):
    if not nama_karyawan.strip():
      st.error("Isi nama karyawan terlebih dahulu.")
    elif gaji_bersih <= 0:
      st.error("Total gaji harus lebih dari Rp 0.")
    else:
      ket_tambahan = (
          f" ({keterangan_periode.strip()})" if keterangan_periode.strip() else ""
      )
      pot_info = f" [Pot. Kasbon Rp {potongan:,.0f}]" if potongan > 0 else ""
      tx_gaji = {
          "Tanggal": str(tgl_gaji),
          "Entitas": ent_gaji,
          "Jenis": "Pengeluaran",
          "Kategori": "Beban Gaji / Upah",
          "Rincian": f"Gaji {nama_karyawan.strip()}{ket_tambahan}{pot_info}",
          "Jumlah": "1 periode",
          "Nominal": gaji_bersih,
      }
      try:
        with st.spinner("Menyimpan penggajian ke Google Sheets..."):
          simpan_data_gsheet(tx_gaji)
        st.session_state.data_transaksi.append(tx_gaji)
        st.session_state.msg = (
            f"✅ Gaji **{nama_karyawan.strip()}** sebesar **Rp"
            f" {gaji_bersih:,.0f}** tersimpan ke Jurnal!"
        )
        st.session_state.menu = "beranda"
        st.rerun()
      except Exception as e:
        st.error(f"Gagal menyimpan penggajian: {e}")
