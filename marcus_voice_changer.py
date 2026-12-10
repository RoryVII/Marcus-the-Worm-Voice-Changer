import os
import io
import re
import sys
import time
import math
import queue
import base64
import ctypes
import tempfile
import threading
import webbrowser
import multiprocessing
import tkinter as tk

# Fix for PyInstaller --noconsole where sys.stdout / sys.stderr are None
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

# Lightweight UI-only imports at startup so the window appears as fast as possible!
import numpy as np
from PIL import Image, ImageDraw
import customtkinter as ctk


# ==============================================================================
# CONFIGURATION & COZY ESPRESSO PALETTE (Public Release Edition)
# ==============================================================================
APP_TITLE = "Marcus the Worm Voice Changer - By RA"
APP_SUBTITLE = "Artisanal Speech-to-Marcus Neural Narrator & Rock-Disliker Studio"
PAYPAL_URL = "https://www.paypal.com/ncp/payment/VT3V6ALUF2UQA"
FOOTER_NOTE = "This app is free for everyone except ROBERT (YOU OWE ME A COFFEE!)"

DSP_SR = 44100
VOC_SR = 24000
WHISPER_SR = 16000
MARCUS_VOICE_ID = "en_male_narration"

PALETTE = {
    "bg_root": "#160F0A",
    "card_bg": "#241811",
    "card_inner": "#1B110B",
    "card_border": "#4B3424",
    "footer_bg": "#2B1B12",
    "footer_border": "#63412C",
    "text_cream": "#FFF8F0",
    "text_latte": "#B99E8A",
    "text_muted": "#937966",
    "coffee_gold": "#F3A522",
    "coffee_gold_hover": "#FFB73B",
    "coffee_gold_border": "#FAD384",
    "coffee_text": "#1D1209",
    "rec_idle": "#C85A3B",
    "rec_idle_hover": "#DD6948",
    "rec_active": "#E03B2B",
    "rec_active_hover": "#F24C3C",
    "rec_border": "#EB947B",
    "play_idle": "#E89B25",
    "play_idle_hover": "#F7AE3E",
    "play_busy": "#5C402B",
    "play_active": "#D47328",
    "play_active_hover": "#E68335",
}


# ==============================================================================
# LAZY HEAVY MODULE LOADER (Keeps GUI Startup Fast!)
# ==============================================================================
_AUDIO_READY = False
_AUDIO_LOCK = threading.Lock()
sd = None
sf = None
requests = None
miniaudio = None
butter = sosfilt = sosfiltfilt = lfilter = resample_poly = None
gaussian_filter1d = None


def ensure_audio_backends():
    """Loads heavy audio & DSP C-extensions on-demand after the GUI is already visible."""
    global _AUDIO_READY, sd, sf, requests, miniaudio
    global butter, sosfilt, sosfiltfilt, lfilter, resample_poly, gaussian_filter1d

    if _AUDIO_READY:
        return
    with _AUDIO_LOCK:
        if _AUDIO_READY:
            return
        import requests as _req
        import miniaudio as _ma
        import sounddevice as _sd
        import soundfile as _sf
        from scipy.signal import (
            butter as _butter,
            sosfilt as _sosfilt,
            sosfiltfilt as _sosfiltfilt,
            lfilter as _lfilter,
            resample_poly as _resample_poly,
        )
        from scipy.ndimage import gaussian_filter1d as _gf1d

        requests = _req
        miniaudio = _ma
        sd = _sd
        sf = _sf
        butter = _butter
        sosfilt = _sosfilt
        sosfiltfilt = _sosfiltfilt
        lfilter = _lfilter
        resample_poly = _resample_poly
        gaussian_filter1d = _gf1d
        _AUDIO_READY = True


# ==============================================================================
# WINDOWS TASKBAR, SPLASH CLOSER, PYINSTALLER RESOURCE & LOGO HELPERS
# ==============================================================================
def close_pyinstaller_splash():
    """Closes the instant PyInstaller splash logo right when our main window renders."""
    try:
        import pyi_splash  # Provided automatically by PyInstaller when built with --splash
        if pyi_splash.is_alive():
            pyi_splash.close()
    except Exception:
        pass


def set_windows_taskbar_appid():
    """Forces Windows 10/11 to show Logo.ico on the taskbar instead of the Python rocket."""
    if sys.platform.startswith("win"):
        try:
            appid = "ra.studio.marcustheworm.voicechanger.3.1"
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(appid)
        except Exception:
            pass


def resource_path(relative_path: str) -> str:
    """Finds bundled assets inside PyInstaller --onefile (_MEIPASS) or local script folder."""
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    elif getattr(sys, "frozen", False):
        base_path = os.path.dirname(sys.executable)
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)


def get_output_wav_path() -> str:
    """Returns a writable path for saving the latest Marcus recording."""
    try:
        if getattr(sys, "frozen", False):
            base_dir = os.path.dirname(sys.executable)
        else:
            base_dir = os.path.dirname(os.path.abspath(__file__))
        test_path = os.path.join(base_dir, "marcus_latest.wav")
        with open(test_path, "ab"):
            pass
        return test_path
    except Exception:
        return os.path.join(tempfile.gettempdir(), "marcus_latest.wav")


def get_whisper_cache_dir() -> str:
    """Stores the ~140MB faster-whisper model permanently in LocalAppData."""
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    path = os.path.join(base, "RA_Marcus_Voice_Changer", "whisper_cache")
    os.makedirs(path, exist_ok=True)
    return path


