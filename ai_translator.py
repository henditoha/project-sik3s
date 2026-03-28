from models import db, Pengkajian, NcpAiMapping

def get_patient_context(kd_kunjungan):
    """
    Versi Dinamis: Menggunakan tabel 'ncp_ai_mapping' sebagai otak penerjemah.
    Tidak ada lagi hardcode 'if sys > 140'.
    """
    
    # -----------------------------------------------------------
    # LANGKAH 1: BUKA KAMUS MAPPING (Hanya ambil yang aktif)
    # -----------------------------------------------------------
    # Kita ambil semua konfigurasi yang sudah Bapak set di database
    mappings = NcpAiMapping.query.filter_by(is_active=1).all()
    
    if not mappings:
        return "", "Mapping AI belum disetting oleh Admin."

    # Buat Dictionary untuk akses cepat: 
    # {'morse_cat': 'Status Risiko Jatuh', 'asm_sistole': 'Tekanan Darah Sistolik'}
    map_dict = {m.asm_db3_code: m.ai_label for m in mappings}
    
    # List kode yang valid untuk di-query
    valid_codes = list(map_dict.keys())

    # -----------------------------------------------------------
    # LANGKAH 2: AMBIL DATA PASIEN (Efisien Query)
    # -----------------------------------------------------------
    # Kita hanya mengambil baris data yang kodenya ada di dalam mapping
    raw_data = Pengkajian.query.filter(
        Pengkajian.kd_kunjungan == kd_kunjungan,
        Pengkajian.asm_db3.in_(valid_codes) 
    ).all()

    # -----------------------------------------------------------
    # LANGKAH 3: SUSUN NARASI & PEMICU
    # -----------------------------------------------------------
    context_list = []  # Untuk Vector Search AI (Kalimat lengkap)
    triggers = []      # Untuk ditampilkan ke User (Ringkasan)

    for item in raw_data:
        # Validasi: Pastikan valuenya tidak kosong/null/-
        val = item.asm_db4
        if val and str(val).strip() not in ['', '-', '0', 'null', 'None']:
            
            # Ambil Label Bahasa Manusia dari Mapping
            label_ai = map_dict.get(item.asm_db3, item.asm_db3)
            
            # FORMAT NARASI AI: "Tekanan Darah Sistolik: 160."
            # AI (MiniLM) sudah cukup pintar untuk tahu 160 itu tinggi tanpa kita beri logic > 140
            kalimat = f"{label_ai}: {val}."
            context_list.append(kalimat)
            
            # FORMAT TRIGGER USER: "TD Sistolik: 160"
            triggers.append(f"{label_ai}: {val}")

    # Gabungkan hasil
    full_text = " ".join(context_list)
    trigger_text = ", ".join(triggers)
    
    # Fallback jika data kosong
    if not full_text:
        return "", "Data pengkajian belum diisi sesuai mapping."
        
    return full_text, trigger_text