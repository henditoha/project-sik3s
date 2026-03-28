import os
import sys
import time
import platform
import shutil

# ==============================================================================
# KONFIGURASI NAMA APLIKASI (WAJIB SAMA DENGAN APP.PY)
# ==============================================================================
APP_NAME = "JawaraSystem"

# ==============================================================================
# LOGIKA PENCARIAN FILE LISENSI
# ==============================================================================
def get_license_path():
    """Mencari lokasi folder tersembunyi tempat lisensi disimpan."""
    if os.name == 'nt':
        # Windows: C:\Users\NamaUser\AppData\Roaming\JawaraSystem
        base_dir = os.getenv('APPDATA')
    else:
        # Mac/Linux: /home/user/.JawaraSystem
        base_dir = os.path.expanduser('~')
        # Tambah titik di depan untuk hidden folder di Linux/Mac
        if not APP_NAME.startswith('.'):
            return os.path.join(base_dir, '.' + APP_NAME)
            
    return os.path.join(base_dir, APP_NAME)

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

# ==============================================================================
# MAIN PROGRAM
# ==============================================================================
def main():
    clear_screen()
    print("="*60)
    print(f"   TOOL RESET LISENSI - {APP_NAME.upper()}")
    print("="*60)
    
    license_dir = get_license_path()
    license_file = os.path.join(license_dir, 'sys_config.dat')
    
    print(f"[*] Mencari data lisensi di sistem...")
    print(f"[*] Lokasi Target: {license_dir}")
    
    time.sleep(1) # Efek dramatis
    
    if os.path.exists(license_dir):
        print(f"[*] Folder ditemukan.")
        
        # Konfirmasi User
        print("-" * 60)
        confirm = input(f"[?] Yakin ingin MENGHAPUS lisensi & reset ke Trial? (Y/N): ").strip().upper()
        
        if confirm == 'Y':
            try:
                # Opsi 1: Hapus File Saja (Lebih Aman)
                if os.path.exists(license_file):
                    os.remove(license_file)
                    print(f"\n[OK] File lisensi 'sys_config.dat' BERHASIL DIHAPUS.")
                else:
                    print(f"\n[INFO] File lisensi tidak ditemukan, mungkin sudah bersih.")
                
                # Opsi 2: Hapus Folder Sampah (Opsional)
                # shutil.rmtree(license_dir) 
                # print(f"[OK] Folder konfigurasi dibersihkan.")
                
                print("\n[SUKSES] Aplikasi 'JawaraSystem' telah di-reset ke kondisi AWAL.")
                print("         Silakan buka aplikasi, status akan kembali ke Trial Hari-1.")
                
            except Exception as e:
                print(f"\n[ERROR] Gagal menghapus: {e}")
                print("         Pastikan aplikasi JawaraSystem sedang TIDAK BERJALAN.")
        else:
            print("\n[BATAL] Operasi dibatalkan oleh user.")
            
    else:
        print(f"\n[INFO] Data lisensi TIDAK DITEMUKAN di komputer ini.")
        print("       Aplikasi mungkin belum pernah dijalankan.")

    print("="*60)
    input("Tekan ENTER untuk keluar...")

if __name__ == "__main__":
    main()