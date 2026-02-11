import cv2
import mediapipe as mp
import csv
import os
import numpy as np

# --- SETUP AWAL ---
# Tentukan nama file penyimpanan
FILE_HURUF = 'data_huruf.csv'
FILE_KONTROL = 'data_kontrol.csv'

# Inisialisasi MediaPipe
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

# Deteksi 1 tangan saja saat perekaman agar fokus
hands = mp_hands.Hands(static_image_mode=False, max_num_hands=1, min_detection_confidence=0.5)

def init_csv(filename):
    if not os.path.exists(filename):
        with open(filename, mode='w', newline='') as f:
            writer = csv.writer(f)
            # Header: label + 63 titik koordinat (21 landmarks x 3 xyz)
            header = ['label']
            for i in range(21):
                header.extend([f'x{i}', f'y{i}', f'z{i}'])
            writer.writerow(header)

def run_collection():
    print("=== PROGRAM PENGUMPUL DATA SIBI ===")
    print("1. Rekam HURUF (Tangan Kiri -> Masuk ke data_huruf.csv)")
    print("2. Rekam KONTROL (Tangan Kanan -> Masuk ke data_kontrol.csv)")
    pilihan = input("Pilih Mode (1/2): ")

    if pilihan == '1':
        target_file = FILE_HURUF
        target_hand_type = 'Left' # MediaPipe mendeteksi 'Left' untuk tangan kiri di kamera (mirror)
        print("\nMODE: HURUF (Gunakan Tangan KIRI)")
    elif pilihan == '2':
        target_file = FILE_KONTROL
        target_hand_type = 'Right' # 'Right' untuk tangan kanan
        print("\nMODE: KONTROL (Gunakan Tangan KANAN)")
    else:
        print("Pilihan salah!")
        return

    # Buat file jika belum ada
    init_csv(target_file)

    label_input = input("Masukkan Nama Label (Contoh: A, B, atau ENTER, HAPUS): ").upper()
    print(f"\nSIAP MEREKAM label '{label_input}' ke file '{target_file}'")
    print("Instruksi: Tekan spasi terus menerus untuk merekam. Tekan 'Q' untuk selesai.")
    print("Tekan ENTER untuk memulai kamera...")
    input()

    cap = cv2.VideoCapture(0)
    counter = 0

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break
        
        # Mirror frame (agar seperti cermin)
        frame = cv2.flip(frame, 1)
        h, w, c = frame.shape
        
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb_frame)

        status_text = "Menunggu Tangan..."
        color_status = (0, 0, 255) # Merah

        if results.multi_hand_landmarks and results.multi_handedness:
            for hand_landmarks, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
                
                # Cek apakah tangan yang muncul sesuai mode (Kiri/Kanan)
                detected_hand = handedness.classification[0].label
                
                # Gambar kerangka tangan
                mp_drawing.draw_landmarks(
                    frame, hand_landmarks, mp_hands.HAND_CONNECTIONS,
                    mp_drawing_styles.get_default_hand_landmarks_style(),
                    mp_drawing_styles.get_default_hand_connections_style())

                # Logika Perekaman
                if detected_hand == target_hand_type:
                    status_text = f"SIAP REKAM: {label_input}"
                    color_status = (0, 255, 0) # Hijau
                    
                    # Simpan data jika tombol SPASI ditekan
                    keys = cv2.waitKey(1)
                    if keys == 32: # 32 adalah ASCII Spasi
                        row = [label_input]
                        # Normalisasi koordinat relatif terhadap wrist (opsional, tapi bagus)
                        # Di sini kita pakai koordinat raw dulu biar cepat (x,y,z)
                        for lm in hand_landmarks.landmark:
                            row.extend([lm.x, lm.y, lm.z])
                        
                        with open(target_file, mode='a', newline='') as f:
                            writer = csv.writer(f)
                            writer.writerow(row)
                        
                        counter += 1
                        print(f"Data tersimpan: {counter}")

                else:
                    status_text = f"SALAH TANGAN! Gunakan {target_hand_type}"
                    color_status = (0, 165, 255) # Oranye

        # Tampilkan UI Sederhana
        cv2.putText(frame, f"Label: {label_input} | Jumlah: {counter}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        cv2.putText(frame, status_text, (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color_status, 2)
        cv2.putText(frame, "Tahan SPASI utk Rekam, Q utk Keluar", (10, h-20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

        cv2.imshow('Perekam Data SIBI', frame)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    run_collection()