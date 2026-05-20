# app_absen.py
import streamlit as st
import sqlite3
from datetime import datetime, timezone, timedelta
import pandas as pd

# ============ SET TIMEZONE JAKARTA (WIB) ============
# WIB = GMT+7
WIB = timezone(timedelta(hours=7))

def waktu_sekarang():
    """Dapatkan waktu sekarang dalam timezone WIB"""
    return datetime.now(WIB)

def tanggal_sekarang():
    return waktu_sekarang().strftime("%Y-%m-%d")

def jam_sekarang():
    return waktu_sekarang().strftime("%H:%M:%S")
# ====================================================

# Konfigurasi halaman
st.set_page_config(page_title="Absen Teman-Teman", page_icon="📋")

DB_FILE = 'absensi.db'

# Inisialisasi database
def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    c.execute('''CREATE TABLE IF NOT EXISTS teman
                 (id INTEGER PRIMARY KEY, nama TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS absensi
                 (id INTEGER PRIMARY KEY, nama TEXT,
                  tanggal TEXT, jam_masuk TEXT, jam_pulang TEXT,
                  status TEXT DEFAULT 'Hadir')''')
    
    c.execute("SELECT COUNT(*) FROM teman")
    if c.fetchone()[0] == 0:
        contoh = [('Ahmad Said',), ('Budi Santoso',), ('Citi Lestari',), 
                 ('Dani Mayer',), ('Eka Putri',)]
        c.executemany("INSERT INTO teman (nama) VALUES (?)", contoh)
    
    conn.commit()
    conn.close()

def get_all_teman():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT * FROM teman ORDER BY nama")
    data = c.fetchall()
    conn.close()
    return data

def absen_masuk(nama, status='Hadir'):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    today = tanggal_sekarang()
    jam = jam_sekarang()
    
    c.execute("SELECT * FROM absensi WHERE nama=? AND tanggal=?", (nama, today))
    if c.fetchone():
        conn.close()
        return False, "Sudah absen!"
    
    jam_masuk = jam if status == 'Hadir' else None
    c.execute("INSERT INTO absensi (nama, tanggal, jam_masuk, status) VALUES (?, ?, ?, ?)",
              (nama, today, jam_masuk, status))
    conn.commit()
    conn.close()
    return True, f"Absen {nama}: {status}"

def absen_pulang(nama):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    today = tanggal_sekarang()
    jam = jam_sekarang()
    
    c.execute("""UPDATE absensi SET jam_pulang=? WHERE nama=? AND tanggal=? AND jam_pulang IS NULL""",
              (jam, nama, today))
    conn.commit()
    conn.close()
    return True, f"Absen pulang {nama}: {jam}"

def get_status_hari_ini(nama, tanggal=None):
    if tanggal is None:
        tanggal = tanggal_sekarang()
    
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT jam_masuk, jam_pulang, status FROM absensi WHERE nama=? AND tanggal=?", 
              (nama, tanggal))
    result = c.fetchone()
    conn.close()
    return result

def get_rekap(tanggal=None):
    conn = sqlite3.connect(DB_FILE)
    if tanggal:
        df = pd.read_sql_query("SELECT * FROM absensi WHERE tanggal=? ORDER BY jam_masuk", 
                               conn, params=(tanggal,))
    else:
        df = pd.read_sql_query("SELECT * FROM absensi ORDER BY tanggal DESC, jam_masuk", conn)
    conn.close()
    return df

def tambah_teman(nama):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO teman (nama) VALUES (?)", (nama,))
    conn.commit()
    conn.close()

def hapus_teman(teman_id):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM teman WHERE id=?", (teman_id,))
    conn.commit()
    conn.close()

def hitung_keterlambatan(jam_masuk):
    try:
        if not jam_masuk or jam_masuk == 'None':
            return 0

        jam_masuk = str(jam_masuk)

        # Jika format HH:MM
        if len(jam_masuk) == 5:
            dt_masuk = datetime.strptime(jam_masuk, "%H:%M")

        # Jika format HH:MM:SS
        else:
            dt_masuk = datetime.strptime(jam_masuk, "%H:%M:%S")

        batas = datetime.strptime("07:00", "%H:%M")

        telat = (dt_masuk - batas).total_seconds() / 60

        return max(0, int(telat))

    except Exception:
        return 0