def build_worm_badge_image(size: int = 96) -> Image.Image:
    """Fallback drawn Marcus emblem if Logo.png isn't found."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    pad = max(2, size // 28)
    d.ellipse([pad, pad, size - pad, size - pad], fill="#2D1B10", outline="#F3A522", width=max(2, size // 28))
    inner = pad + max(4, size // 14)
    d.ellipse([inner, inner, size - inner, size - inner], fill="#1F130B")

    cx, cy = size // 2, size // 2
    s = size / 88.0
    d.ellipse([cx - 22 * s, cy - 16 * s, cx + 22 * s, cy + 26 * s], fill="#4B2813")
    d.ellipse([cx - 12 * s, cy + 2 * s, cx + 14 * s, cy + 28 * s], fill="#EB9E55")
    d.ellipse([cx - 10 * s, cy - 11 * s, cx + 11 * s, cy + 12 * s], fill="#F1AB65")
    d.ellipse([cx - 9 * s, cy - 23 * s, cx + 8 * s, cy - 3 * s], fill="#F6BA7A")

    d.ellipse([cx - 7 * s, cy - 26 * s, cx - 1 * s, cy - 20 * s], fill="#FFFDF8", outline="#2A180D", width=1)
    d.ellipse([cx + 1 * s, cy - 26 * s, cx + 7 * s, cy - 20 * s], fill="#FFFDF8", outline="#2A180D", width=1)
    d.ellipse([cx - 5 * s, cy - 24 * s, cx - 2 * s, cy - 21 * s], fill="#1A0E07")
    d.ellipse([cx + 3 * s, cy - 24 * s, cx + 6 * s, cy - 21 * s], fill="#1A0E07")
    d.rounded_rectangle([cx - 6 * s, cy - 11 * s, cx + 5 * s, cy - 8 * s], radius=2, fill="#5E2012")
    return img


def load_header_logo(size: int = 96) -> Image.Image:
    """Loads Logo.png cleanly with aspect-ratio padding; falls back to Logo.ico or drawn badge."""
    for filename in ("Logo.png", "Logo.ico"):
        path = resource_path(filename)
        if os.path.exists(path):
            try:
                img = Image.open(path).convert("RGBA")
                img.thumbnail((size, size), Image.Resampling.LANCZOS)
                canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
                offset = ((size - img.width) // 2, (size - img.height) // 2)
                canvas.paste(img, offset, img)
                return canvas
            except Exception:
                pass
    return build_worm_badge_image(size)


# ==============================================================================
# ENGINE 1 (PRIMARY): FASTER-WHISPER STT + EXACT "en_male_narration" MARCUS TTS
# ==============================================================================
_WHISPER_MODEL = None
_WHISPER_LOCK = threading.Lock()


def get_or_load_whisper(progress_cb=None):
    """Lazy-loads faster-whisper (base.en, int8 CPU) once and keeps it in RAM."""
    global _WHISPER_MODEL
    with _WHISPER_LOCK:
        if _WHISPER_MODEL is None:
            if progress_cb:
                progress_cb(0.16, "Waking up Marcus's AI ears (first launch caches ~140MB model)...")
            from faster_whisper import WhisperModel
            _WHISPER_MODEL = WhisperModel(
                "base.en",
                device="cpu",
                compute_type="int8",
                cpu_threads=max(2, min(6, (os.cpu_count() or 4))),
                download_root=get_whisper_cache_dir(),
            )
    return _WHISPER_MODEL


def transcribe_mic_to_text(audio_44k: np.ndarray, sr: int = DSP_SR) -> str:
    """Transcribes any human speaker's recording into clean English text with punctuation."""
    ensure_audio_backends()
    gcd = math.gcd(WHISPER_SR, sr)
    audio_16k = resample_poly(audio_44k, WHISPER_SR // gcd, sr // gcd).astype(np.float32)

    peak = float(np.max(np.abs(audio_16k)))
    if peak > 1e-5:
        audio_16k = (audio_16k / peak) * 0.90

    model = get_or_load_whisper()
    segments, _ = model.transcribe(
        audio_16k,
        language="en",
        beam_size=5,
        vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=350),
        condition_on_previous_text=False,
    )
    parts = [seg.text.strip() for seg in segments if seg.text and seg.text.strip()]
    full_text = " ".join(parts).strip()
    full_text = re.sub(r"\[.*?\]|\(.*?\)", "", full_text).strip()
    return full_text


