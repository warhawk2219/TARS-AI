"""
TARS Voice — 100% OFFLINE
TTS: pyttsx3 (offline) — speaks ALL replies, both voice and text input
STT: vosk (offline) with sphinx fallback
Zero internet, zero API keys.
"""
import os, threading, time, sys

# Silence Vosk's verbose C++ LOG output before anything imports vosk
os.environ.setdefault("VOSK_LOG_LEVEL", "-1")

class VoiceEngine:
    def __init__(self, cfg):
        self.cfg      = cfg
        self._lock    = threading.Lock()
        self.engine   = None
        self._vosk_model = None

        # ── TTS enabled setting (default ON) ──────────────────────────────
        # Reads from config: "tts_enabled": true/false
        self.tts_enabled = cfg.get("tts_enabled", True)

        self._init_tts(cfg)

    # ── TTS init ─────────────────────────────────────────────────────────
    def _init_tts(self, cfg):
        try:
            import pyttsx3
            self.engine = pyttsx3.init()

            voices = self.engine.getProperty("voices")
            if not voices:
                print("[Voice] No TTS voices found. Install Windows Speech voices.")
                return

            # Pick best voice — prefer deep male (David, Mark) then anything
            chosen = None
            for v in voices:
                n = v.name.lower()
                if any(x in n for x in ["david", "mark", "george", "james"]):
                    chosen = v; break
            if not chosen:
                chosen = voices[0]

            self.engine.setProperty("voice", chosen.id)
            self.engine.setProperty("rate",   cfg.get("voice_rate", 155))
            self.engine.setProperty("volume", cfg.get("voice_volume", 1.0))

            print(f"[Voice] TTS ready — voice: {chosen.name} | rate: {cfg.get('voice_rate',155)}")
            print(f"[Voice] TTS enabled: {self.tts_enabled}")

            # Quick test so the user can immediately confirm they hear it
            if self.tts_enabled:
                self._speak_direct("TARS online. I can hear you, sir.")

        except ImportError:
            print("[Voice] pyttsx3 not installed. Run: pip install pyttsx3")
        except Exception as e:
            print(f"[Voice] TTS init error: {e}")

    # ── Internal: speak synchronously (called from lock) ─────────────────
    def _speak_direct(self, text: str):
        """Speak text right now, blocking until done."""
        if not self.engine:
            return
        try:
            clean = (text
                     .replace("*", "").replace("_", "")
                     .replace("#", "").replace("`", "")
                     .replace("[SKILL:", "").replace("]", "")
                     .strip())
            # Trim very long replies
            if len(clean) > 600:
                clean = clean[:600] + "... that's the summary, sir."
            self.engine.say(clean)
            self.engine.runAndWait()
        except RuntimeError:
            # runAndWait called while loop running — reinit engine
            try:
                import pyttsx3
                self.engine = pyttsx3.init()
                self.engine.setProperty("rate", self.cfg.get("voice_rate", 155))
                self.engine.setProperty("volume", self.cfg.get("voice_volume", 1.0))
                self.engine.say(text[:400])
                self.engine.runAndWait()
            except Exception as e2:
                print(f"[Voice] Reinit speak error: {e2}")
        except Exception as e:
            print(f"[Voice] Speak error: {e}")

    # ── Public: speak (blocks to guarantee audio plays) ──────────────────
    def speak(self, text: str):
        """
        Speak a response aloud.
        Respects the tts_enabled setting.
        Blocks until speech is done so nothing gets cut off.
        """
        if not self.tts_enabled:
            return
        if not self.engine:
            print("[Voice] No TTS engine — cannot speak.")
            return
        with self._lock:
            self._speak_direct(text)

    # ── Toggle TTS on/off ─────────────────────────────────────────────────
    def set_tts(self, enabled: bool):
        self.tts_enabled = enabled
        state = "ON" if enabled else "OFF"
        print(f"[Voice] TTS turned {state}")
        if enabled:
            self._speak_direct(f"Voice is now on, sir.")

    # ── Change voice speed ────────────────────────────────────────────────
    def set_rate(self, rate: int):
        if self.engine:
            self.engine.setProperty("rate", rate)
            self.cfg["voice_rate"] = rate
            print(f"[Voice] Rate set to {rate}")

    # ── Change volume ─────────────────────────────────────────────────────
    def set_volume(self, vol: float):
        """vol: 0.0 – 1.0"""
        if self.engine:
            vol = max(0.0, min(1.0, vol))
            self.engine.setProperty("volume", vol)
            self.cfg["voice_volume"] = vol

    # ── STT: vosk (offline) ───────────────────────────────────────────────
    def _get_vosk_model(self):
        if self._vosk_model:
            return self._vosk_model          # ← reuse, never reload
        try:
            import vosk
            vosk.SetLogLevel(-1)             # silence C++ logs
            model_dir = os.path.join(os.path.dirname(__file__), "..", "assets", "vosk-model-small-en-us")
            if not os.path.exists(model_dir):
                print("[STT] Downloading vosk model (~40MB, one-time)...")
                import urllib.request, zipfile
                assets = os.path.join(os.path.dirname(__file__), "..", "assets")
                os.makedirs(assets, exist_ok=True)
                zip_path = os.path.join(assets, "vosk.zip")
                urllib.request.urlretrieve(
                    "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
                    zip_path
                )
                with zipfile.ZipFile(zip_path) as z:
                    z.extractall(assets)
                os.remove(zip_path)
                for item in os.listdir(assets):
                    full = os.path.join(assets, item)
                    if item.startswith("vosk-model") and os.path.isdir(full) and full != model_dir:
                        os.rename(full, model_dir)
                        break
                print("[STT] Vosk model installed.")
            self._vosk_model = vosk.Model(model_dir)
            return self._vosk_model
        except ImportError:
            return None
        except Exception as e:
            print(f"[STT] Model error: {e}")
            return None

    def listen(self, timeout=7, phrase_limit=15) -> str:
        try:
            import pyaudio, json, vosk
            model = self._get_vosk_model()
            if not model:
                return self._sphinx_listen(timeout)

            rec = vosk.KaldiRecognizer(model, 16000)
            pa  = pyaudio.PyAudio()
            stream = pa.open(format=pyaudio.paInt16, channels=1, rate=16000,
                             input=True, frames_per_buffer=4096)
            stream.start_stream()
            print("[STT] 🎤 Listening (offline)...")

            start = time.time()
            silent_frames = 0
            max_silent = int(16000 / 4096 * 2.5)

            try:
                while True:
                    if time.time() - start > timeout:
                        break
                    data = stream.read(4096, exception_on_overflow=False)
                    if rec.AcceptWaveform(data):
                        result = json.loads(rec.Result())
                        text = result.get("text", "").strip()
                        if text:
                            return text
                        silent_frames += 1
                    else:
                        partial = json.loads(rec.PartialResult()).get("partial", "")
                        silent_frames = 0 if partial else silent_frames + 1
                    if silent_frames >= max_silent:
                        break
                result = json.loads(rec.FinalResult())
                return result.get("text", "").strip()
            finally:
                stream.stop_stream()
                stream.close()
                pa.terminate()

        except Exception as e:
            print(f"[STT] Listen error: {e}")
            return ""

    def _sphinx_listen(self, timeout=7) -> str:
        try:
            import speech_recognition as sr
            r = sr.Recognizer()
            with sr.Microphone() as src:
                r.adjust_for_ambient_noise(src, 0.3)
                audio = r.listen(src, timeout=timeout, phrase_time_limit=15)
            return r.recognize_sphinx(audio)
        except Exception:
            return ""
