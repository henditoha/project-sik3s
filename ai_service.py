import pickle
import numpy as np
import os
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

class NCPRecommender:
    def __init__(self):
        self.model = None
        self.data_index = []
        self.vectors_matrix = None
        self.is_ready = False
        
        # Pastikan path ini benar mengarah ke static
        self.vector_file = os.path.join('static', 'ncp_vectors.pkl')
        
        self.load_resources()

    def load_resources(self):
        print("[AI] Memuat Model...")
        self.model = SentenceTransformer('all-MiniLM-L6-v2') 

        if not os.path.exists(self.vector_file):
            print(f"[AI] File {self.vector_file} belum ada. Silakan generate dulu.")
            return

        print(f"[AI] Membaca file {self.vector_file}...")
        try:
            with open(self.vector_file, 'rb') as f:
                self.data_index = pickle.load(f)
                
            if self.data_index:
                # Konversi list vektor ke numpy array biar cepat
                self.vectors_matrix = np.array([item['vector'] for item in self.data_index])
                self.is_ready = True
                print(f"[AI] Siap! {len(self.data_index)} diagnosa termuat.")
        except Exception as e:
            print(f"[AI] Error load file: {e}")

    def search(self, query_text, top_k=3):
        if not self.is_ready:
            return []

        # 1. Encode query user
        query_vector = self.model.encode([query_text])

        # 2. Hitung jarak (similarity)
        similarities = cosine_similarity(query_vector, self.vectors_matrix)[0]
        
        # 3. Urutkan dari yang paling mirip
        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = []
        for idx in top_indices:
            score = similarities[idx]
            if score > 0.25: # Ambang batas kemiripan
                item = self.data_index[idx]
                results.append({
                    'kd_sdki': item['kd_sdki'],
                    'nama': item['nama'],
                    'score': float(score)
                })
        return results

# --- PERBAIKAN DI SINI ---
# Ubah nama variabel dari 'ai_engine' menjadi 'ai_service'
# Agar sesuai dengan import di ncp.py
ai_service = NCPRecommender()