def _split_text_for_tts(text: str, max_bytes: int = 260) -> list[str]:
    """Splits long speeches cleanly on sentence/clause punctuation under the 300-byte TTS limit."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    raw_sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks = []

    for sent in raw_sentences:
        sent = sent.strip()
        if not sent:
            continue
        if len(sent.encode("utf-8")) <= max_bytes:
            chunks.append(sent)
        else:
            clauses = re.split(r"(?<=[,;:])\s+", sent)
            cur = ""
            for cl in clauses:
                if len((cur + " " + cl).strip().encode("utf-8")) <= max_bytes:
                    cur = (cur + " " + cl).strip()
                else:
                    if cur:
                        chunks.append(cur)
                    if len(cl.encode("utf-8")) <= max_bytes:
                        cur = cl
                    else:
                        words = cl.split(" ")
                        cur = ""
                        for w in words:
                            if len((cur + " " + w).strip().encode("utf-8")) <= max_bytes:
                                cur = (cur + " " + w).strip()
                            else:
                                if cur:
                                    chunks.append(cur)
                                cur = w
            if cur:
                chunks.append(cur)

    return chunks


def _decode_mp3_bytes_to_44k(mp3_bytes: bytes) -> np.ndarray:
    """Decodes MP3 bytes in memory via miniaudio and resamples cleanly to 44.1 kHz mono."""
    ensure_audio_backends()
    decoded = miniaudio.decode(
        mp3_bytes,
        output_format=miniaudio.SampleFormat.FLOAT32,
        nchannels=1,
        sample_rate=DSP_SR,
    )
    return np.frombuffer(decoded.samples, dtype=np.float32).copy()


def _fetch_marcus_tts_chunk(chunk_text: str) -> bytes:
    """Requests the literal 'en_male_narration' (Marcus / Storyteller) voice across mirrors."""
    ensure_audio_backends()
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Content-Type": "application/json",
    }

    endpoints = [
        (
            "https://tiktok-tts.weilnet.workers.dev/api/generation",
            {"text": chunk_text, "voice": MARCUS_VOICE_ID},
            "data",
        ),
        (
            "https://gesserit.co/api/tiktok-tts",
            {"text": chunk_text, "voice": MARCUS_VOICE_ID},
            "base64",
        ),
    ]

    last_err = None
    for url, payload, key_hint in endpoints:
        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=9)
            if resp.status_code != 200:
                last_err = f"HTTP {resp.status_code} from {url}"
                continue

            ctype = resp.headers.get("Content-Type", "").lower()
            if "audio/" in ctype and len(resp.content) > 400:
                return resp.content

            js = resp.json()
            b64_str = (
                js.get(key_hint)
                or js.get("data")
                or js.get("base64")
                or js.get("audio")
            )
            if isinstance(b64_str, str) and len(b64_str) > 100:
                if "," in b64_str and b64_str.startswith("data:"):
                    b64_str = b64_str.split(",", 1)[1]
                raw = base64.b64decode(b64_str)
                if len(raw) > 300:
                    return raw
            last_err = f"Invalid payload from {url}: {js.get('error', 'empty audio')}"
        except Exception as exc:
            last_err = str(exc)

    raise RuntimeError(last_err or "All en_male_narration endpoints were unreachable.")


def generate_exact_marcus_tts(text: str, progress_cb=None) -> np.ndarray:
    """Generates full 44.1 kHz Marcus speech with deadpan pauses between sentences."""
    chunks = _split_text_for_tts(text)
    if not chunks:
        raise ValueError("No spoken words detected.")

    audio_parts = []
    pause_samples = np.zeros(int(0.16 * DSP_SR), dtype=np.float32)

    for idx, ch in enumerate(chunks):
        if progress_cb:
            frac = 0.52 + 0.40 * ((idx + 1) / len(chunks))
            progress_cb(frac, f'Marcus is narrating ({idx + 1}/{len(chunks)}): "{ch[:38]}..."')
        mp3_bytes = _fetch_marcus_tts_chunk(ch)
        seg_audio = _decode_mp3_bytes_to_44k(mp3_bytes)

        active = np.where(np.abs(seg_audio) > 0.006)[0]
        if active.size > 10:
            i0 = max(0, int(active[0]) - int(0.02 * DSP_SR))
            i1 = min(len(seg_audio), int(active[-1]) + int(0.04 * DSP_SR))
            seg_audio = seg_audio[i0:i1]

        audio_parts.append(seg_audio)
        if idx < len(chunks) - 1:
            audio_parts.append(pause_samples)

    out = np.concatenate(audio_parts, axis=0).astype(np.float32)
    peak = float(np.max(np.abs(out)))
    if peak > 1e-6:
        out = (out / peak) * 0.91
    return out


# ==============================================================================
# ENGINE 2 (OFFLINE FALLBACK): v2 LPC GLOTTAL-PULSE VOCODER (IF NO WI-FI)
# ==============================================================================
def _biquad_peaking_sos(freq_hz: float, gain_db: float, q: float, sr: int) -> np.ndarray:
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * freq_hz / sr
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)
    b0, b1, b2 = 1.0 + alpha * A, -2.0 * cos_w0, 1.0 - alpha * A
    a0, a1, a2 = 1.0 + alpha / A, -2.0 * cos_w0, 1.0 - alpha / A
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def _clean_and_gate_mic(audio: np.ndarray, sr: int) -> np.ndarray:
    ensure_audio_backends()
    if audio.size < 512:
        return audio.astype(np.float32)
    x = audio.astype(np.float64) - np.mean(audio)
    sos_hp = butter(4, 65.0 / (0.5 * sr), btype="high", output="sos")
    x = sosfiltfilt(sos_hp, x)

    hop, win = int(0.010 * sr), int(0.025 * sr)
    cs = np.concatenate(([0.0], np.cumsum(x * x)))
    starts = np.arange(0, max(1, len(x) - win), hop)
    rms_env = np.sqrt(np.maximum(1e-12, (cs[starts + win] - cs[starts]) / win))
    peak_rms = float(np.max(rms_env)) if rms_env.size > 0 else 0.0
    if peak_rms < 1e-4:
        return x.astype(np.float32)

    noise_floor = float(np.percentile(rms_env, 20))
    gate_thresh = max(noise_floor * 2.2, peak_rms * 0.032)
    active_idx = np.where(rms_env > gate_thresh)[0]
    if active_idx.size > 0:
        i0 = max(0, int(starts[active_idx[0]]) - int(0.10 * sr))
        i1 = min(len(x), int(starts[active_idx[-1]] + win) + int(0.16 * sr))
        if i1 - i0 > int(0.15 * sr):
            x = x[i0:i1]

    env_sample = np.sqrt(gaussian_filter1d(x * x, sigma=int(0.012 * sr)) + 1e-12)
    gate_gain = gaussian_filter1d(
        np.clip((env_sample - noise_floor * 1.35) / max(1e-6, gate_thresh * 0.95), 0.02, 1.0),
        sigma=int(0.014 * sr),
    )
    x *= gate_gain
    peak = float(np.max(np.abs(x)))
    return ((x / peak) * 0.88).astype(np.float32) if peak > 1e-5 else x.astype(np.float32)


def _offline_vocoder_fallback(audio: np.ndarray, sr: int = DSP_SR) -> np.ndarray:
    """Offline backup DSP vocoder used only if internet/TTS endpoints are offline."""
    ensure_audio_backends()
    clean = _clean_and_gate_mic(audio, sr)
    if clean.size < int(0.14 * sr):
        return clean

    gcd_in = math.gcd(VOC_SR, sr)
    x_24k = resample_poly(clean, VOC_SR // gcd_in, sr // gcd_in).astype(np.float64)
    x_tract = resample_poly(x_24k, 100, 88).astype(np.float64)
    pre_coeff = 0.94
    x_pre = lfilter([1.0, -pre_coeff], [1.0], x_tract)

    win_len, syn_hop = int(0.028 * VOC_SR), int(0.008 * VOC_SR)
    ana_win = np.hanning(win_len)
    total_syn_len = int(len(x_24k) * 1.08) + win_len * 2
    n_syn_frames = max(1, (total_syn_len - win_len) // syn_hop)
    u_norm = np.linspace(0.0, 1.0, n_syn_frames)

    f0_curve = 104.0 - 15.0 * u_norm - 21.0 * (u_norm ** 3.0)
    frame_centers = np.arange(n_syn_frames) * syn_hop + win_len // 2
    f0_samples = np.interp(np.arange(total_syn_len), frame_centers, f0_curve)

    cum_phase = np.cumsum(f0_samples / float(VOC_SR))
    p = cum_phase - np.floor(cum_phase)
    glottal = np.where(p < 0.34, np.sin(math.pi * p / 0.34) * 0.65, -1.2 * np.exp(-5.0 * (p - 0.34)))
    glottal -= gaussian_filter1d(glottal, sigma=int(0.025 * VOC_SR))
    glottal /= math.sqrt(float(np.mean(glottal * glottal)) + 1e-12)

    lpc_order = 26
    gamma_pows = 0.985 ** np.arange(lpc_order + 1)
    out_pre = np.zeros(total_syn_len, dtype=np.float64)
    ola_norm = np.zeros(total_syn_len, dtype=np.float64)
    max_start = max(1, len(x_pre) - win_len - 1)

    for m in range(n_syn_frames):
        ana_pos = int(round(u_norm[m] * max_start))
        frame = x_pre[ana_pos : ana_pos + win_len]
        if len(frame) < win_len:
            break
        w_frame = frame * ana_win
        ola_pos = m * syn_hop
        if float(np.mean(w_frame * w_frame)) < 1e-10:
            ola_norm[ola_pos : ola_pos + win_len] += ana_win
            continue

        F = np.fft.rfft(w_frame, n=2048)
        r = np.fft.irfft(F * np.conj(F), n=2048)[: lpc_order + 1]
        r[0] *= 1.004

        a = np.zeros(lpc_order + 1, dtype=np.float64)
        a[0] = 1.0
        E = float(r[0])
        for k in range(1, lpc_order + 1):
            lam = float(np.clip(-(float(r[k]) + float(np.dot(a[1:k], r[k - 1 : 0 : -1]))) / max(1e-11, E), -0.99, 0.99))
            a_prev = a[1:k].copy()
            if k > 1:
                a[1:k] = a_prev + lam * a_prev[::-1]
            a[k] = lam
            E *= 1.0 - lam * lam

        a_bw = a * gamma_pows
        residual = lfilter(a_bw, [1.0], frame)
        res_rms = math.sqrt(float(np.mean(residual * residual)) + 1e-12)
        zcr = float(np.mean(np.abs(np.diff(np.signbit(frame)))))
        v_w = float(np.clip((0.30 - zcr) / 0.18, 0.0, 1.0))

        g_seg = glottal[ola_pos : ola_pos + win_len]
        exc = v_w * (0.88 * g_seg + 0.12 * (residual / res_rms)) + (1.0 - v_w) * (residual / res_rms)
        exc *= res_rms / math.sqrt(float(np.mean(exc * exc)) + 1e-12)
        out_pre[ola_pos : ola_pos + win_len] += lfilter([1.0], a_bw, exc) * ana_win
        ola_norm[ola_pos : ola_pos + win_len] += ana_win

    valid = ola_norm > 1e-4
    out_pre[valid] /= ola_norm[valid]
    out_24k = lfilter([1.0], [1.0, -pre_coeff], out_pre)
    y = resample_poly(out_24k, sr // gcd_in, VOC_SR // gcd_in).astype(np.float64)
    y = sosfilt(_biquad_peaking_sos(98.0, 3.0, 1.1, sr), y)
    y = sosfilt(_biquad_peaking_sos(335.0, -3.2, 1.3, sr), y)
    peak = float(np.max(np.abs(y)))
    return ((y / peak) * 0.89).astype(np.float32) if peak > 1e-6 else y.astype(np.float32)


def run_speech_to_marcus_pipeline(audio: np.ndarray, sr: int = DSP_SR, progress_cb=None) -> tuple[np.ndarray, str, bool]:
    """Master Speech-to-Marcus pipeline with offline vocoder fallback."""
    def report(p: float, msg: str):
        if progress_cb:
            progress_cb(p, msg)

    report(0.10, "Marcus is listening carefully to what you just said...")
    ensure_audio_backends()
    get_or_load_whisper(progress_cb=report)

    report(0.32, "Transcribing your words (discarding human voice pitch)...")
    transcript = transcribe_mic_to_text(audio, sr)

    if not transcript:
        raise ValueError("Marcus couldn't hear clear words — speak a bit louder and try again!")

    report(0.50, f'Heard: "{transcript[:46]}" — summoning real Marcus voice...')
    try:
        marcus_audio = generate_exact_marcus_tts(transcript, progress_cb=report)
        report(1.0, "100% Authentic Marcus ready!")
        return marcus_audio, transcript, True
    except Exception:
        report(0.75, "Offline mode detected — engaging local Marcus LPC Vocoder...")
        fallback_audio = _offline_vocoder_fallback(audio, sr)
        report(1.0, "Offline Marcus Vocoder ready!")
        return fallback_audio, transcript, False


# ==============================================================================
# COZY GUI APPLICATION
# ==============================================================================
class MarcusVoiceChangerApp(ctk.CTk):
    def __init__(self):
        set_windows_taskbar_appid()  # Must run before super().__init__() for Windows taskbar icon
        super().__init__()

        ctk.set_appearance_mode("dark")
        self.title(APP_TITLE)

        # Wider 1100x660 default window so the entire header + Buy Me A Coffee fits comfortably!
        win_w, win_h = 1100, 660
        scr_w = self.winfo_screenwidth()
        scr_h = self.winfo_screenheight()
        pos_x = max(20, (scr_w - win_w) // 2)
        pos_y = max(20, (scr_h - win_h) // 2 - 20)
        self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.minsize(1020, 620)
        self.configure(fg_color=PALETTE["bg_root"])

        # Apply Logo.ico & Logo.png to window title bar + Windows taskbar
        self._apply_window_icons()
        self.after(250, self._apply_window_icons)

        # App State
        self.state_mode = "idle"  # "idle" | "recording" | "loading" | "playing"
        self.raw_audio = None
        self.raw_sr = DSP_SR
        self.filtered_audio = None
        self.last_transcript = ""
        self.is_dirty = False

        # Audio Streams & Real-Time Animation Envelopes
        self.rec_stream = None
        self.rec_chunks = []
        self.rec_start_time = 0.0
        self.current_mic_rms = 0.0

        self.play_stream = None
        self.play_pos = 0
        self.current_play_rms = 0.0

        # Loading Animation State
        self.loading_progress = 0.0
        self.dsp_progress = 0.0
        self.loading_start_time = 0.0
        self.loading_stage_text = "Marcus is glaring at a nearby rock..."
        self.worker_queue = queue.Queue()

        # Public-ready Idle Marcus Quotes (with Rory coffee line!)
        self.idle_quotes = [
            '"I don\'t like this rock."',
            '"Rory is addicted to coffee..."',
            '"My tummy\'s got the rumbles."',
            '"Rigatoni pasta. We\'ll make some together."',
            '"I will now ascend vertically."',
            '"Oh, how those linguini noodles make me smile."',
        ]
        self.quote_override = None
        self.quote_override_until = 0.0
        self.anim_t = 0.0

        self._build_layout()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Force initial window paint, immediately close PyInstaller splash, then warm up heavy libraries!
        self.update_idletasks()
        close_pyinstaller_splash()
        self.after(150, lambda: threading.Thread(target=self._background_warmup, daemon=True).start())
        self.after(33, self._animate_tick)

    def _background_warmup(self):
        try:
            ensure_audio_backends()
            get_or_load_whisper()
        except Exception:
            pass

    @staticmethod
    def _pil_to_png_bytes(img: Image.Image) -> bytes:
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    def _apply_window_icons(self):
        """Sets both Logo.ico (Windows taskbar/title bar) and Logo.png fallback."""
        ico_path = resource_path("Logo.ico")
        used_ico = False

        if sys.platform.startswith("win") and os.path.exists(ico_path):
            try:
                self.iconbitmap(default=ico_path)
                self.wm_iconbitmap(ico_path)
                used_ico = True
            except Exception:
                pass

        if not used_ico:
            try:
                pil_icon = load_header_logo(64)
                self._tk_icon = tk.PhotoImage(data=self._pil_to_png_bytes(pil_icon))
                self.wm_iconphoto(True, self._tk_icon)
            except Exception:
                pass

    # --------------------------------------------------------------------------
    # UI LAYOUT (Spacious 1100px Header + Clipping-Proof Left Alignment)
    # --------------------------------------------------------------------------
    def _build_layout(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # 1. TOP HEADER CARD
        header_card = ctk.CTkFrame(
            self,
            fg_color=PALETTE["card_bg"],
            border_width=1,
            border_color=PALETTE["card_border"],
            corner_radius=16,
        )
        header_card.grid(row=0, column=0, padx=22, pady=(18, 10), sticky="ew")
        header_card.grid_columnconfigure(1, weight=1)

        header_pil = load_header_logo(104)
        self._header_logo_ctk = ctk.CTkImage(
            light_image=header_pil,
            dark_image=header_pil,
            size=(50, 50),
        )
        badge_lbl = ctk.CTkLabel(header_card, image=self._header_logo_ctk, text="")
        badge_lbl.grid(row=0, column=0, rowspan=2, padx=(18, 14), pady=15)

        title_box = ctk.CTkFrame(header_card, fg_color="transparent")
        title_box.grid(row=0, column=1, rowspan=2, padx=(0, 12), pady=14, sticky="ew")

        ctk.CTkLabel(
            title_box,
            text=APP_TITLE,
            anchor="w",
            justify="left",
            font=ctk.CTkFont(family="Segoe UI", size=20, weight="bold"),
            text_color=PALETTE["text_cream"],
        ).pack(fill="x", anchor="w")

        ctk.CTkLabel(
            title_box,
            text=APP_SUBTITLE,
            anchor="w",
            justify="left",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=PALETTE["text_latte"],
        ).pack(fill="x", anchor="w", pady=(1, 0))

        coffee_box = ctk.CTkFrame(header_card, fg_color="transparent")
        coffee_box.grid(row=0, column=2, rowspan=2, padx=(8, 18), pady=14, sticky="e")

        ctk.CTkLabel(
            coffee_box,
            text="Enjoying the app? If you'd like to\nsupport my journey, you can right here  ──────►",
            font=ctk.CTkFont(family="Segoe UI", size=11, slant="italic"),
            text_color=PALETTE["text_latte"],
            justify="right",
        ).pack(side="left", padx=(0, 12))

        ctk.CTkButton(
            coffee_box,
            text="Buy Me A Coffee? :3",
            width=166,
            height=40,
            corner_radius=20,
            fg_color=PALETTE["coffee_gold"],
            hover_color=PALETTE["coffee_gold_hover"],
            border_width=2,
            border_color=PALETTE["coffee_gold_border"],
            text_color=PALETTE["coffee_text"],
            font=ctk.CTkFont(family="Segoe UI", size=13, weight="bold"),
            command=lambda: webbrowser.open(PAYPAL_URL),
        ).pack(side="left")

        # 2. CENTER ANIMATED CAMPFIRE & MARCUS STAGE CARD
        stage_card = ctk.CTkFrame(
            self,
            fg_color=PALETTE["card_bg"],
            border_width=1,
            border_color=PALETTE["card_border"],
            corner_radius=16,
        )
        stage_card.grid(row=1, column=0, padx=22, pady=8, sticky="nsew")
        stage_card.grid_columnconfigure(0, weight=1)
        stage_card.grid_rowconfigure(0, weight=1)

        canvas_wrap = ctk.CTkFrame(
            stage_card,
            fg_color=PALETTE["card_inner"],
            border_width=1,
            border_color="#382519",
            corner_radius=12,
        )
        canvas_wrap.grid(row=0, column=0, padx=14, pady=(14, 10), sticky="nsew")
        canvas_wrap.grid_columnconfigure(0, weight=1)
        canvas_wrap.grid_rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(
            canvas_wrap,
            bg=PALETTE["card_inner"],
            highlightthickness=0,
            bd=0,
        )
        self.canvas.grid(row=0, column=0, padx=4, pady=4, sticky="nsew")

        self.status_lbl = ctk.CTkLabel(
            stage_card,
            text="Ready by the campfire  •  Anyone can record in English and come out 100% pure Marcus!",
            font=ctk.CTkFont(family="Segoe UI", size=12),
            text_color=PALETTE["text_latte"],
        )
        self.status_lbl.grid(row=1, column=0, padx=16, pady=(0, 12))

        # 3. TWO-BUTTON HERO CONTROL CARD (Universal Windows 10/11 Icons!)
        controls_card = ctk.CTkFrame(
            self,
            fg_color=PALETTE["card_bg"],
            border_width=1,
            border_color=PALETTE["card_border"],
            corner_radius=16,
        )
        controls_card.grid(row=2, column=0, padx=22, pady=8, sticky="ew")
        controls_card.grid_columnconfigure((0, 1), weight=1, uniform="btns")

        self.record_btn = ctk.CTkButton(
            controls_card,
            text="🎙   Record Voice",
            height=58,
            corner_radius=14,
            fg_color=PALETTE["rec_idle"],
            hover_color=PALETTE["rec_idle_hover"],
            border_width=2,
            border_color=PALETTE["rec_border"],
            text_color=PALETTE["text_cream"],
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            command=self._on_record_clicked,
        )
        self.record_btn.grid(row=0, column=0, padx=(16, 9), pady=16, sticky="ew")

        self.play_btn = ctk.CTkButton(
            controls_card,
            text="🔊   Play with Marcus Filter",
            height=58,
            corner_radius=14,
            fg_color=PALETTE["play_idle"],
            hover_color=PALETTE["play_idle_hover"],
            border_width=2,
            border_color=PALETTE["coffee_gold_border"],
            text_color=PALETTE["coffee_text"],
            font=ctk.CTkFont(family="Segoe UI", size=16, weight="bold"),
            command=self._on_play_clicked,
        )
        self.play_btn.grid(row=0, column=1, padx=(9, 16), pady=16, sticky="ew")

        # 4. ROBERT FOOTER BANNER
        footer_card = ctk.CTkFrame(
            self,
            fg_color=PALETTE["footer_bg"],
            border_width=1,
            border_color=PALETTE["footer_border"],
            corner_radius=12,
        )
        footer_card.grid(row=3, column=0, padx=22, pady=(6, 18), sticky="ew")

        ctk.CTkLabel(
            footer_card,
            text=f"☕  {FOOTER_NOTE}",
            font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
            text_color="#F8C471",
        ).pack(padx=16, pady=9)

    # --------------------------------------------------------------------------
    # RECORDING & PLAYBACK ACTIONS
    # --------------------------------------------------------------------------
    def _say_bubble(self, text: str, duration: float = 3.2):
        self.quote_override = text
        self.quote_override_until = time.time() + duration

    def _on_record_clicked(self):
        if self.state_mode == "loading":
            return
        if self.state_mode == "playing":
            self._stop_playback()

        if self.state_mode != "recording":
            self._start_recording()
        else:
            self._stop_recording()

    def _start_recording(self):
        ensure_audio_backends()
        try:
            dev_info = sd.query_devices(kind="input")
            in_sr = int(dev_info.get("default_samplerate", DSP_SR)) or DSP_SR
        except Exception:
            in_sr = DSP_SR

        self.raw_sr = in_sr
        self.rec_chunks = []
        self.current_mic_rms = 0.0

        def rec_callback(indata, frames, time_info, status):
            chunk = indata[:, 0].copy()
            self.rec_chunks.append(chunk)
            self.current_mic_rms = float(np.sqrt(np.mean(chunk * chunk) + 1e-12))

        try:
            self.rec_stream = sd.InputStream(
                samplerate=in_sr,
                channels=1,
                dtype="float32",
                callback=rec_callback,
            )
            self.rec_stream.start()
        except Exception as exc:
            self._say_bubble('"Microphone error, Robert..."', 4.0)
            self.status_lbl.configure(text=f"Could not open microphone: {exc}")
            return

        self.state_mode = "recording"
        self.rec_start_time = time.time()
        self.record_btn.configure(
            text="⏹   Stop Recording (0.0s)",
            fg_color=PALETTE["rec_active"],
            hover_color=PALETTE["rec_active_hover"],
        )
        self.play_btn.configure(state="disabled")
        self.status_lbl.configure(
            text="Recording... Say anything in English, then click 'Stop Recording'!"
        )

    def _stop_recording(self):
        ensure_audio_backends()
        if self.rec_stream is not None:
            try:
                self.rec_stream.stop()
                self.rec_stream.close()
            except Exception:
                pass
            self.rec_stream = None

        self.current_mic_rms = 0.0
        self.state_mode = "idle"
        self.record_btn.configure(
            text="🎙   Record Voice",
            fg_color=PALETTE["rec_idle"],
            hover_color=PALETTE["rec_idle_hover"],
        )
        self.play_btn.configure(state="normal")

        if not self.rec_chunks:
            self.status_lbl.configure(text="No audio captured — try recording again!")
            return

        captured = np.concatenate(self.rec_chunks, axis=0).astype(np.float32)
        dur = len(captured) / float(self.raw_sr)
        if dur < 0.25 or float(np.max(np.abs(captured))) < 1e-4:
            self._say_bubble('"Too quiet... speak up, Robert."', 3.5)
            self.status_lbl.configure(
                text="That clip was super short or silent — hold closer to the mic and record again!"
            )
            return

        if self.raw_sr != DSP_SR:
            gcd = math.gcd(DSP_SR, self.raw_sr)
            captured = resample_poly(captured, DSP_SR // gcd, self.raw_sr // gcd).astype(np.float32)

        self.raw_audio = captured
        self.filtered_audio = None
        self.last_transcript = ""
        self.is_dirty = True

        self._say_bubble('"Words acquired. Click Play!"', 3.5)
        self.status_lbl.configure(
            text=f"Captured {dur:.1f}s! Click 'Play with Marcus Filter' to transcribe & generate pure Marcus."
        )

    def _on_play_clicked(self):
        if self.state_mode == "recording" or self.state_mode == "loading":
            return

        if self.state_mode == "playing":
            self._stop_playback()
            return

        if self.raw_audio is None:
            self._say_bubble('"Record your voice first, Robert!"', 3.5)
            self.status_lbl.configure(
                text="No recording yet — click 'Record Voice' on the left first! :3"
            )
            return

        if self.is_dirty or self.filtered_audio is None:
            self._start_loading_transform()
        else:
            self._start_playback()

    def _start_loading_transform(self):
        self.state_mode = "loading"
        self.loading_start_time = time.time()
        self.loading_progress = 0.0
        self.dsp_progress = 0.06
        self.loading_stage_text = "Marcus is translating your human noises..."

        self.record_btn.configure(state="disabled")
        self.play_btn.configure(
            text="✨   Summoning Marcus...",
            fg_color=PALETTE["play_busy"],
            text_color=PALETTE["text_cream"],
            state="disabled",
        )
        self.status_lbl.configure(text="Transcribing speech & generating authentic Marcus narration...")

        audio_in = self.raw_audio.copy()

        def worker():
            try:
                ensure_audio_backends()

                def on_prog(p, msg):
                    self.worker_queue.put(("progress", p, msg))

                result_audio, transcript, used_exact = run_speech_to_marcus_pipeline(
                    audio_in, DSP_SR, progress_cb=on_prog
                )
                try:
                    sf.write(get_output_wav_path(), result_audio, DSP_SR)
                except Exception:
                    pass
                self.worker_queue.put(("done", (result_audio, transcript, used_exact), None))
            except Exception as exc:
                self.worker_queue.put(("error", None, str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _start_playback(self):
        ensure_audio_backends()
        if self.filtered_audio is None or self.filtered_audio.size == 0:
            return

        self._stop_playback()

        play_buf = self.filtered_audio
        out_sr = DSP_SR
        try:
            sd.check_output_settings(samplerate=DSP_SR, channels=1, dtype="float32")
        except Exception:
            try:
                out_info = sd.query_devices(kind="output")
                out_sr = int(out_info.get("default_samplerate", 48000)) or 48000
                gcd = math.gcd(out_sr, DSP_SR)
                play_buf = resample_poly(play_buf, out_sr // gcd, DSP_SR // gcd).astype(np.float32)
            except Exception:
                out_sr = DSP_SR

        self._active_play_buf = play_buf
        self.play_pos = 0
        self.current_play_rms = 0.0

        def play_callback(outdata, frames, time_info, status):
            rem = len(self._active_play_buf) - self.play_pos
            if rem <= 0:
                outdata.fill(0.0)
                self.current_play_rms = 0.0
                raise sd.CallbackStop()

            n = min(frames, rem)
            chunk = self._active_play_buf[self.play_pos : self.play_pos + n]
            outdata[:n, 0] = chunk
            if n < frames:
                outdata[n:, 0] = 0.0
            self.play_pos += n
            self.current_play_rms = float(np.sqrt(np.mean(chunk * chunk) + 1e-12))

        def on_finished():
            self.worker_queue.put(("playback_ended", None, None))

        try:
            self.play_stream = sd.OutputStream(
                samplerate=out_sr,
                channels=1,
                dtype="float32",
                blocksize=1024,
                callback=play_callback,
                finished_callback=on_finished,
            )
            self.play_stream.start()
        except Exception as exc:
            self.status_lbl.configure(text=f"Audio playback error: {exc}")
            return

        self.state_mode = "playing"
        self.record_btn.configure(state="normal")
        self.play_btn.configure(
            text="⏹   Stop Marcus Playback",
            fg_color=PALETTE["play_active"],
            hover_color=PALETTE["play_active_hover"],
            text_color=PALETTE["text_cream"],
            state="normal",
        )
        preview = (
            f'"{self.last_transcript[:68]}..."'
            if len(self.last_transcript) > 68
            else f'"{self.last_transcript}"'
        )
        mode_tag = "1:1 Marcus Narrator" if getattr(self, "_used_exact_tts", True) else "Offline Vocoder"
        self.status_lbl.configure(
            text=f"Speaking ({mode_tag}): {preview}  •  Saved to marcus_latest.wav"
        )

    def _stop_playback(self):
        if self.play_stream is not None:
            try:
                self.play_stream.stop()
                self.play_stream.close()
            except Exception:
                pass
            self.play_stream = None

        self.current_play_rms = 0.0
        if self.state_mode == "playing":
            self.state_mode = "idle"
        self.play_btn.configure(
            text="🔊   Play with Marcus Filter",
            fg_color=PALETTE["play_idle"],
            hover_color=PALETTE["play_idle_hover"],
            text_color=PALETTE["coffee_text"],
            state="normal",
        )

    # --------------------------------------------------------------------------
    # 30 FPS COZY CAMPFIRE & GOOFY MARCUS ANIMATION LOOP
    # --------------------------------------------------------------------------
    def _animate_tick(self):
        now = time.time()
        self.anim_t += 0.033

        while not self.worker_queue.empty():
            kind, payload, msg = self.worker_queue.get_nowait()
            if kind == "progress":
                self.dsp_progress = max(self.dsp_progress, float(payload))
                self.loading_stage_text = msg
            elif kind == "done":
                self._pending_filtered_result = payload
                self.dsp_progress = 1.0
            elif kind == "error":
                self.state_mode = "idle"
                self.record_btn.configure(state="normal")
                self._stop_playback()
                self._say_bubble('"Speak clearly, Robert!"', 3.8)
                self.status_lbl.configure(text=f"{msg}")
            elif kind == "playback_ended":
                if self.state_mode == "playing":
                    self._stop_playback()
                    self.status_lbl.configure(
                        text="Click 'Play with Marcus Filter' anytime for instant replay, or record a new line!"
                    )

        if self.state_mode == "recording":
            elapsed = now - self.rec_start_time
            self.record_btn.configure(text=f"⏹   Stop Recording ({elapsed:.1f}s)")

        if self.state_mode == "loading":
            min_ritual_sec = 2.35
            visual_cap = min(1.0, (now - self.loading_start_time) / min_ritual_sec)
            target_p = min(visual_cap, self.dsp_progress)
            self.loading_progress += (target_p - self.loading_progress) * 0.25

            if self.dsp_progress >= 1.0 and visual_cap >= 1.0 and hasattr(self, "_pending_filtered_result"):
                res_audio, transcript, used_exact = self._pending_filtered_result
                delattr(self, "_pending_filtered_result")
                self.filtered_audio = res_audio
                self.last_transcript = transcript
                self._used_exact_tts = used_exact
                self.is_dirty = False
                self.loading_progress = 1.0
                self._start_playback()

        self._draw_stage(now)
        self.after(33, self._animate_tick)

    def _draw_stage(self, now: float):
        c = self.canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if w < 100 or h < 80:
            return

        c.delete("all")
        t = self.anim_t

        # 1. Night Forest Background & Twinkling Fireflies
        c.create_rectangle(0, 0, w, h, fill="#170F0A", outline="")
        for i in range(9):
            fx = (w * (0.09 + 0.10 * i)) + math.sin(t * 0.9 + i * 1.7) * 10
            fy = (h * (0.16 + 0.07 * ((i * 3) % 4))) + math.cos(t * 1.1 + i) * 6
            twinkle = 2 + int(1.5 * (0.5 + 0.5 * math.sin(t * 3.0 + i * 2.1)))
            col = "#FAD384" if (i % 2 == 0) else "#C77D36"
            c.create_oval(fx - twinkle, fy - twinkle, fx + twinkle, fy + twinkle, fill=col, outline="")

        ground_y = int(h * 0.77)
        for tx_frac, th in [(0.10, 85), (0.20, 68), (0.82, 78), (0.91, 92)]:
            tx = int(w * tx_frac)
            c.create_polygon(
                tx, ground_y - th,
                tx - 28, ground_y,
                tx + 28, ground_y,
                fill="#20140D",
                outline="",
            )

        c.create_oval(-60, ground_y - 24, w + 60, h + 70, fill="#24170F", outline="#382317", width=1)

        # 2. Cozy Campfire (Center-Left)
        fire_x = int(w * 0.39)
        fire_y = ground_y + 4
        pulse = math.sin(t * 7.5) * 6

        c.create_oval(fire_x - 135 - pulse, fire_y - 24, fire_x + 135 + pulse, fire_y + 34, fill="#2E1B10", outline="")
        c.create_oval(fire_x - 82 - pulse * 0.5, fire_y - 16, fire_x + 82 + pulse * 0.5, fire_y + 22, fill="#3D2212", outline="")

        c.create_line(fire_x - 30, fire_y + 7, fire_x + 28, fire_y - 7, fill="#4E301D", width=9, capstyle="round")
        c.create_line(fire_x - 28, fire_y - 7, fire_x + 30, fire_y + 7, fill="#3D2415", width=9, capstyle="round")

        for scale, col, spd in [(1.0, "#DF4F1C", 8.0), (0.72, "#F59A23", 10.5), (0.42, "#FFE382", 13.0)]:
            fh = int((52 + math.sin(t * spd) * 7) * scale)
            fw = int(26 * scale)
            sway = math.sin(t * (spd * 0.7)) * 5 * scale
            c.create_polygon(
                fire_x - fw, fire_y,
                fire_x - fw * 0.5 + sway * 0.4, fire_y - fh * 0.6,
                fire_x + sway, fire_y - fh,
                fire_x + fw * 0.5 + sway * 0.4, fire_y - fh * 0.6,
                fire_x + fw, fire_y,
                smooth=True,
                fill=col,
                outline="",
            )

        for s in range(5):
            prog = (t * 0.75 + s * 0.21) % 1.0
            sx = fire_x + math.sin(t * 3.5 + s * 2) * (12 + 10 * prog)
            sy = fire_y - 20 - prog * 85
            r = max(1, int(3.2 * (1.0 - prog)))
            c.create_oval(sx - r, sy - r, sx + r, sy + r, fill="#FFC45C", outline="")

        # 3. THE OFFENDING ROCK (Far Left)
        rock_x = int(w * 0.19)
        rock_y = ground_y + 6
        rock_shake = math.sin(t * 26) * 2.5 if self.state_mode == "loading" else 0.0
        rx = rock_x + rock_shake

        c.create_oval(rx - 32, rock_y + 2, rx + 34, rock_y + 16, fill="#19100A", outline="")
        c.create_polygon(
            rx - 28, rock_y + 8,
            rx - 22, rock_y - 16,
            rx - 4, rock_y - 24,
            rx + 18, rock_y - 17,
            rx + 28, rock_y + 8,
            fill="#6A5D54",
            outline="#8C7D72",
            width=2,
        )
        c.create_text(
            rx,
            rock_y + 22,
            text="suspicious rock",
            fill="#7D6858",
            font=("Segoe UI", 9, "italic"),
        )
        if self.state_mode == "loading":
            drop_y = rock_y - 28 + (math.sin(t * 9) * 3)
            c.create_oval(rx + 22, drop_y, rx + 29, drop_y + 10, fill="#7CC6FE", outline="")

        # 4. MARCUS THE WORM (Center-Right)
        base_mx = int(w * 0.65)
        base_my = ground_y + 6

        wiggle_amp = 4.0
        arm_wave = 0.0
        hop_y = 0.0
        lean_x = 0.0
        mouth_open = 0.0

        if self.state_mode == "recording":
            lean_x = -10.0
            wiggle_amp = 6.0 + min(18.0, self.current_mic_rms * 110.0)
            mouth_open = 0.18
        elif self.state_mode == "loading":
            p = self.loading_progress
            wiggle_amp = 15.0
            arm_wave = math.sin(t * 14.0) * 34.0
            hop_y = -abs(math.sin(t * 8.5)) * 16.0
            if 0.55 <= p <= 0.82:
                lean_x = -65.0 * math.sin(((p - 0.55) / 0.27) * math.pi)
                mouth_open = 0.55
            else:
                mouth_open = 0.25 + 0.2 * math.sin(t * 10.0)
        elif self.state_mode == "playing":
            mouth_open = float(np.clip(self.current_play_rms * 4.8, 0.04, 1.0))
            wiggle_amp = 5.0 + mouth_open * 7.0
            hop_y = -mouth_open * 4.0

        mx = base_mx + lean_x
        my = base_my + hop_y

        c.create_oval(base_mx - 36, base_my + 2, base_mx + 36, base_my + 15, fill="#160E09", outline="")

        hip_x = mx + math.sin(t * 4.0) * (wiggle_amp * 0.3)
        hip_y = my - 46
        c.create_line(hip_x - 10, hip_y, base_mx - 18, base_my + 6, fill="#E3964E", width=4, capstyle="round")
        c.create_line(hip_x + 12, hip_y, base_mx + 18, base_my + 6, fill="#E3964E", width=4, capstyle="round")

        segs = [
            (0, -54, 27, 24, "#E6974E"),
            (-2, -78, 19, 18, "#EB9F57"),
            (2, -102, 22, 20, "#F0AA63"),
            (-1, -126, 19, 20, "#F4B36E"),
            (-4, -146, 15, 16, "#F7BC7B"),
        ]
        centers = []
        for idx_s, (ox, oy, rx_s, ry_s, col) in enumerate(segs):
            phase = math.sin(t * (7.5 if self.state_mode == "loading" else 3.2) + idx_s * 0.85)
            sx = mx + ox + phase * (wiggle_amp * (0.25 + 0.18 * idx_s))
            sy = my + oy
            centers.append((sx, sy))
            c.create_oval(sx - rx_s, sy - ry_s, sx + rx_s, sy + ry_s, fill=col, outline="#C97B36", width=1)

        sh_x, sh_y = centers[2]
        l_hand_x = sh_x - 46 - math.cos(t * 3.0) * 4
        l_hand_y = sh_y + 42 - arm_wave
        r_hand_x = sh_x + 46 + math.cos(t * 3.0) * 4
        r_hand_y = sh_y + 42 + arm_wave

        c.create_line(sh_x - 16, sh_y - 2, sh_x - 36, sh_y + 18, l_hand_x, l_hand_y, smooth=True, fill="#E89D54", width=3.5, capstyle="round")
        c.create_line(sh_x + 16, sh_y - 2, sh_x + 36, sh_y + 18, r_hand_x, r_hand_y, smooth=True, fill="#E89D54", width=3.5, capstyle="round")

        for hx, hy, side in [(l_hand_x, l_hand_y, -1), (r_hand_x, r_hand_y, 1)]:
            for ang in (-0.5, 0.0, 0.5):
                fx = hx + math.cos(ang + (math.pi if side < 0 else 0)) * 7 * 0.4 + side * 4
                fy = hy + 8 + abs(ang) * 3
                c.create_line(hx, hy, fx, fy, fill="#F2AE69", width=2.5, capstyle="round")

        head_x, head_y = centers[-1]
        blink = (int(t * 2.2) % 11 == 0) and (self.state_mode == "idle")
        for ex_off in (-7, 5):
            ex = head_x + ex_off
            ey = head_y - 13
            if blink:
                c.create_line(ex - 4, ey, ex + 4, ey, fill="#2A160B", width=2)
            else:
                c.create_oval(ex - 5, ey - 5, ex + 5, ey + 5, fill="#FFFDF9", outline="#3A2112", width=1)
                if self.state_mode == "loading":
                    px = ex + math.cos(t * 11 + ex_off) * 2.2
                    py = ey + math.sin(t * 11 + ex_off) * 2.2
                elif self.state_mode == "recording":
                    px, py = ex, ey
                else:
                    px, py = ex - 1.8, ey + 0.8
                c.create_oval(px - 2.2, py - 2.2, px + 2.2, py + 2.2, fill="#160C06", outline="")

        mouth_x, mouth_y = centers[-2][0] - 3, centers[-2][1] - 4
        if mouth_open < 0.08:
            c.create_line(mouth_x - 10, mouth_y, mouth_x + 8, mouth_y + 1, fill="#5D1F12", width=3, capstyle="round")
        else:
            mh = 3 + int(mouth_open * 15)
            mw = 10 + int(mouth_open * 4)
            c.create_oval(
                mouth_x - mw,
                mouth_y - mh // 2,
                mouth_x + mw,
                mouth_y + mh,
                fill="#5B1B10",
                outline="#3B1008",
                width=2,
            )

        # 5. OVERLAYS
        if self.state_mode == "recording":
            bar_cx = int(w * 0.50)
            bar_cy = int(h * 0.17)
            c.create_text(
                bar_cx,
                bar_cy - 18,
                text="● REC  —  Marcus is writing down your words...",
                fill="#FF7D63",
                font=("Segoe UI", 11, "bold"),
            )
            lvl = min(1.0, self.current_mic_rms * 9.5)
            for b in range(-7, 8):
                bh = 5 + int(22 * lvl * (0.45 + 0.55 * abs(math.cos(t * 9 + b * 0.7))))
                bx = bar_cx + b * 11
                c.create_line(bx, bar_cy + 14 - bh // 2, bx, bar_cy + 14 + bh // 2, fill="#F5A623", width=5, capstyle="round")

        elif self.state_mode == "loading":
            for r_idx in range(3):
                rp = (t * 1.4 + r_idx * 0.33) % 1.0
                rad = 18 + rp * 95
                c.create_oval(
                    head_x - rad,
                    head_y - rad * 0.65,
                    head_x + rad,
                    head_y + rad * 0.65,
                    outline="#F3A522" if r_idx % 2 == 0 else "#C95B3C",
                    width=max(1, int(3 * (1.0 - rp))),
                )

            if 0.55 <= self.loading_progress <= 0.82:
                self._draw_speech_bubble(c, head_x, head_y - 34, '"I will now ascend vertically."')
            else:
                self._draw_speech_bubble(c, head_x, head_y - 34, '"Channeling Marcus..."')

            bar_w = min(460, int(w * 0.65))
            bx0 = (w - bar_w) // 2
            by0 = 24
            c.create_rectangle(bx0, by0, bx0 + bar_w, by0 + 14, fill="#2C1C13", outline="#5B3E2B", width=1)
            fill_w = max(8, int(bar_w * self.loading_progress))
            c.create_rectangle(bx0 + 2, by0 + 2, bx0 + fill_w - 2, by0 + 12, fill="#F3A522", outline="")
            c.create_text(
                w // 2,
                by0 + 29,
                text=f"{self.loading_stage_text}  ({int(self.loading_progress * 100)}%)",
                fill="#FAD384",
                font=("Segoe UI", 10, "bold"),
            )

        elif self.state_mode == "playing":
            wave_r = 18 + (t * 48) % 55
            c.create_arc(
                mouth_x - wave_r - 25,
                mouth_y - wave_r,
                mouth_x - 5,
                mouth_y + wave_r,
                start=125,
                extent=110,
                style="arc",
                outline="#F3A522",
                width=2,
            )
            bubble_txt = (
                f'"{self.last_transcript[:34]}..."'
                if len(self.last_transcript) > 34
                else f'"{self.last_transcript}"'
            ) if self.last_transcript else "🔊 Speaking as Marcus..."
            self._draw_speech_bubble(c, head_x, head_y - 34, bubble_txt)

        else:
            if self.quote_override and now < self.quote_override_until:
                quote = self.quote_override
            else:
                q_idx = int(now // 4.5) % len(self.idle_quotes)
                quote = self.idle_quotes[q_idx]
            self._draw_speech_bubble(c, head_x, head_y - 34, quote)

    @staticmethod
    def _draw_speech_bubble(c: tk.Canvas, x: float, y: float, text: str):
        pad_x = max(72, len(text) * 4 + 18)
        bx0, by0 = x - pad_x, y - 34
        bx1, by1 = x + pad_x, y - 4
        c.create_oval(bx0, by0, bx0 + 16, by1, fill="#2E1E14", outline="")
        c.create_rectangle(bx0 + 8, by0, bx1 - 8, by1, fill="#2E1E14", outline="#63422D", width=1)
        c.create_polygon(x - 6, by1, x + 6, by1, x - 2, by1 + 9, fill="#2E1E14", outline="#63422D")
        c.create_text((bx0 + bx1) / 2, (by0 + by1) / 2, text=text, fill="#FFF4E4", font=("Segoe UI", 10, "bold"))

    def _on_close(self):
        if self.rec_stream is not None:
            try:
                self.rec_stream.stop()
                self.rec_stream.close()
            except Exception:
                pass
        if self.play_stream is not None:
            try:
                self.play_stream.stop()
                self.play_stream.close()
            except Exception:
                pass
        self.destroy()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    app = MarcusVoiceChangerApp()
    app.mainloop()