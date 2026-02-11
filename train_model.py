import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import pickle

def latih_model(nama_file_csv, nama_model_keluaran):
    print(f"\n--- SEDANG MELATIH: {nama_file_csv} ---")
    
    # 1. Baca Data
    try:
        df = pd.read_csv(nama_file_csv)
    except FileNotFoundError:
        print(f"ERROR: File {nama_file_csv} tidak ditemukan!")
        return None

    # Pisahkan Label (y) dan Data Koordinat (X)
    X = df.drop('label', axis=1) # Semua kolom kecuali label
    y = df['label']              # Kolom label saja

    # 2. Bagi data jadi Data Latih & Data Uji (agar kita tahu akurasinya)
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    # 3. Buat & Latih Model (Random Forest)
    model = RandomForestClassifier()
    model.fit(X_train, y_train)

    # 4. Cek Akurasi
    y_pred = model.predict(X_test)
    akurasi = accuracy_score(y_test, y_pred)
    print(f"Akurasi Model: {akurasi * 100:.2f}%")

    # 5. Simpan Model ke file .pkl
    with open(nama_model_keluaran, 'wb') as f:
        pickle.dump(model, f)
    
    print(f"Sukses! Model disimpan sebagai '{nama_model_keluaran}'")
    return model

if __name__ == "__main__":
    # Latih Model Huruf (Tangan Kiri)
    latih_model('data_huruf.csv', 'model_huruf.pkl')
    
    # Latih Model Kontrol (Tangan Kanan)
    latih_model('data_kontrol.csv', 'model_kontrol.pkl')
    
    print("\n=== PROSES TRAINING SELESAI ===")
    print("Sekarang Anda punya 2 otak AI: 'model_huruf.pkl' & 'model_kontrol.pkl'")