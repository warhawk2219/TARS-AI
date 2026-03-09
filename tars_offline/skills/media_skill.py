"""
TARS Media Skill — Spotify as primary player
Play strategy (no API key, no internet needed beyond Spotify itself):
  1. Spotify local HTTPS API (port 4381) — actually starts playback
  2. Spotify URI with spotipy-free search via local port
  3. pyautogui keyboard automation fallback — search + Enter to play
  4. Spotify web player in browser (last resort)
"""
import os, subprocess, webbrowser, time

# ── Spotify install locations ────────────────────────────────────────────────
SPOTIFY_PATHS = [
    os.path.expanduser(r"~\AppData\Roaming\Spotify\Spotify.exe"),
    r"C:\Program Files\Spotify\Spotify.exe",
    r"C:\Program Files (x86)\Spotify\Spotify.exe",
]

AUDIO_EXTS = {".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac", ".wma", ".opus", ".aiff"}
MUSIC_DIRS = [
    os.path.expanduser("~/Music"),
    os.path.expanduser("~/Downloads"),
    "C:/Users/Public/Music",
]


def _spotify_exe() -> str | None:
    import shutil
    if shutil.which("spotify.exe"):
        return "spotify.exe"
    for p in SPOTIFY_PATHS:
        if os.path.exists(p):
            return p
    return None


def _spotify_running() -> bool:
    try:
        r = subprocess.run(["tasklist", "/fi", "imagename eq Spotify.exe"],
                           capture_output=True, text=True)
        return "Spotify.exe" in r.stdout
    except Exception:
        return False


