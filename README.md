# TARS — Tactical Autonomous Response System
### Full Desktop App — No API Keys · No Internet Required

---

## Quick Start

### Windows (easiest)
Double-click **`START_TARS.bat`**  
Browser opens automatically at `http://127.0.0.1:5000`

### Manual
```bash
pip install flask psutil requests pyttsx3 pyautogui rich pillow
python app.py
```

---

## Pages

| Tab | Name | What it does |
|-----|------|-------------|
| 01 | **DEBRIEF** | Main chat — type or speak any command |
| 02 | **COMMS** | Quick launch: Discord, WhatsApp, Telegram, Email, Teams, Slack |
| 03 | **PROJECTS** | Operations tracker — add/delete, persists to SQLite |
| 04 | **RECORDS** | Full command history — filterable by Music/System/Web |
| 05 | **RECON** | Offline intelligence search — F1, supercars, AI, weather |

---

## Adding Full AI Brain (Ollama)

Without Ollama, TARS uses instant rule-based responses.  
With Ollama, you get full conversational AI — still 100% offline.

```bash
# 1. Install Ollama (free)
winget install Ollama.Ollama

# 2. Pull a model (one-time download)
ollama pull mistral        # fast, 4GB — recommended
ollama pull llama3         # smarter, 4.7GB
ollama pull phi3           # tiny, 2.3GB — for low RAM

# 3. Start TARS — it connects automatically
python app.py
```

The **OLLAMA ✓** indicator in the top bar confirms connection.

---

## Commands (examples)

### Music (Spotify)
```
play AC/DC Thunderstruck
play Kendrick Lamar
pause music
next track
previous track
open spotify
```

### Apps & Web
```
open chrome
open vs code
open youtube
open github
search for F1 standings 2025
```

### System
```
system info
take a screenshot
battery status
dark mode / light mode
volume up / volume down
mute
lock screen
```

### Notes & Reminders
```
save note check oil change
read my notes
remind me to call mum in 30 minutes
```

### Voice
- Click the **mic button** or press it in COMMS page
- Say "tts off" to disable spoken responses
- Say "tts on" to re-enable

---

## File Structure

```
tars_app/
  app.py              ← Flask backend (main brain + API)
  index.html          ← GUI (served by Flask)
  START_TARS.bat      ← Windows double-click launcher
  requirements.txt    ← Python dependencies
  tars_offline/
    config/tars.json  ← Settings (auto-saved)
    memory/tars.db    ← SQLite database (chat + notes + projects)
    skills/           ← All skill modules
    core/             ← Voice, wake word, memory engines
```

---

## Config (tars_offline/config/tars.json)

```json
{
  "ollama_model": "mistral",
  "ollama_url": "http://localhost:11434",
  "voice_rate": 155,
  "tts_enabled": true,
  "humor": 75,
  "honesty": 90
}
```

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Browser doesn't open | Go to `http://127.0.0.1:5000` manually |
| Ollama shows ✗ | Run `ollama serve` then restart TARS |
| Voice not working | Click mic in Chrome (not Firefox) |
| Spotify won't play | Make sure Spotify is installed and logged in |
| Port 5000 in use | Change `port=5000` in `app.py` line at bottom |

---

*TARS — Humor: 75% · Honesty: 90% · Offline: 100%*
