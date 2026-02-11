import cv2
import mediapipe as mp
import pickle
import numpy as np
import pyttsx3
import threading
import time
from gtts import gTTS
import os
import pygame

# --- KONFIGURASI WARNA (BGR Format) ---
WARNA_BG = (30, 30, 30)         # Abu-abu Gelap (Background)
WARNA_HEADER = (100, 50, 0)     # Biru Navy (Header)
WARNA_TEXT = (255, 255, 255)    # Putih
WARNA_KOTAK = (50, 50, 50)      # Abu-abu Box
WARNA_GARIS = (200, 200, 200)   # Garis pemisah

# --- SETUP AWAL ---
print("Loading Model AI...")
try:
    with open('model_huruf.pkl', 'rb') as f:
        model_huruf = pickle.load(f)
    with open('model_kontrol.pkl', 'rb') as f:
        model_kontrol = pickle.load(f)
except:
    print("ERROR: Model .pkl tidak ditemukan! Pastikan sudah training.")
    exit()

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
hands = mp_hands.Hands(min_detection_confidence=0.7, min_tracking_confidence=0.5)

engine = pyttsx3.init()
engine.setProperty('rate', 150)

def bicara_thread(teks):
    """Menggunakan Suara Google (Internet Wajib Aktif)"""
    def run():
        try:
            # 1. Hapus file lama agar tidak bentrok
            if os.path.exists("suara_temp.mp3"):
                os.remove("suara_temp.mp3")
            
            # 2. Minta Google ubah teks jadi suara
            # lang='id' artinya Bahasa Indonesia
            tts = gTTS(text=teks, lang='id', slow=False)
            tts.save("suara_temp.mp3")
            
            # 3. Putar suara pakai Pygame
            pygame.mixer.init()
            pygame.mixer.music.load("suara_temp.mp3")
            pygame.mixer.music.play()
            
            # Tunggu sampai suara selesai
            while pygame.mixer.music.get_busy():
                continue
            
            pygame.mixer.quit()
        except Exception as e:
            print(f"Gagal bicara (Cek Internet): {e}")

    threading.Thread(target=run).start()
# --- VARIABEL STATE ---
kalimat_sekarang = ""
history_gestur = [] # Menyimpan riwayat huruf yang diketik
huruf_terdeteksi = "-"
status_kontrol = "DIAM"
last_action_time = 0
COOLDOWN_TIME = 1.0

