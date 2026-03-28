import hashlib

# PASTIKAN SALT INI SAMA PERSIS DENGAN YANG ADA DI APLIKASI KLIEN
SECRET_SALT = "Jawara_System_Super_Secure_V2_2026_Banten"

def generate_key():
    print("="*40)
    print("  JAWARA SYSTEM - KEY GENERATOR")
    print("="*40)
    
    while True:
        client_id = input("\nMasukkan Machine ID Klien (atau 'exit'): ").strip()
        if client_id.lower() == 'exit':
            break
            
        if not client_id:
            continue
            
        # Logika generate SAMA PERSIS dengan license_check.py
        raw_string = f"{client_id}{SECRET_SALT}FULL_VERSION"
        hashed = hashlib.sha256(raw_string.encode()).hexdigest().upper()
        activation_key = hashed[:16]
        
        print(f"\n>> KODE AKTIVASI UNTUK KLIEN:  {activation_key}")
        print("-" * 40)

if __name__ == "__main__":
    generate_key()