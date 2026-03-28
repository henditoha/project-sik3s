from app import app, db
from models import SdkiDb, SdkiGejalaRef, SlkiDb, SikiDb

def seed_data():
    with app.app_context():
        print("Mulai mengisi data SDKI, SLKI, SIKI...")

        # ==========================================
        # 1. DIAGNOSA: NYERI AKUT (D.0077) - WAJIB DI OK
        # ==========================================
        d_nyeri = SdkiDb(
            kd_sdki='D.0077',
            nama='Nyeri Akut',
            kategori='Psikologis',
            subkategori='Nyeri dan Kenyamanan',
            definisi='Pengalaman sensorik atau emosional yang berkaitan dengan kerusakan jaringan aktual atau fungsional, dengan onset mendadak atau lambat dan berintensitas ringan hingga berat yang berlangsung kurang dari 3 bulan.',
            user_create='System'
        )
        db.session.merge(d_nyeri)

        # Gejala Nyeri
        gejala_nyeri = [
            {'jenis': 'Mayor', 'kategori': 'Subjektif', 'gejala': 'Mengeluh nyeri'},
            {'jenis': 'Mayor', 'kategori': 'Objektif', 'gejala': 'Tampak meringis'},
            {'jenis': 'Mayor', 'kategori': 'Objektif', 'gejala': 'Bersikap protektif (mis. waspada, posisi menghindari nyeri)'},
            {'jenis': 'Mayor', 'kategori': 'Objektif', 'gejala': 'Gelisah'},
            {'jenis': 'Mayor', 'kategori': 'Objektif', 'gejala': 'Frekuensi nadi meningkat'},
            {'jenis': 'Mayor', 'kategori': 'Objektif', 'gejala': 'Sulit tidur'},
            {'jenis': 'Minor', 'kategori': 'Objektif', 'gejala': 'Tekanan darah meningkat'},
            {'jenis': 'Minor', 'kategori': 'Objektif', 'gejala': 'Pola napas berubah'},
        ]
        for g in gejala_nyeri:
            db.session.add(SdkiGejalaRef(kd_sdki='D.0077', **g, user_create='System'))

        # SLKI Nyeri
        l_nyeri = SlkiDb(
            kd_slki='L.08066', # Kode Luaran
            kd_sdki='D.0077',  # Link ke SDKI
            nama='Tingkat Nyeri',
            ekspektasi='Menurun',
            definisi='1. Keluhan nyeri menurun\n2. Meringis menurun\n3. Sikap protektif menurun\n4. Gelisah menurun\n5. Kesulitan tidur menurun\n6. Frekuensi nadi membaik',
            user_create='System'
        )
        db.session.merge(l_nyeri)

        # SIKI Nyeri (Manajemen Nyeri)
        # INGAT: Sesuai request terakhir, SIKI nempel ke SDKI, tapi kolom PK-nya bernama 'kd_slki' (berisi I.xxxxx)
        i_nyeri = SikiDb(
            kd_slki='I.08238', # Kode Intervensi (disimpan di kolom kd_slki sesuai struktur tabel bapak)
            kd_sdki='D.0077',  # Link ke SDKI
            nama='Manajemen Nyeri',
            definisi='Mengidentifikasi dan mengelola pengalaman sensorik atau emosional yang berkaitan dengan kerusakan jaringan.',
            kategori='Observasi:\n- Identifikasi lokasi, karakteristik, durasi, frekuensi, kualitas, intensitas nyeri\n- Identifikasi skala nyeri\n\nTerapeutik:\n- Berikan teknik nonfarmakologis untuk mengurangi rasa nyeri (mis. TENS, hipnosis, akupresur, terapi musik)\n- Kontrol lingkungan yang memperberat rasa nyeri\n\nEdukasi:\n- Jelaskan penyebab, periode, dan pemicu nyeri\n- Jelaskan strategi meredakan nyeri\n\nKolaborasi:\n- Kolaborasi pemberian analgetik, jika perlu',
            user_create='System'
        )
        db.session.merge(i_nyeri)
        
        # SIKI Nyeri (Pemberian Analgesik)
        i_analgesik = SikiDb(
            kd_slki='I.08243', 
            kd_sdki='D.0077',
            nama='Pemberian Analgesik',
            definisi='Menyiapkan dan memberikan agen farmakologis untuk mengurangi atau menghilangkan rasa sakit.',
            kategori='Observasi:\n- Identifikasi riwayat alergi obat\n- Monitor tanda vital sebelum dan sesudah pemberian analgesik\n\nTerapeutik:\n- Dokumentasikan respons terhadap analgesik dan efek yang tidak diinginkan\n\nEdukasi:\n- Jelaskan efek terapi dan efek samping obat',
            user_create='System'
        )
        db.session.merge(i_analgesik)


        # ==========================================
        # 2. DIAGNOSA: ANSIETAS (D.0080) - PRE OP
        # ==========================================
        d_cemas = SdkiDb(
            kd_sdki='D.0080',
            nama='Ansietas',
            kategori='Psikologis',
            subkategori='Integritas Ego',
            definisi='Kondisi emosi dan pengalaman subjektif individu terhadap objek yang tidak jelas dan spesifik akibat antisipasi bahaya yang memungkinkan individu melakukan tindakan untuk menghadapi ancaman.',
            user_create='System'
        )
        db.session.merge(d_cemas)

        # Gejala Cemas
        gejala_cemas = [
            {'jenis': 'Mayor', 'kategori': 'Subjektif', 'gejala': 'Merasa bingung'},
            {'jenis': 'Mayor', 'kategori': 'Subjektif', 'gejala': 'Merasa khawatir dengan akibat dari kondisi yang dihadapi'},
            {'jenis': 'Mayor', 'kategori': 'Objektif', 'gejala': 'Tampak gelisah'},
            {'jenis': 'Mayor', 'kategori': 'Objektif', 'gejala': 'Tampak tegang'},
            {'jenis': 'Minor', 'kategori': 'Objektif', 'gejala': 'Frekuensi napas meningkat'},
            {'jenis': 'Minor', 'kategori': 'Objektif', 'gejala': 'Frekuensi nadi meningkat'},
            {'jenis': 'Minor', 'kategori': 'Objektif', 'gejala': 'Muka tampak pucat'},
        ]
        for g in gejala_cemas:
            db.session.add(SdkiGejalaRef(kd_sdki='D.0080', **g, user_create='System'))

        # SLKI Cemas
        l_cemas = SlkiDb(
            kd_slki='L.09093',
            kd_sdki='D.0080',
            nama='Tingkat Ansietas',
            ekspektasi='Menurun',
            definisi='1. Verbalisasi kebingungan menurun\n2. Verbalisasi khawatir akibat kondisi yang dihadapi menurun\n3. Perilaku gelisah menurun\n4. Perilaku tegang menurun',
            user_create='System'
        )
        db.session.merge(l_cemas)

        # SIKI Cemas (Reduksi Ansietas)
        i_reduksi = SikiDb(
            kd_slki='I.09314',
            kd_sdki='D.0080',
            nama='Reduksi Ansietas',
            definisi='Meminimalkan kondisi individu terhadap objek yang tidak jelas dan spesifik akibat antisipasi bahaya.',
            kategori='Observasi:\n- Identifikasi saat tingkat ansietas berubah\n- Monitor tanda-tanda ansietas\n\nTerapeutik:\n- Ciptakan suasana terapeutik untuk menumbuhkan kepercayaan\n- Temani pasien untuk mengurangi kecemasan\n\nEdukasi:\n- Jelaskan prosedur, termasuk sensasi yang mungkin dialami\n- Anjurkan keluarga untuk tetap bersama pasien',
            user_create='System'
        )
        db.session.merge(i_reduksi)


        # ==========================================
        # 3. DIAGNOSA: RISIKO INFEKSI (D.0142) - POST OP
        # ==========================================
        d_infeksi = SdkiDb(
            kd_sdki='D.0142',
            nama='Risiko Infeksi',
            kategori='Lingkungan',
            subkategori='Keamanan dan Proteksi',
            definisi='Berisiko mengalami peningkatan terserang organisme patogenik.',
            user_create='System'
        )
        db.session.merge(d_infeksi)

        # Faktor Risiko (Masuk ke Gejala di DB kita)
        faktor_resiko = [
            {'jenis': 'Faktor Risiko', 'kategori': '-', 'gejala': 'Efek prosedur invasif'},
            {'jenis': 'Faktor Risiko', 'kategori': '-', 'gejala': 'Peningkatan paparan organisme patogen lingkungan'},
            {'jenis': 'Faktor Risiko', 'kategori': '-', 'gejala': 'Ketidakadekuatan pertahanan tubuh primer (kerusakan integritas kulit)'},
        ]
        for g in faktor_resiko:
            db.session.add(SdkiGejalaRef(kd_sdki='D.0142', **g, user_create='System'))

        # SLKI Infeksi
        l_infeksi = SlkiDb(
            kd_slki='L.14137',
            kd_sdki='D.0142',
            nama='Tingkat Infeksi',
            ekspektasi='Menurun',
            definisi='1. Demam menurun\n2. Kemerahan menurun\n3. Nyeri menurun\n4. Bengkak menurun\n5. Kadar sel darah putih membaik',
            user_create='System'
        )
        db.session.merge(l_infeksi)

        # SIKI Infeksi (Pencegahan Infeksi)
        i_cegah = SikiDb(
            kd_slki='I.14539',
            kd_sdki='D.0142',
            nama='Pencegahan Infeksi',
            definisi='Mengidentifikasi dan menurunkan risiko terserang organisme patogenik.',
            kategori='Observasi:\n- Monitor tanda dan gejala infeksi lokal dan sistemik\n\nTerapeutik:\n- Batasi jumlah pengunjung\n- Cuci tangan sebelum dan sesudah kontak dengan pasien\n- Pertahankan teknik aseptik pada pasien berisiko tinggi\n\nEdukasi:\n- Jelaskan tanda dan gejala infeksi\n- Ajarkan cara mencuci tangan dengan benar',
            user_create='System'
        )
        db.session.merge(i_cegah)


        # ==========================================
        # 4. DIAGNOSA: HIPOTERMIA (D.0130) - PERIOPERATIF
        # ==========================================
        d_hipo = SdkiDb(
            kd_sdki='D.0130',
            nama='Hipotermia',
            kategori='Lingkungan',
            subkategori='Keamanan dan Proteksi',
            definisi='Suhu tubuh berada di bawah rentang normal tubuh.',
            user_create='System'
        )
        db.session.merge(d_hipo)

        gejala_hipo = [
            {'jenis': 'Mayor', 'kategori': 'Objektif', 'gejala': 'Kulit teraba dingin'},
            {'jenis': 'Mayor', 'kategori': 'Objektif', 'gejala': 'Menggigil'},
            {'jenis': 'Mayor', 'kategori': 'Objektif', 'gejala': 'Suhu tubuh di bawah nilai normal'},
            {'jenis': 'Minor', 'kategori': 'Objektif', 'gejala': 'Akrosianosis'},
            {'jenis': 'Minor', 'kategori': 'Objektif', 'gejala': 'Bradikardi'},
            {'jenis': 'Minor', 'kategori': 'Objektif', 'gejala': 'Kuku sianotik'},
        ]
        for g in gejala_hipo:
            db.session.add(SdkiGejalaRef(kd_sdki='D.0130', **g, user_create='System'))

        l_termo = SlkiDb(
            kd_slki='L.14134',
            kd_sdki='D.0130',
            nama='Termoregulasi',
            ekspektasi='Membaik',
            definisi='1. Menggigil menurun\n2. Suhu tubuh membaik\n3. Suhu kulit membaik',
            user_create='System'
        )
        db.session.merge(l_termo)

        i_hipo = SikiDb(
            kd_slki='I.14507',
            kd_sdki='D.0130',
            nama='Manajemen Hipotermia',
            definisi='Mengidentifikasi dan mengelola suhu tubuh di bawah rentang normal.',
            kategori='Observasi:\n- Monitor suhu tubuh\n- Identifikasi penyebab hipotermia (mis. terpapar suhu lingkungan rendah, pakaian tipis)\n\nTerapeutik:\n- Sediakan lingkungan yang hangat (mis. atur suhu ruangan)\n- Ganti pakaian basah\n- Lakukan penghangatan pasif (mis. selimut)\n- Lakukan penghangatan aktif eksternal (mis. kompres hangat, botol hangat)',
            user_create='System'
        )
        db.session.merge(i_hipo)


        # ==========================================
        # 5. DIAGNOSA: RISIKO PERDARAHAN (D.0012)
        # ==========================================
        d_darah = SdkiDb(
            kd_sdki='D.0012',
            nama='Risiko Perdarahan',
            kategori='Sirkulasi',
            subkategori='Fisiologis',
            definisi='Berisiko mengalami kehilangan darah baik internal (terjadi di dalam tubuh) maupun eksternal (terjadi hingga keluar tubuh).',
            user_create='System'
        )
        db.session.merge(d_darah)

        faktor_darah = [
            {'jenis': 'Faktor Risiko', 'kategori': '-', 'gejala': 'Aneurisma'},
            {'jenis': 'Faktor Risiko', 'kategori': '-', 'gejala': 'Gangguan koagulasi (mis. trombositopenia)'},
            {'jenis': 'Faktor Risiko', 'kategori': '-', 'gejala': 'Tindakan pembedahan'},
            {'jenis': 'Faktor Risiko', 'kategori': '-', 'gejala': 'Trauma'},
        ]
        for g in faktor_darah:
            db.session.add(SdkiGejalaRef(kd_sdki='D.0012', **g, user_create='System'))

        l_darah = SlkiDb(
            kd_slki='L.02017',
            kd_sdki='D.0012',
            nama='Tingkat Perdarahan',
            ekspektasi='Menurun',
            definisi='1. Kelembapan membran mukosa meningkat\n2. Hemoglobin membaik\n3. Hematokrit membaik\n4. Tekanan darah membaik',
            user_create='System'
        )
        db.session.merge(l_darah)

        i_darah = SikiDb(
            kd_slki='I.02067',
            kd_sdki='D.0012',
            nama='Pencegahan Perdarahan',
            definisi='Mengidentifikasi dan menurunkan risiko atau komplikasi akibat perdarahan.',
            kategori='Observasi:\n- Monitor tanda dan gejala perdarahan\n- Monitor nilai hematokrit/hemoglobin\n- Monitor koagulasi\n\nTerapeutik:\n- Pertahankan bed rest selama perdarahan aktif\n- Batasi tindakan invasif\n\nEdukasi:\n- Jelaskan tanda dan gejala perdarahan\n- Anjurkan meningkatkan asupan cairan',
            user_create='System'
        )
        db.session.merge(i_darah)

        db.session.commit()
        print("Data Seed Berhasil Dimasukkan! Silakan cek di menu Katalog.")

if __name__ == '__main__':
    seed_data()