STATUS_CONFIG = {
    'Hadir': {'emoji': '✅', 'color': 'success'},
    'Izin': {'emoji': '📝', 'color': 'info'},
    'Sakit': {'emoji': '🤒', 'color': 'warning'},
    'Alfa': {'emoji': '❌', 'color': 'error'}
}

# Main App
def main():
    init_db()
    
    st.title("📋 Aplikasi Absen Teman-Teman")
    st.markdown("---")
    
    menu = st.sidebar.radio("Menu", 
        ["Absen Harian", "Tambah Teman", "Hapus Teman", "Rekapitulasi"])
    
    if menu == "Absen Harian":
        absen_harian()
    elif menu == "Tambah Teman":
        tambah_teman_baru()
    elif menu == "Hapus Teman":
        hapus_teman_baru()
    elif menu == "Rekapitulasi":
        rekapitulasi()

def absen_harian():
    st.header("📝 Absen Harian")
    
    col_tgl, col_jam = st.columns(2)
    with col_tgl:
        today = tanggal_sekarang()
        tanggal_pilih = st.date_input("Pilih Tanggal", datetime.strptime(today, "%Y-%m-%d"))
        tanggal_str = tanggal_pilih.strftime("%Y-%m-%d")
    
    with col_jam:
        st.write(f"**Jam:** {jam_sekarang()} (WIB)")
    
    st.markdown("---")
    
    teman_list = get_all_teman()
    
    if not teman_list:
        st.warning("Belum ada teman. Tambahkan di menu 'Tambah Teman'!")
        return
    
    status_hari = []
    for teman in teman_list:
        _, nama = teman
        status = get_status_hari_ini(nama, tanggal_str)
        status_hari.append((nama, status))
    
    total = len(teman_list)
    hadir = sum(1 for s in status_hari if s[1] and s[1][2] == 'Hadir')
    izin = sum(1 for s in status_hari if s[1] and s[1][2] == 'Izin')
    sakit = sum(1 for s in status_hari if s[1] and s[1][2] == 'Sakit')
    alfa = sum(1 for s in status_hari if s[1] and s[1][2] == 'Alfa')
    belum = total - (hadir + izin + sakit + alfa)
    
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1: st.metric("Hadir", hadir)
    with col2: st.metric("Izin", izin)
    with col3: st.metric("Sakit", sakit)
    with col4: st.metric("Alfa", alfa)
    with col5: st.metric("Belum", belum)
    
    st.markdown("---")
    
    # Tampilkan teman dengan nomor urut mulai dari 1
    for idx, teman in enumerate(teman_list, start=1):
        teman_id, nama = teman
        status_data = get_status_hari_ini(nama, tanggal_str)
        
        with st.container():
            col1, col2, col3, col4, col5, col6 = st.columns([1, 3, 1, 1, 1, 1])
            
            # Kolom 1: Nomor Urut
            with col1:
                st.write(f"**{idx}.**")
            
            # Kolom 2: Nama dan Status
            with col2:
                if status_data and status_data[2]:
                    status = status_data[2]
                    config = STATUS_CONFIG[status]
                    if status == 'Hadir':
                        st.success(f"{config['emoji']} {nama}")
                    elif status == 'Izin':
                        st.info(f"{config['emoji']} {nama}")
                    elif status == 'Sakit':
                        st.warning(f"{config['emoji']} {nama}")
                    elif status == 'Alfa':
                        st.error(f"{config['emoji']} {nama}")
                else:
                    st.error(f"⏸️ {nama}")
            
            # Kolom 3: Tombol Hadir
            with col3:
                if status_data and status_data[2]:
                    st.write("")
                    st.button("✅", key=f"hadir_{tanggal_str}_{nama}", disabled=True)
                else:
                    if st.button("✅", key=f"hadir_{tanggal_str}_{nama}"):
                        absen_masuk(nama, 'Hadir')
                        st.rerun()
            
            # Kolom 4: Tombol Izin
            with col4:
                if status_data and status_data[2]:
                    st.write("")
                    st.button("📝", key=f"izin_{tanggal_str}_{nama}", disabled=True)
                else:
                    if st.button("📝", key=f"izin_{tanggal_str}_{nama}"):
                        absen_masuk(nama, 'Izin')
                        st.rerun()
            
            # Kolom 5: Tombol Sakit
            with col5:
                if status_data and status_data[2]:
                    st.write("")
                    st.button("🤒", key=f"sakit_{tanggal_str}_{nama}", disabled=True)
                else:
                    if st.button("🤒", key=f"sakit_{tanggal_str}_{nama}"):
                        absen_masuk(nama, 'Sakit')
                        st.rerun()
            
            # Kolom 6: Tombol Alfa/Pulang
            with col6:
                if status_data and status_data[2] == 'Hadir' and not status_data[1]:
                    if st.button("🏠", key=f"pulang_{tanggal_str}_{nama}"):
                        absen_pulang(nama)
                        st.rerun()
                elif status_data and status_data[2] and status_data[2] != 'Hadir':
                    st.write("")
                    st.button("❌", key=f"alfa_{tanggal_str}_{nama}", disabled=True)
                elif not status_data or not status_data[2]:
                    if st.button("❌", key=f"alfa_{tanggal_str}_{nama}"):
                        absen_masuk(nama, 'Alfa')
                        st.rerun()
                else:
                    st.write("")
                    st.button("❌", key=f"alfa_{tanggal_str}_{nama}", disabled=True)
            
            st.markdown("---")