def _launch_spotify(wait=3) -> bool:
    exe = _spotify_exe()
    if not exe:
        return False
    if not _spotify_running():
        subprocess.Popen([exe], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(wait)
    return True


def _get_spotify_token() -> str | None:
    """
    Get OAuth token from Spotify's local CSRF endpoint (no API key needed).
    Spotify desktop exposes a local HTTP server on port 4381.
    """
    try:
        import urllib.request, json, ssl
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        # Get CSRF token
        req = urllib.request.Request(
            "https://127.0.0.1:4381/simplecsrf/token.json",
            headers={"Origin": "https://open.spotify.com"}
        )
        with urllib.request.urlopen(req, context=ctx, timeout=3) as r:
            csrf = json.loads(r.read())["token"]

        # Get OAuth token
        req2 = urllib.request.Request(
            "https://127.0.0.1:4381/oauth/token",
            headers={"Origin": "https://open.spotify.com"}
        )
        with urllib.request.urlopen(req2, context=ctx, timeout=3) as r:
            token = json.loads(r.read())["t"]

        return token, csrf
    except Exception:
        return None, None


def _spotify_local_play(query: str) -> bool:
    """
    Use Spotify's local port 4381 to trigger playback of a search query.
    This is what Spotify's own web player uses to talk to the desktop app.
    """
    try:
        import urllib.request, urllib.parse, json, ssl
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        token, csrf = _get_spotify_token()
        if not token:
            return False

        # Build search URI
        encoded = urllib.parse.quote(query)
        uri = f"spotify:search:{encoded}"

        url = (f"https://127.0.0.1:4381/remote/play.json"
               f"?oauth={token}&csrf={csrf}"
               f"&uri={urllib.parse.quote(uri)}"
               f"&context={urllib.parse.quote(uri)}")

        req = urllib.request.Request(url, headers={"Origin": "https://open.spotify.com"})
        with urllib.request.urlopen(req, context=ctx, timeout=5) as r:
            result = json.loads(r.read())
            return result.get("playing", False) or "error" not in result
    except Exception:
        return False


def _spotify_keyboard_play(query: str) -> bool:
    """
    Fallback: focus Spotify, open search with Ctrl+L, type query, press Enter.
    Spotify plays the top result when you press Enter in the search box.
    """
    try:
        import pyautogui, subprocess, time

        # Bring Spotify to foreground via subprocess
        subprocess.run(
            ["powershell", "-Command",
             f'(New-Object -ComObject WScript.Shell).AppActivate("Spotify")'],
            capture_output=True
        )
        time.sleep(0.6)

        # Ctrl+L = focus search bar in Spotify
        pyautogui.hotkey("ctrl", "l")
        time.sleep(0.4)

        # Clear existing text and type new query
        pyautogui.hotkey("ctrl", "a")
        time.sleep(0.2)
        pyautogui.typewrite(query, interval=0.05)
        time.sleep(0.5)

        # Press Enter — Spotify searches and plays the top result
        pyautogui.press("enter")
        time.sleep(1.0)

        # Press Enter again to start playing the first result
        pyautogui.press("enter")
        return True

    except Exception as e:
        print(f"[Media] Keyboard fallback error: {e}")
        return False


class MediaSkill:

    def play(self, query: str) -> str:
        """
        Play a track/artist/album on Spotify with correct result.
        Tries local API first, then keyboard automation, then browser.
        """
        if not _spotify_exe():
            # No desktop app — open web player
            url = f"https://open.spotify.com/search/{query.replace(' ', '%20')}"
            webbrowser.open(url)
            return f"Spotify desktop not found, sir. Opened web player for '{query}'."

        # Make sure Spotify is running
        was_running = _spotify_running()
        _launch_spotify(wait=4 if not was_running else 1)

        # Strategy 1: Local port API (most reliable, actually starts playback)
        if _spotify_local_play(query):
            return f"Playing '{query}' on Spotify, sir."

        # Strategy 2: Keyboard automation (focus Spotify → Ctrl+L → type → Enter)
        if _spotify_keyboard_play(query):
            return f"Searching and playing '{query}' on Spotify, sir."

        # Strategy 3: URI search (opens search view, user presses play)
        try:
            import urllib.parse
            uri = f"spotify:search:{urllib.parse.quote(query)}"
            os.startfile(uri)
            return f"Opened Spotify search for '{query}', sir. Press Enter to play the top result."
        except Exception:
            pass

        # Last resort: browser
        url = f"https://open.spotify.com/search/{query.replace(' ', '%20')}"
        webbrowser.open(url)
        return f"Opening Spotify web for '{query}', sir."

    def play_uri(self, uri: str) -> str:
        """Play a specific Spotify URI or open.spotify.com link directly."""
        # Convert https link → URI
        if uri.startswith("https://open.spotify.com/"):
            parts = uri.replace("https://open.spotify.com/", "").split("/")
            if len(parts) >= 2:
                kind, sid = parts[0], parts[1].split("?")[0]
                uri = f"spotify:{kind}:{sid}"

        if not uri.startswith("spotify:"):
            return f"Invalid Spotify URI: {uri}, sir."

        _launch_spotify()
        try:
            os.startfile(uri)
            return f"Playing Spotify URI, sir."
        except Exception as e:
            return f"Could not open URI: {e}"

    def open_spotify(self, section: str = "") -> str:
        exe = _spotify_exe()
        if not exe:
            webbrowser.open("https://open.spotify.com")
            return "Spotify desktop not installed, sir. Opened web player."
        _launch_spotify()
        SECTIONS = {
            "liked":    "spotify:user:collection",
            "library":  "spotify:user:collection",
            "podcasts": "spotify:app:browse:podcasts",
        }
        uri = SECTIONS.get(section.lower().strip(), "")
        if uri:
            try:
                os.startfile(uri)
                return f"Opened Spotify {section}, sir."
            except Exception:
                pass
        return "Spotify is open, sir."

    # ── Playback controls ────────────────────────────────────────────────────
    def pause(self) -> str:
        try:
            import pyautogui
            pyautogui.press("playpause")
            return "Toggled play/pause, sir."
        except Exception as e:
            return f"Media key error: {e}"

    def next_track(self) -> str:
        try:
            import pyautogui
            pyautogui.press("nexttrack")
            return "Next track, sir."
        except Exception as e:
            return f"Media key error: {e}"

    def prev_track(self) -> str:
        try:
            import pyautogui
            pyautogui.press("prevtrack")
            return "Previous track, sir."
        except Exception as e:
            return f"Media key error: {e}"

    def stop_music(self) -> str:
        try:
            import pyautogui
            pyautogui.press("stop")
            return "Stopped playback, sir."
        except Exception as e:
            return f"Media key error: {e}"

    def close_spotify(self) -> str:
        try:
            subprocess.run(["taskkill", "/f", "/im", "Spotify.exe"], capture_output=True)
            return "Spotify closed, sir."
        except Exception as e:
            return f"Could not close Spotify: {e}"

    # ── Local file fallback ──────────────────────────────────────────────────
    def play_file(self, path: str) -> str:
        path = os.path.expanduser(os.path.expandvars(path))
        if not os.path.exists(path):
            return f"File not found: {path}, sir."
        try:
            os.startfile(path)
            return f"Playing '{os.path.basename(path)}' with default player, sir."
        except Exception as e:
            return f"Could not play file: {e}"

    def list_music(self, folder: str = "~/Music") -> str:
        folder = os.path.expanduser(os.path.expandvars(folder))
        if not os.path.isdir(folder):
            return f"Folder not found: {folder}, sir."
        files = [f for r, _, fs in os.walk(folder)
                 for f in fs if os.path.splitext(f)[1].lower() in AUDIO_EXTS]
        if not files:
            return f"No music files in {folder}, sir."
        lines = [f"Found {len(files)} tracks in {folder}:"]
        for f in sorted(files)[:30]:
            lines.append(f"  • {f}")
        if len(files) > 30:
            lines.append(f"  ...and {len(files)-30} more.")
        return "\n".join(lines)

    def play_youtube(self, query: str) -> str:
        url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
        webbrowser.open(url)
        return f"Opening YouTube for '{query}', sir."

    def download(self, query: str, folder: str = "~/Music") -> str:
        out = os.path.expanduser(folder)
        os.makedirs(out, exist_ok=True)
        target = query if query.startswith("http") else f"ytsearch1:{query}"
        try:
            r = subprocess.run([
                "yt-dlp", "--extract-audio", "--audio-format", "mp3",
                "--audio-quality", "0",
                "--output", os.path.join(out, "%(title)s.%(ext)s"),
                "--no-playlist", target
            ], capture_output=True, text=True, timeout=120)
            return f"Downloaded to {out}, sir." if r.returncode == 0 \
                else f"Download failed: {r.stderr[:150]}"
        except FileNotFoundError:
            return "yt-dlp not installed. Run: pip install yt-dlp, sir."
        except subprocess.TimeoutExpired:
            return "Download timed out, sir."