# --- FUNGSI GAMBAR UI ---
def draw_ui_background(canvas, h, w):
    # 1. Background Total
    canvas[:] = WARNA_BG
    
    # 2. Header Atas
    cv2.rectangle(canvas, (0, 0), (w, 60), WARNA_HEADER, -1)
    cv2.putText(canvas, "SISTEM PENGENALAN GESTUR TANGAN (SIBI)", (w//2 - 250, 40), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, WARNA_TEXT, 2)

    # 3. Kotak Kamera (Border) - Kiri
    cv2.rectangle(canvas, (20, 80), (900, 620), WARNA_GARIS, 2)
    
    # 4. Sidebar Kanan (History)
    cv2.rectangle(canvas, (920, 80), (w-20, 350), WARNA_KOTAK, -1)
    cv2.rectangle(canvas, (920, 80), (w-20, 350), WARNA_GARIS, 2)
    cv2.rectangle(canvas, (920, 80), (w-20, 120), WARNA_HEADER, -1) # Header History
    cv2.putText(canvas, "History Gestur", (980, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.6, WARNA_TEXT, 1)

    # 5. Sidebar Kanan Bawah (Petunjuk)
    cv2.rectangle(canvas, (920, 370), (w-20, 620), WARNA_KOTAK, -1)
    cv2.rectangle(canvas, (920, 370), (w-20, 620), WARNA_GARIS, 2)
    cv2.rectangle(canvas, (920, 370), (w-20, 410), WARNA_HEADER, -1) # Header Petunjuk
    cv2.putText(canvas, "Petunjuk Penggunaan", (960, 400), cv2.FONT_HERSHEY_SIMPLEX, 0.6, WARNA_TEXT, 1)
    
    # Isi Petunjuk
    petunjuk = [
        "1. Kiri: Buat Huruf",
        "2. Kanan: Kontrol",
        "   - Jempol: Input",
        "   - 5 Jari: Hapus",
        "   - V Sign: Spasi",
        "   - Kepal: Diam"
    ]
    y_petunjuk = 440
    for p in petunjuk:
        cv2.putText(canvas, p, (930, y_petunjuk), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        y_petunjuk += 30

    # 6. Bar Bawah (Hasil)
    cv2.rectangle(canvas, (0, 640), (w, 720), (10, 10, 10), -1) # Hitam pekat
    cv2.putText(canvas, "Hasil Input:", (30, 680), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (150, 150, 150), 1)

# --- MAIN LOOP ---
# --- MAIN LOOP ---
cap = cv2.VideoCapture(0)

# === TAMBAHAN: SETTING FULLSCREEN ===
nama_window = 'Sistem Cerdas SIBI - UI Pameran'
cv2.namedWindow(nama_window, cv2.WINDOW_NORMAL)
cv2.setWindowProperty(nama_window, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)
# ====================================

# Set resolusi canvas (HD)
CANVAS_W, CANVAS_H = 1280, 720
canvas = np.zeros((CANVAS_H, CANVAS_W, 3), dtype="uint8")
# --- MAIN LOOP ---
while cap.isOpened():
    ret, frame = cap.read()
    if not ret: break

    # 1. Resize & Persiapan
    frame = cv2.flip(frame, 1)
    frame_resized = cv2.resize(frame, (880, 540)) 
    h_cam, w_cam, _ = frame_resized.shape
    rgb_frame = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
    results = hands.process(rgb_frame)

    # --- GAMBAR LAYOUT UI ---
    draw_ui_background(canvas, CANVAS_H, CANVAS_W)

    # --- RESET VARIABEL DETEKSI (Penting!) ---
    # Kita reset dulu setiap frame, biar gak nyangkut
    huruf_saat_ini = "-"     
    kontrol_saat_ini = "DIAM" 

    # --- FASE 1: MELIHAT (DETEKSI SAJA) ---
    if results.multi_hand_landmarks:
        for hand_landmarks in results.multi_hand_landmarks:
            mp_drawing.draw_landmarks(frame_resized, hand_landmarks, mp_hands.HAND_CONNECTIONS)
            
            # Ambil data koordinat
            data_aux = []
            x_values = []
            for lm in hand_landmarks.landmark:
                data_aux.extend([lm.x, lm.y, lm.z])
                x_values.append(lm.x)
            
            center_x = np.mean(x_values)

            # Cek Tangan Kiri (Huruf)
            if center_x < 0.5: 
                try:
                    prediction = model_huruf.predict([data_aux])
                    huruf_saat_ini = prediction[0]
                    # Visualisasi Huruf
                    cv2.putText(frame_resized, f"Huruf: {huruf_saat_ini}", 
                               (int(hand_landmarks.landmark[0].x * w_cam), int(hand_landmarks.landmark[0].y * h_cam)), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                except: pass

            # Cek Tangan Kanan (Kontrol)
            else: 
                try:
                    prediction = model_kontrol.predict([data_aux])
                    kontrol_saat_ini = prediction[0]
                    # Visualisasi Kontrol
                    warna = (0, 0, 255) # Merah
                    if kontrol_saat_ini == "ENTER": warna = (0, 255, 0) # Hijau
                    cv2.putText(frame_resized, f"Kontrol: {kontrol_saat_ini}", 
                               (int(hand_landmarks.landmark[0].x * w_cam), int(hand_landmarks.landmark[0].y * h_cam)), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1, warna, 2)
                except: pass

    # --- FASE 2: EKSEKUSI (SETELAH KEDUA TANGAN DILIHAT) ---
    # Logika ini sekarang DI LUAR loop tangan, jadi urutan tangan tidak masalah lagi.
    
    current_time = time.time()
    if current_time - last_action_time > COOLDOWN_TIME:
        
        # LOGIKA ENTER
        if kontrol_saat_ini == "ENTER" and huruf_saat_ini != "-":
            kalimat_sekarang += huruf_saat_ini
            history_gestur.append(huruf_saat_ini)
            bicara_thread(huruf_saat_ini.lower())
            last_action_time = current_time
        
        # LOGIKA SPASI
        # --- GANTI BAGIAN "LOGIKA SPASI" DENGAN INI ---
        # --- LOGIKA SPASI ---
        elif kontrol_saat_ini == "SPASI":
            kata_kata = kalimat_sekarang.strip().split(" ")
            kata_terakhir = kata_kata[-1] if kata_kata else ""
            
            if kata_terakhir != "":
                # PENTING: Tambahkan .lower() agar tidak dieja S-A-Y-A
                bicara_thread(kata_terakhir.lower()) 
            else:
                bicara_thread("Spasi")
            
            kalimat_sekarang += " "
            history_gestur.append("[SPASI]")
            last_action_time = current_time

        # LOGIKA HAPUS
        elif kontrol_saat_ini == "HAPUS":
            kalimat_sekarang = kalimat_sekarang[:-1]
            if history_gestur: history_gestur.pop()
            bicara_thread("Hapus")
            last_action_time = current_time

    # --- GABUNGKAN KAMERA KE CANVAS ---
    canvas[80:80+h_cam, 20:20+w_cam] = frame_resized

    # Gambar Garis & Teks Overlay
    cv2.line(canvas, (20 + w_cam//2, 80), (20 + w_cam//2, 80+h_cam), (255, 255, 255), 1)
    cv2.putText(canvas, "AREA HURUF (KIRI)", (40, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    cv2.putText(canvas, "AREA KONTROL (KANAN)", (20 + w_cam//2 + 20, 110), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)

    # Update Teks Hasil & History
    cv2.putText(canvas, kalimat_sekarang, (180, 690), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)
    
    y_hist = 150
    for item in history_gestur[-7:]: 
        cv2.putText(canvas, f"> {item}", (940, y_hist), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 1)
        y_hist += 30

    # Indikator Cooldown
    color_ind = (0, 255, 0) if time.time() - last_action_time > COOLDOWN_TIME else (0, 0, 255)
    cv2.circle(canvas, (w_cam, 680), 15, color_ind, -1)

    cv2.imshow('Sistem Cerdas SIBI - UI Pameran', canvas)
    
    key = cv2.waitKey(1) & 0xFF
    
    # Tekan 'Q' untuk Keluar
    if key == ord('q'):
        break
    
    # Tekan 'ENTER' di keyboard untuk Bicara Full Kalimat
    elif key == 13: # 13 adalah kode tombol Enter
        print("Membaca kalimat penuh...")
        if kalimat_sekarang.strip():
            bicara_thread(kalimat_sekarang)
        else:
            bicara_thread("Belum ada kalimat")

cap.release()
cv2.destroyAllWindows()