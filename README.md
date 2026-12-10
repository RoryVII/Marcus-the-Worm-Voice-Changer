<div align="center">

<img src="Logo.png" alt="Marcus Logo" width="115" />

# 🪱🔥 Marcus the Worm Voice Changer — By RA

**Artisanal Speech-to-Marcus Neural Narrator & Rock-Disliker Vocal Studio**  
*"Rigatoni pasta. We'll make some together."*

[![Download Latest Release](https://img.shields.io/badge/⬇_Download_.EXE-Latest_Release-F3A522?style=for-the-badge&labelColor=241811)](../../releases/latest)
[![Platform](https://img.shields.io/badge/Platform-Windows_10_%7C_11-C85A3B?style=for-the-badge&labelColor=241811)](#)
[![License: MIT](https://img.shields.io/badge/License-MIT-4B3424?style=for-the-badge&labelColor=241811)](LICENSE)
[![Buy Me A Coffee](https://img.shields.io/badge/☕_Buy_Me_A_Coffee%3F_:3-Support_RA-FFB73B?style=for-the-badge&labelColor=241811)](https://www.paypal.com/ncp/payment/VT3V6ALUF2UQA)

<br />

<img src="screenshot.png" alt="Marcus the Worm Voice Changer App Interface" width="920" />

</div>

---

## ✨ What Is This?

Ever wanted to complain about rocks, linguini noodles, or minor felonies in **Marcus the Worm's exact deadpan baritone voice**—no matter what your real voice sounds like?

Instead of using a muddy pitch-shifter that sounds different on everyone's microphone, **Marcus the Worm Voice Changer** uses a **Dual-Engine Speech-to-Marcus Pipeline**:
1. 🎙️ **Local AI Ears (`faster-whisper`)** listen to what you say in English and transcribe your exact words locally on your PC—completely ignoring your natural pitch, mic quality, or accent.
2. 🪱 **1:1 Authentic Marcus Narration** synthesizes your words from scratch in Marcus's literal storyteller voice, complete with deadpan pauses.
3. 🛡️ **Built-in Offline Vocoder Fallback** automatically kicks in with a 28-pole LPC Glottal-Pulse Vocoder if your Wi-Fi ever disconnects, so Marcus never goes silent!

---

## 🌟 Cozy Features

* 🔥 **Animated Campfire Stage (30 FPS)** — Watch Marcus glare at his sworn enemy (*suspicious rock*), dance during loading rituals, and **lip-sync in real time** when speaking!
* 🎯 **100% Identical Marcus Output for Everyone** — High voice, deep voice, quiet headset mic—every single human comes out sounding 100% like Marcus.
* 💾 **Auto-Saves `marcus_latest.wav`** — Every line you generate is automatically saved right next to the app so you can drag-and-drop it straight into Discord, soundboards, or video edits.
* ⚡ **Instant Splash Screen & Lazy Loading** — Pops up a cozy campfire splash card immediately while unpacking in a warm dark-espresso & golden-amber studio UI.
* ☕ **100% Free** — Free for everyone *(except **ROBERT** — YOU OWE ME A COFFEE!)*.

<div align="center">
  <img src="preview.png" alt="Marcus Instant Startup Splash Card" width="380" />
  <br />
  <sub><i>Instant startup splash banner while warming up the campfire!</i></sub>
</div>

---

## 🚀 Option 1: Easy Download (Standalone `.exe` — No Coding Needed!)

1. Head over to the **[Releases](../../releases/latest)** page on the right side of this repo.
2. Download **`Marcus the Worm Voice Changer - By RA.exe`**.
3. Double-click to launch, click **🎙 Record Voice**, speak your mind, and click **🔊 Play with Marcus Filter**!

> ### 🛡️ Important First-Launch Notes for Windows Users:
> * **Windows SmartScreen Popup:** Because this is an independent free app without a $300/yr Microsoft corporate certificate, Windows may show a blue *"Windows protected your PC"* box. Just click **`More info`** ➔ **`Run anyway`** (all source code is 100% open right here in this repo!).
> * **First-Run AI Setup (~140 MB):** On your very first launch, the app quietly caches the `faster-whisper` (`base.en`) speech-recognition model into your Windows `AppData\Local\RA_Marcus_Voice_Changer` folder in the background. Every launch after that is instant!

---

## 🐍 Option 2: Run from Python Source ("Normal Version")

Prefer running or tweaking the raw `.py` script yourself? Make sure you have **Python 3.10+** installed on Windows:

```bash
# 1. Clone this repository
git clone [https://github.com/RoryVII/Marcus-the-Worm-Voice-Changer.git](https://github.com/RoryVII/Marcus-the-Worm-Voice-Changer.git)
cd Marcus-the-Worm-Voice-Changer

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch the cozy campfire studio!
python marcus_voice_changer.py
```

### 🛠️ Compile Your Own `.exe`
```bash
pip install pyinstaller

python -m PyInstaller --noconsole --clean --onefile --splash "preview.png" --icon="Logo.ico" --add-data "Logo.png;." --add-data "Logo.ico;." --collect-all customtkinter --collect-all sounddevice --collect-all _sounddevice_data --collect-all soundfile --collect-all _soundfile_data --collect-all faster_whisper --collect-all ctranslate2 --collect-all tokenizers --collect-all miniaudio --exclude-module torch --exclude-module matplotlib --exclude-module pandas --name "Marcus the Worm Voice Changer - By RA" marcus_voice_changer.py
```

---

## ☕ Support My Journey!

Enjoying the app? If it made you or your friends laugh and you'd like to fuel future cozy apps & goofy projects, you can buy me a coffee right here:

<div align="center">

### 👉 [**Buy Me A Coffee? :3 (PayPal)**](https://www.paypal.com/ncp/payment/VT3V6ALUF2UQA) 👈

*Made with warmth, espresso, and extreme suspicion toward nearby rocks — **By RA (RoryVII)*** 🪱✨

</div>