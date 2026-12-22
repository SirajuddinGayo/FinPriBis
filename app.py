from datetime import date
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
      st.session_state.data_transaksi.append({
          "Tanggal": str(tgl),
          "Entitas": ent,
          "Jenis": jns,
          "Kategori": kat,
          "Rincian": rincian,
          "Jumlah": jml,
          "Nominal": nom,
      })
      st.session_state.msg = (
          f"✅ Tersimpan: **{rincian}** ({jml}) — **Rp {nom:,.0f}** [{kat}]"
      )
      st.session_state.menu = "beranda"
      st.rerun()
    else:
      st.error("Nominal belum terbaca. Sertakan angka rupiah.")

  if st.session_state.data_transaksi:
    df_j = pd.DataFrame(st.session_state.data_transaksi)
    df_j["Nominal"] = df_j["Nominal"].apply(lambda x: f"Rp {x:,.0f}")
    st.dataframe(df_j, use_container_width=True, hide_index=True)

elif st.session_state.menu in ["labarugi", "aruskas", "neraca"]:
  btn_home()
  if not st.session_state.data_transaksi:
    st.info("Belum ada data transaksi di Jurnal Umum.")
  else:
    df = pd.DataFrame(st.session_state.data_transaksi)
    if st.session_state.menu == "labarugi":
      st.subheader("📊 Laporan Laba Rugi")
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
      st.write(f"• Total Beban: **Rp {beban:,.0f}**")
      st.success(f"💰 Laba / Surplus Bersih: **Rp {pend - beban:,.0f}**")

    elif st.session_state.menu == "aruskas":
      st.subheader("💸 Laporan Arus Kas")
      kas = (
          df.groupby(["Entitas", "Jenis"])["Nominal"].sum().unstack(fill_value=0)
      )
      for col in ["Pemasukan", "Pengeluaran"]:
        if col not in kas.columns:
          kas[col] = 0
      kas["Arus Kas Bersih"] = kas["Pemasukan"] - kas["Pengeluaran"]
      st.dataframe(kas, use_container_width=True)

    elif st.session_state.menu == "neraca":
      st.subheader("⚖️ Laporan Neraca")
      kas_tot = (
          df[df["Jenis"] == "Pemasukan"]["Nominal"].sum()
          - df[df["Jenis"] == "Pengeluaran"]["Nominal"].sum()
      )
      aset = df[df["Kategori"] == "Pembelian Aset / Peralatan"][
          "Nominal"
      ].sum()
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
      laba_ditahan = tot_aset - utang - modal
      c1, c2 = st.columns(2)
            c1.info(f"AKTIVA: Kas Rp {kas_tot:,.0f} | Piutang Rp {piutang:,.0f} | Aset Rp {aset:,.0f} | Total: Rp {tot_aset:,.0f}")
      c2.success(f"PASIVA: Utang Rp {utang:,.0f} | Modal Rp {modal:,.0f} | Laba Ditahan Rp {laba_ditahan:,.0f} | Total: Rp {utang + modal + laba_ditahan:,.0f}")
        
