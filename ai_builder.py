import pickle
import os
import datetime
from sentence_transformers import SentenceTransformer
# INGAT: Jangan import app di sini (Circular Import)
from models import SdkiDb, SdkiGejalaRef, SlkiDb, SikiDb

class VectorBuilder:
    def __init__(self):
        # PERUBAHAN DI SINI: Tambahkan 'static/' di depan nama file
        self.vector_file = os.path.join('static', 'ncp_vectors.pkl')
        
        print("[BUILDER] Inisialisasi Model AI...")
        self.model = SentenceTransformer('all-MiniLM-L6-v2')

    def build_index(self):
        # Import app di dalam fungsi (Local Import) untuk hindari Circular Error
        from app import app 
        
        vector_data = []
        
        # Pastikan folder static ada (jaga-jaga)
        if not os.path.exists('static'):
            os.makedirs('static')

        with app.app_context():
            print("[BUILDER] Membaca Database SDKI...")
            sdki_list = SdkiDb.query.filter_by(is_deleted=0).all()
            
            for d in sdki_list:
                # --- A. MENYUSUN KONTEKS ---
                text_context = f"Diagnosa: {d.nama}. Definisi: {d.definisi}. "
                
                gejala_list = SdkiGejalaRef.query.filter_by(kd_sdki=d.kd_sdki).all()
                if gejala_list:
                    text_context += "Gejala: " + ", ".join([g.gejala for g in gejala_list]) + ". "
                
                slki_list = SlkiDb.query.filter_by(kd_sdki=d.kd_sdki).all()
                if slki_list:
                    text_context += "Luaran: " + ", ".join([l.nama for l in slki_list]) + ". "
                    
                siki_list = SikiDb.query.filter_by(kd_sdki=d.kd_sdki).all()
                if siki_list:
                    text_context += "Intervensi: " + ", ".join([i.nama for i in siki_list]) + "."

                # --- B. BUAT VEKTOR ---
                vector = self.model.encode(text_context)
                
                vector_data.append({
                    'kd_sdki': d.kd_sdki,
                    'nama': d.nama,
                    'vector': vector,
                    'context': text_context[:200]
                })

        # --- C. SIMPAN KE FOLDER STATIC ---
        print(f"[BUILDER] Menyimpan ke '{self.vector_file}'...")
        with open(self.vector_file, 'wb') as f:
            pickle.dump(vector_data, f)
            
        return len(vector_data)

    def get_info(self):
        if os.path.exists(self.vector_file):
            mod_time = os.path.getmtime(self.vector_file)
            tgl = datetime.datetime.fromtimestamp(mod_time).strftime('%d-%m-%Y %H:%M')
            try:
                with open(self.vector_file, 'rb') as f:
                    data = pickle.load(f)
                count = len(data)
                status = 'Siap'
            except:
                count = 0
                status = 'Rusak'
        else:
            tgl = "-"
            count = 0
            status = 'Belum Ada'
            
        return {'status': status, 'last_update': tgl, 'count': count}

ai_builder = VectorBuilder()