def tambah_teman_baru():
    st.header("➕ Tambah Teman Baru")
    
    with st.form("form_tambah"):
        nama_baru = st.text_input("Nama Teman")
        submit = st.form_submit_button("Tambah")
        
        if submit and nama_baru:
            tambah_teman(nama_baru)
            st.success(f"{nama_baru} berhasil ditambahkan!")
            st.rerun()
    
    st.markdown("---")
    st.subheader("👥 Daftar Teman")
    teman_list = get_all_teman()
    
    # Tampilkan dengan nomor urut mulai dari 1
    for idx, t in enumerate(teman_list, start=1):
        st.write(f"**{idx}.** {t[1]}")

def hapus_teman_baru():
    st.header("🗑️ Hapus Teman")
    
    teman_list = get_all_teman()
    
    if not teman_list:
        st.info("Belum ada teman.")
        return
    
    st.warning("⚠️ Pilih teman yang ingin dihapus:")
    st.markdown("---")
    
    # Tampilkan dengan nomor urut mulai dari 1
    for idx, teman in enumerate(teman_list, start=1):
        teman_id, nama = teman
        
        col1, col2 = st.columns([4, 1])
        with col1:
            st.write(f"**{idx}.** {nama}")
        with col2:
            if st.button(f"🗑️ Hapus", key=f"hapus_{teman_id}"):
                hapus_teman(teman_id)
                st.success(f"{nama} berhasil dihapus!")
                st.rerun()
        
        st.markdown("---")

def rekapitulasi():
    st.header("📊 Rekapitulasi")
    
    df = get_rekap()
    
    if df.empty:
        st.info("Belum ada data absen.")
        return
    
    tanggal_list = sorted(df['tanggal'].unique(), reverse=True)
    tanggal_pilih = st.selectbox("Pilih Tanggal", tanggal_list)
    
    df_filter = df[df['tanggal'] == tanggal_pilih].copy()
    
    # Tambah kolom No urut mulai dari 1
    df_filter.insert(0, 'No', range(1, len(df_filter) + 1))
    
    # Keterlambatan
    df_filter['jam_masuk'] = df_filter['jam_masuk'].astype(str)
    df_filter['Telat'] = df_filter['jam_masuk'].apply(lambda x: hitung_keterlambatan(x) if x else "-")
    
    total = len(df_filter)
    hadir = (df_filter['status'] == 'Hadir').sum()
    izin = (df_filter['status'] == 'Izin').sum()
    sakit = (df_filter['status'] == 'Sakit').sum()
    alfa = (df_filter['status'] == 'Alfa').sum()
    
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1: st.metric("Total", total)
    with col2: st.metric("Hadir", hadir)
    with col3: st.metric("Izin", izin)
    with col4: st.metric("Sakit", sakit)
    with col5: st.metric("Alfa", alfa)
    
    st.markdown("---")
    st.dataframe(df_filter, use_container_width=True)
    
    csv = df_filter.to_csv(index=False)
    st.download_button("📥 Download CSV", csv, f"absensi_{tanggal_pilih}.csv", "text/csv")

if __name__ == '__main__':
    main()