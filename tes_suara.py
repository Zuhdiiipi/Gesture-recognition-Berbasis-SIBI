from gtts import gTTS
import os
import pygame

print("Mencoba bicara...")
try:
    engine = pyttsx3.init()
    
    # Cek voice yang tersedia
    voices = engine.getProperty('voices')
    print(f"Jumlah suara tersedia: {len(voices)}")
    
    # Set properti
    engine.setProperty('rate', 150)
    engine.setProperty('volume', 1.0) # Volume maksimal
    
    # Coba Bicara
    engine.say("Halo, sistem suara berfungsi dengan baik.")
    engine.runAndWait()
    
    print("Selesai bicara.")
except Exception as e:
    print(f"ERROR: {e}")