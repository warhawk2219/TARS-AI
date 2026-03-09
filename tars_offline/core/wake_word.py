"""
TARS Wake Word — 100% OFFLINE
Vosk model loaded ONCE at startup, reused forever.
No more LOG spam on every listen cycle.
"""
import os, time, json

# ── Suppress Vosk's verbose C++ LOG output ───────────────────────────────────
os.environ.setdefault("VOSK_LOG_LEVEL", "-1")   # -1 = silent

class WakeWordEngine:
    def __init__(self, cfg):
        self.wake_word  = cfg.get("wake_word", "ghost").lower()
        self._model     = None   # loaded once, reused forever
        self._load_model()

    # ── Load model ONCE ──────────────────────────────────────────────────────
    def _load_model(self):
        model_dir = self._ensure_model()
        if not model_dir:
            return
        try:
            import vosk
            vosk.SetLogLevel(-1)           # silence C++ logs
            self._model = vosk.Model(model_dir)
            print(f"[Wake] Vosk model loaded. Wake word: '{self.wake_word.upper()}'")
        except ImportError:
            print("[Wake] vosk not installed — run: pip install vosk")
        except Exception as e:
            print(f"[Wake] Model load error: {e}")

    def _ensure_model(self) -> str | None:
        """Download model if missing, return path."""
        model_dir = os.path.join(os.path.dirname(__file__), "..", "assets", "vosk-model-small-en-us")
        if os.path.exists(model_dir):
            return model_dir
        print("[Wake] Downloading vosk model (~40MB, one time only)...")
        try:
            import urllib.request, zipfile
            assets = os.path.join(os.path.dirname(__file__), "..", "assets")
            os.makedirs(assets, exist_ok=True)
            zip_path = os.path.join(assets, "vosk-model.zip")
            urllib.request.urlretrieve(
                "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip",
                zip_path
            )
            with zipfile.ZipFile(zip_path) as z:
                z.extractall(assets)
            os.remove(zip_path)
            for item in os.listdir(assets):
                full = os.path.join(assets, item)
                if item.startswith("vosk-model-small-en-us") and os.path.isdir(full) and full != model_dir:
                    os.rename(full, model_dir)
                    break
            print("[Wake] Vosk model ready.")
            return model_dir
        except Exception as e:
            print(f"[Wake] Download failed: {e}")
            return None

    # ── Wake word loop ───────────────────────────────────────────────────────
    def listen_for_wake_word(self) -> bool:
        """Block until wake word is heard. Returns True when triggered."""
        if self._model:
            return self._vosk_listen()
        return self._energy_listen()

    def _vosk_listen(self) -> bool:
        """
        Reuse the already-loaded model.
        Create a fresh KaldiRecognizer (cheap) but NOT a new Model (expensive).
        """
        try:
            import vosk, pyaudio
            # Fresh recognizer each call is fine — it's the Model that was slow
            rec = vosk.KaldiRecognizer(self._model, 16000)

            pa = pyaudio.PyAudio()
            stream = pa.open(format=pyaudio.paInt16, channels=1, rate=16000,
                             input=True, frames_per_buffer=4096)
            stream.start_stream()
            try:
                while True:
                    data = stream.read(4096, exception_on_overflow=False)
                    if rec.AcceptWaveform(data):
                        text = json.loads(rec.Result()).get("text", "").lower()
                        if self.wake_word in text:
                            return True
                    else:
                        partial = json.loads(rec.PartialResult()).get("partial", "").lower()
                        if self.wake_word in partial:
                            rec.Result()   # flush buffer
                            return True
            finally:
                stream.stop_stream()
                stream.close()
                pa.terminate()

        except Exception as e:
            print(f"[Wake] Listen error: {e}")
            return self._energy_listen()

    def _energy_listen(self) -> bool:
        """Fallback: energy-based loud-sound trigger (no model needed)."""
        try:
            import pyaudio, audioop
            pa = pyaudio.PyAudio()
            stream = pa.open(format=pyaudio.paInt16, channels=1, rate=16000,
                             input=True, frames_per_buffer=1024)
            THRESHOLD = 1500
            try:
                while True:
                    data = stream.read(1024, exception_on_overflow=False)
                    if audioop.rms(data, 2) > THRESHOLD:
                        return True
            finally:
                stream.stop_stream()
                stream.close()
                pa.terminate()
        except Exception as e:
            print(f"[Wake] Energy fallback error: {e}")
            time.sleep(0.5)
            return False
