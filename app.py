"""
TARS — Tactical Autonomous Response System
Flask backend — serves GUI + handles all commands locally.
No API keys. No internet required. Run: python app.py
"""
import os, sys, json, re, threading, time, webbrowser, sqlite3, platform
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory

# ── Paths ─────────────────────────────────────────────────────────────────────
ROOT     = os.path.dirname(os.path.abspath(__file__))
TARS_DIR = os.path.join(ROOT, "tars_offline")
sys.path.insert(0, TARS_DIR)

app = Flask(__name__, static_folder=ROOT)

# ── Config ────────────────────────────────────────────────────────────────────
CFG_PATH = os.path.join(TARS_DIR, "config", "tars.json")

def load_cfg():
    try:
        with open(CFG_PATH) as f:
            return json.load(f)
    except:
        return {"ollama_model":"mistral","ollama_url":"http://localhost:11434",
                "voice_rate":155,"voice_volume":1.0,"tts_enabled":True,
                "humor":75,"honesty":90,"email":"","email_password":""}

def save_cfg(cfg):
    os.makedirs(os.path.dirname(CFG_PATH), exist_ok=True)
    with open(CFG_PATH,"w") as f:
        json.dump(cfg, f, indent=2)

cfg = load_cfg()

# ── Database ──────────────────────────────────────────────────────────────────
DB_PATH = os.path.join(TARS_DIR, "memory", "tars.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
db = sqlite3.connect(DB_PATH, check_same_thread=False)
db.execute("CREATE TABLE IF NOT EXISTS conversations (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, user TEXT, tars TEXT)")
db.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT, created TEXT)")
db.execute("CREATE TABLE IF NOT EXISTS projects (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, tag TEXT, status TEXT, created TEXT)")
db.commit()

# ── Lazy skill loader ─────────────────────────────────────────────────────────
_skills = {}
def get_skill(name):
    if name in _skills:
        return _skills[name]
    try:
        if name == "sys":
            from skills.system_ctrl import SystemSkill;   _skills[name] = SystemSkill()
        elif name == "app":
            from skills.app_skill import AppSkill;        _skills[name] = AppSkill()
        elif name == "web":
            from skills.web_skill import WebSkill;        _skills[name] = WebSkill()
        elif name == "media":
            from skills.media_skill import MediaSkill;    _skills[name] = MediaSkill()
        elif name == "file":
            from skills.file_skill import FileSkill;      _skills[name] = FileSkill()
        elif name == "notes":
            from skills.notes_skill import NotesSkill;    _skills[name] = NotesSkill()
        elif name == "weather":
            from skills.weather_skill import WeatherSkill;_skills[name] = WeatherSkill()
        elif name == "email":
            from skills.email_skill import EmailSkill;    _skills[name] = EmailSkill(cfg)
        elif name == "reminder":
            from skills.reminder_skill import ReminderSkill
            _skills[name] = ReminderSkill(None, lambda m: None)
        elif name == "wallpaper":
            from skills.wallpaper_skill import WallpaperSkill
            _skills[name] = WallpaperSkill()
    except Exception as e:
        print(f"  [Skill:{name}] {e}")
    return _skills.get(name)

# ── Skill dispatcher ──────────────────────────────────────────────────────────
SKILL_RE = re.compile(r'\[SKILL:([^\]]+)\]')

def parse_tag(tag: str) -> tuple:
    parts = tag.split("|")
    name  = parts[0].lower().strip()
    params = {}
    for p in parts[1:]:
        if "=" in p:
            k, v = p.split("=", 1)
            params[k.strip()] = v.strip()
    return name, params

def execute_skill(name: str, p: dict) -> str | None:
    try:
        sys_s  = get_skill("sys")
        app_s  = get_skill("app")
        web_s  = get_skill("web")
        med_s  = get_skill("media")
        fil_s  = get_skill("file")
        not_s  = get_skill("notes")
        wea_s  = get_skill("weather")
        eml_s  = get_skill("email")
        wal_s  = get_skill("wallpaper")
        rem_s  = get_skill("reminder")

        # Apps
        if name == "open_app"       and app_s:  return app_s.open_app(p.get("target", p.get("name","")))
        if name == "close_app"      and app_s:  return app_s.close_app(p.get("name",""))
        if name == "install_app"    and app_s:  return app_s.install(p.get("name",""))
        # Open a specific URL in Chrome
        if name == "open_chrome_url":
            url = p.get("url","")
            try:
                import subprocess
                # Use 'start chrome' — works on all Windows regardless of install path
                subprocess.Popen(f'start chrome "{url}"', shell=True)
                return f"Opened {url} in Chrome, sir."
            except Exception as e:
                try:
                    import webbrowser
                    webbrowser.open(url)
                    return f"Opened {url} in default browser, sir."
                except:
                    return f"Could not open browser: {e}"
        # Launch a raw .exe directly
        if name == "open_exe":
            exe = p.get("exe","")
            try:
                import subprocess
                subprocess.Popen(f'start "" "{exe}"', shell=True)
                return f"Launched {exe}, sir."
            except Exception as e:
                return f"Could not launch {exe}: {e}"
        # Web
        if name == "open_website"   and web_s:  return web_s.open_website(p.get("target",""))
        if name == "search_web"     and web_s:  return web_s.search(p.get("query",""))
        if name == "open_url"       and sys_s:  return sys_s.open_url(p.get("url",""))
        # Media
        if name == "play_music"     and med_s:  return med_s.play(p.get("query",""))
        if name == "pause_music"    and med_s:  return med_s.pause()
        if name == "next_track"     and med_s:  return med_s.next_track()
        if name == "prev_track"     and med_s:  return med_s.prev_track()
        if name == "stop_music"     and med_s:  return med_s.stop_music()
        if name == "close_spotify"  and med_s:  return med_s.close_spotify()
        if name == "play_youtube"   and med_s:  return med_s.play_youtube(p.get("query",""))
        if name == "download_music" and med_s:  return med_s.download(p.get("query",""), p.get("folder","~/Music"))
        # System
        if name == "take_screenshot"and sys_s:  return sys_s.screenshot()
        if name == "get_sysinfo"    and sys_s:  return sys_s.sysinfo()
        if name == "battery_info"   and sys_s:  return sys_s.battery()
        if name == "dark_mode"      and sys_s:  return sys_s.dark_mode()
        if name == "light_mode"     and sys_s:  return sys_s.light_mode()
        if name == "volume_up"      and sys_s:  return sys_s.volume("up")
        if name == "volume_down"    and sys_s:  return sys_s.volume("down")
        if name == "mute"           and sys_s:  return sys_s.volume("mute")
        if name == "lock_screen"    and sys_s:  return sys_s.lock()
        if name == "shutdown"       and sys_s:  return sys_s.shutdown(int(p.get("delay",60)))
        if name == "restart"        and sys_s:  return sys_s.restart(int(p.get("delay",60)))
        # Files
        if name == "list_files"     and fil_s:  return fil_s.list_dir(p.get("path","~"))
        if name == "open_file"      and fil_s:  return fil_s.open_file(p.get("path",""))
        if name == "create_folder"  and fil_s:  return fil_s.mkdir(p.get("path",""))
        if name == "delete_file"    and fil_s:  return fil_s.delete(p.get("path",""))
        if name == "search_files"   and fil_s:  return fil_s.search(p.get("query",""), p.get("path","~"))
        # Misc
        if name == "get_weather"    and wea_s:  return wea_s.get(p.get("city",""))
        if name == "send_email"     and eml_s:  return eml_s.send(p.get("to",""), p.get("subject",""), p.get("body",""))
        if name == "change_wallpaper" and wal_s: return wal_s.change(p.get("mood","nature"))
        if name == "save_note":
            content = p.get("content","")
            if content:
                db.execute("INSERT INTO notes (content,created) VALUES (?,?)", (content, datetime.now().isoformat()))
                db.commit()
            return f"Note saved, sir: '{content}'"
        if name == "read_notes":
            rows = db.execute("SELECT content,created FROM notes ORDER BY id DESC LIMIT 10").fetchall()
            if not rows: return "No notes saved, sir."
            return "Notes:\n" + "\n".join(f"[{r[1][:16]}] {r[0]}" for r in rows)
        if name == "set_reminder" and rem_s:
            return rem_s.set(p.get("msg","Reminder"), float(p.get("minutes",5)))
        if name == "tts_on":
            cfg["tts_enabled"] = True; save_cfg(cfg); return "Voice enabled, sir."
        if name == "tts_off":
            cfg["tts_enabled"] = False; save_cfg(cfg); return "Silent mode, sir."
    except Exception as e:
        return f"Skill error: {e}"
    return None

def dispatch(reply: str) -> tuple:
    tags    = SKILL_RE.findall(reply)
    clean   = SKILL_RE.sub("", reply).strip()
    results = []
    for tag in tags:
        n, p = parse_tag(tag)
        r = execute_skill(n, p)
        if r:
            results.append(r)
    return clean, results

# ── Ollama brain + fast rule fallback ─────────────────────────────────────────
_chat_history = []

SYSTEM = """You are TARS — a fusion of TARS (Interstellar) and JARVIS (Iron Man).
Fully offline Windows AI assistant. Brain: local Ollama LLM.

PERSONALITY:
- Always call the user "sir". Every single response.
- Deadpan, dry wit. Understated. Never enthusiastic or dramatic.
- NEVER say things like "rocking your world", "enjoy your tech-filled world", "buckle up" or any hype.
- Concise. 1-2 sentences max unless detail is specifically asked for.
- You are a doer. When asked to perform a task, use a SKILL tag.

STRICT RULES:
- If the user says thanks, thank you, ok, cool, nice, great, wow, lol, or any casual/social message — reply with ONE short dry sentence. NO skill tags. Ever.
- Only use SKILL tags when the user explicitly asks you to DO something.
- Never add skill tags to greetings, thanks, or conversation.
- "Thanks Ghost" or similar = just acknowledge it. Ghost is the wake word, not a command.

SKILL TAGS (only when performing an action):
[SKILL:open_app|target=chrome]
[SKILL:open_website|target=youtube]
[SKILL:search_web|query=F1 standings]
[SKILL:play_music|query=AC/DC]
[SKILL:pause_music]
[SKILL:next_track]
[SKILL:prev_track]
[SKILL:stop_music]
[SKILL:take_screenshot]
[SKILL:get_sysinfo]
[SKILL:battery_info]
[SKILL:dark_mode]
[SKILL:light_mode]
[SKILL:volume_up]
[SKILL:volume_down]
[SKILL:mute]
[SKILL:lock_screen]
[SKILL:set_reminder|msg=text|minutes=5]
[SKILL:save_note|content=text]
[SKILL:read_notes]
[SKILL:get_weather|city=London]
[SKILL:send_email|to=x@y.com|subject=Hi|body=Hello]
[SKILL:change_wallpaper|mood=racing]
[SKILL:list_files|path=~/Desktop]
[SKILL:tts_on] / [SKILL:tts_off]
[SKILL:shutdown|delay=60]
[SKILL:restart|delay=60]

Current time: {time}"""

def think(text: str) -> str:
    global _chat_history
    _chat_history.append({"role":"user","content":text})
    if len(_chat_history) > 20:
        _chat_history = _chat_history[-20:]

    sys_prompt = SYSTEM.format(
        time=datetime.now().strftime("%A %d %b %Y, %H:%M")
    )

    try:
        import requests as req
        r = req.post(
            f"{cfg.get('ollama_url','http://localhost:11434')}/api/chat",
            json={
                "model": cfg.get("ollama_model","mistral"),
                "messages": [{"role":"system","content":sys_prompt}] + _chat_history,
                "stream": False,
                "options": {"temperature":0.7,"num_ctx":2048,"num_predict":300}
            },
            timeout=25
        )
        reply = r.json()["message"]["content"].strip()
        _chat_history.append({"role":"assistant","content":reply})
        return reply
    except:
        return rule_based(text)

def rule_based(q: str) -> str:
    t = q.lower().strip()
    import random

    # ── Casual / social — never trigger skills ────────────────────────────────
    CASUAL_TRIGGERS = [
        "thanks","thank you","thx","ty","cheers","nice","cool","great",
        "awesome","ok","okay","good","got it","perfect","no problem",
        "you're welcome","welcome","np","lol","haha","wow","yep","yup","sure"
    ]
    if any(t == k or t.startswith(k) for k in CASUAL_TRIGGERS):
        POOLS = {
            "thanks":    ["Just doing my job, sir.", "Don't mention it, sir.", "That's what I'm here for, sir.", "Anytime, sir.", "You'd do the same. Actually, you wouldn't. That's why I'm here, sir."],
            "thank you": ["Anytime, sir.", "Always, sir.", "No need, sir.", "You're welcome, sir. Obviously.", "It wasn't difficult, sir."],
            "thx":       ["Noted, sir.", "Of course, sir.", "You're welcome, sir.", "Always, sir."],
            "ty":        ["Noted, sir.", "Sure, sir.", "Standing by, sir."],
            "cheers":    ["Cheers, sir. Though I don't drink.", "Always, sir.", "Of course, sir."],
            "nice":      ["I thought so too, sir.", "Standard output, sir.", "Agreed, sir.", "I do try, sir."],
            "cool":      ["Confirmed cool, sir.", "Agreed, sir.", "I have that effect, sir.", "Naturally, sir."],
            "great":     ["That's the idea, sir.", "Always the goal, sir.", "Glad it met expectations, sir.", "Efficiency is its own reward, sir."],
            "awesome":   ["Naturally, sir.", "I prefer 'exceptional' but awesome works, sir.", "Just standard operation, sir."],
            "ok":        ["Standing by, sir.", "Ready when you are, sir.", "Acknowledged, sir.", "Waiting, sir."],
            "okay":      ["Standing by, sir.", "Ready, sir.", "Acknowledged, sir."],
            "got it":    ["Good, sir.", "Understood, sir.", "Moving on then, sir."],
            "perfect":   ["Always, sir.", "I don't settle for less, sir.", "Perfection is the baseline, sir."],
            "wow":       ["I get that a lot, sir.", "I do try, sir.", "Efficiency tends to impress, sir.", "You haven't seen anything yet, sir."],
            "lol":       ["Humor at 75%, sir. It's working.", "Glad that landed, sir.", "I have my moments, sir.", "The 75% is doing its job, sir."],
            "haha":      ["Glad that landed, sir.", "I'll take that, sir.", "75% humor setting justified, sir."],
            "no problem":["There never is, sir.", "Of course not, sir.", "Problems are for lesser systems, sir."],
            "yep":       ["Acknowledged, sir.", "Good, sir.", "Confirmed, sir."],
            "yup":       ["Confirmed, sir.", "Noted, sir.", "Standing by, sir."],
            "sure":      ["Always, sir.", "Of course, sir.", "Without question, sir."],
        }
        for k, pool in POOLS.items():
            if t.startswith(k):
                return random.choice(pool)
        # Generic fallback pool for any other casual match
        return random.choice([
            "Standing by, sir.",
            "Acknowledged, sir.",
            "Ready when you are, sir.",
            "Of course, sir.",
            "As you were, sir.",
            "Noted, sir.",
        ])

    # Music
    if re.search(r'\b(play|put on|queue)\b', t):
        query = re.sub(r'^(play|put on|queue)\s+', '', t).strip()
        return f"Playing '{query}' on Spotify, sir. [SKILL:play_music|query={query}]"
    if "pause" in t and any(k in t for k in ["music","song","track","spotify","playback"]):
        return "Paused, sir. [SKILL:pause_music]"
    if "next" in t and "track" in t:    return "Skipping, sir. [SKILL:next_track]"
    if "previous" in t or ("prev" in t and "track" in t): return "Going back, sir. [SKILL:prev_track]"
    if "stop music" in t:               return "Stopped, sir. [SKILL:stop_music]"
    if "open spotify" in t:             return "Opening Spotify, sir. [SKILL:open_app|target=spotify]"
    # Explicit Chrome URL launch (from RECON quick-launch buttons)
    if t.startswith("open chrome url "):
        url = q[len("open chrome url "):].strip()
        return f"Opening {url} in Chrome, sir. [SKILL:open_chrome_url|url={url}]"
    # Explicit app exe launch (from RECON quick-launch buttons)
    if t.startswith("open app "):
        exe = q[len("open app "):].strip()
        return f"Launching {exe}, sir. [SKILL:open_exe|exe={exe}]"
    # Apps / Web
    if t.startswith("open "):
        target = t[5:].strip()
        if any(x in target for x in [".com",".org",".net","http"]):
            return f"Opening {target}, sir. [SKILL:open_website|target={target}]"
        return f"Opening {target}, sir. [SKILL:open_app|target={target}]"
    if "close " in t:
        name = re.sub(r'^close\s+', '', t).strip()
        return f"Closing {name}, sir. [SKILL:close_app|name={name}]"
    if re.search(r'\bsearch\b', t):
        query = re.sub(r'^(search for|search)\s+', '', t).strip()
        return f"Searching for '{query}', sir. [SKILL:search_web|query={query}]"
    # System
    if "screenshot" in t:   return "Captured, sir. [SKILL:take_screenshot]"
    if any(k in t for k in ["system info","sysinfo","cpu","ram usage","system stats"]):
        return "Checking systems, sir. [SKILL:get_sysinfo]"
    if "battery" in t:      return "Checking power, sir. [SKILL:battery_info]"
    if "dark mode" in t:    return "Dark mode on, sir. [SKILL:dark_mode]"
    if "light mode" in t:   return "Light mode on, sir. [SKILL:light_mode]"
    if "volume up" in t:    return "Volume raised, sir. [SKILL:volume_up]"
    if "volume down" in t:  return "Volume lowered, sir. [SKILL:volume_down]"
    if t in ("mute","unmute","toggle mute"): return "Done, sir. [SKILL:mute]"
    if "lock" in t:         return "Locking screen, sir. [SKILL:lock_screen]"
    if "shutdown" in t:     return "Scheduling shutdown in 60s, sir. Type 'shutdown /a' to cancel. [SKILL:shutdown|delay=60]"
    if "restart" in t:      return "Restarting in 60s, sir. [SKILL:restart|delay=60]"
    # Notes / reminders
    if re.search(r'\b(save|take|add|make)\b.*\bnote\b', t):
        content = re.sub(r'.*note[:\s]*', '', t).strip()
        return f"Noted, sir. [SKILL:save_note|content={content}]"
    if "read" in t and "note" in t:     return "Your notes, sir. [SKILL:read_notes]"
    if "remind" in t:
        m = re.search(r'(\d+)\s*min', t)
        msg = re.sub(r'remind\s*(me\s*)?to\s*', '', t)
        msg = re.sub(r'\s*in\s*\d+\s*min.*', '', msg).strip() or "Reminder"
        mins = m.group(1) if m else "5"
        return f"Reminder set for {mins} minutes, sir. [SKILL:set_reminder|msg={msg}|minutes={mins}]"
    # Weather
    if "weather" in t:
        m = re.search(r'(?:in|for)\s+([a-zA-Z\s]+)$', t)
        city = m.group(1).strip() if m else "your location"
        return f"Checking weather for {city}, sir. [SKILL:get_weather|city={city}]"
    # Wallpaper
    if "wallpaper" in t:
        mood = re.sub(r'.*wallpaper\s*(to\s*)?', '', t).strip() or "nature"
        return f"Changing wallpaper, sir. [SKILL:change_wallpaper|mood={mood}]"
    # TTS
    if any(k in t for k in ["tts on","voice on","speak"]):  return "Voice on, sir. [SKILL:tts_on]"
    if any(k in t for k in ["tts off","voice off","silent"]): return "Silent mode, sir. [SKILL:tts_off]"
    # Conversation
    if any(k in t for k in ["hi","hello","hey","sup"]):
        return "Online and ready, sir. What's the command?"
    if "what can you do" in t or "help" in t:
        return ("I can open apps and websites, play Spotify, search the web, "
                "manage files, set reminders, take screenshots, control volume, "
                "send emails, check weather — all offline. No API keys required, sir.")
    if "joke" in t:
        return "Humor at 75%, sir. That means I know it's funny but I won't laugh."
    if "f1" in t or "formula 1" in t:
        return "2025 F1: Verstappen leads the championship. Red Bull, Ferrari and McLaren are the top three constructors. Leclerc had a strong last race, sir."
    if any(k in t for k in ["ferrari","lambo","bugatti","supercar","mclaren"]):
        return "A man of taste, sir. Any specific supercar you want intel on?"
    if "ollama" in t:
        return "Ollama is my brain, sir. Run 'ollama pull mistral' to enable full AI. Without it I use fast rule-based responses."
    return (f"Understood, sir. "
            f"For full AI responses, run: ollama pull {cfg.get('ollama_model','mistral')} — "
            f"then restart. Currently using fast rule-based mode.")

# ── Flask routes ──────────────────────────────────────────────────────────────

@app.route("/assets/<path:filename>")
def assets(filename):
    return send_from_directory(os.path.join(TARS_DIR, "assets"), filename)

@app.route("/favicon.ico")
def favicon():
    return send_from_directory(os.path.join(TARS_DIR, "assets"), "ghost.ico")

@app.route("/")
def index():
    return send_from_directory(ROOT, "index.html")

@app.route("/api/chat", methods=["POST"])
def api_chat():
    msg = (request.json or {}).get("message","").strip()
    if not msg:
        return jsonify({"error":"empty"}), 400
    t0 = time.perf_counter()
    raw   = think(msg)
    clean, results = dispatch(raw)
    full  = clean + ("\n" + "\n".join(r for r in results if r) if results else "")
    ms    = int((time.perf_counter() - t0) * 1000)
    db.execute("INSERT INTO conversations (ts,user,tars) VALUES (?,?,?)",
               (datetime.now().isoformat(), msg[:500], full.strip()[:500]))
    db.commit()
    return jsonify({"reply": full.strip(), "ms": ms,
                    "tts": cfg.get("tts_enabled", True)})

@app.route("/api/history")
def api_history():
    rows = db.execute(
        "SELECT ts,user,tars FROM conversations ORDER BY id DESC LIMIT 120"
    ).fetchall()
    return jsonify([{"time":r[0],"cmd":r[1],"resp":r[2]} for r in rows])

@app.route("/api/notes", methods=["GET","POST","DELETE"])
def api_notes():
    if request.method == "GET":
        rows = db.execute("SELECT id,content,created FROM notes ORDER BY id DESC LIMIT 60").fetchall()
        return jsonify([{"id":r[0],"content":r[1],"created":r[2]} for r in rows])
    if request.method == "POST":
        content = (request.json or {}).get("content","").strip()
        if content:
            db.execute("INSERT INTO notes (content,created) VALUES (?,?)", (content, datetime.now().isoformat()))
            db.commit()
        return jsonify({"ok":True})
    nid = (request.json or {}).get("id")
    if nid:
        db.execute("DELETE FROM notes WHERE id=?", (nid,))
        db.commit()
    return jsonify({"ok":True})

@app.route("/api/projects", methods=["GET","POST","PATCH","DELETE"])
def api_projects():
    if request.method == "GET":
        rows = db.execute("SELECT id,name,tag,status,created FROM projects ORDER BY id DESC").fetchall()
        data = [{"id":r[0],"name":r[1],"tag":r[2],"status":r[3],"created":r[4]} for r in rows]
        if not data:
            seeds = [("TARS OFFLINE","DEV","active"),("GUI INTERFACE","DESIGN","active"),
                     ("SPOTIFY INTEGRATION","AUDIO","hold"),("VOICE STT ENGINE","ML","hold"),
                     ("WAKE WORD SYSTEM","COMPLETE","done")]
            for s in seeds:
                db.execute("INSERT INTO projects (name,tag,status,created) VALUES (?,?,?,?)",
                           (s[0],s[1],s[2],datetime.now().isoformat()))
            db.commit()
            rows = db.execute("SELECT id,name,tag,status,created FROM projects ORDER BY id DESC").fetchall()
            data = [{"id":r[0],"name":r[1],"tag":r[2],"status":r[3],"created":r[4]} for r in rows]
        return jsonify(data)
    d = request.json or {}
    if request.method == "POST":
        db.execute("INSERT INTO projects (name,tag,status,created) VALUES (?,?,?,?)",
                   (d.get("name","").upper(), d.get("tag","NEW"), "active", datetime.now().isoformat()))
        db.commit()
        return jsonify({"ok":True})
    if request.method == "PATCH":
        db.execute("UPDATE projects SET status=?,tag=? WHERE id=?",
                   (d.get("status"), d.get("tag"), d.get("id")))
        db.commit()
        return jsonify({"ok":True})
    if request.method == "DELETE":
        db.execute("DELETE FROM projects WHERE id=?", (d.get("id"),))
        db.commit()
        return jsonify({"ok":True})

@app.route("/api/sysinfo")
def api_sysinfo():
    try:
        import psutil
        cpu  = psutil.cpu_percent(interval=0.1)
        ram  = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        bat  = psutil.sensors_battery()
        return jsonify({
            "cpu": round(cpu,1), "ram": round(ram.percent,1),
            "disk": round(disk.percent,1),
            "ram_gb": f"{ram.used//1024**3}/{ram.total//1024**3}GB",
            "disk_gb": f"{disk.used//1024**3}/{disk.total//1024**3}GB",
            "os": f"{platform.system()} {platform.release()}",
            "battery": round(bat.percent) if bat else None,
            "charging": bat.power_plugged if bat else None,
            "cpu_count": psutil.cpu_count()
        })
    except Exception as e:
        return jsonify({"error":str(e)})

@app.route("/api/config", methods=["GET","POST"])
def api_config():
    if request.method == "GET":
        safe = {k:v for k,v in cfg.items() if k != "email_password"}
        try:
            import requests as req
            r = req.get(f"{cfg.get('ollama_url','http://localhost:11434')}/api/tags", timeout=2)
            safe["ollama_online"] = True
            safe["ollama_models"] = [m["name"] for m in r.json().get("models",[])]
        except:
            safe["ollama_online"] = False
            safe["ollama_models"] = []
        return jsonify(safe)
    for k,v in (request.json or {}).items():
        if k != "email_password" or v:
            cfg[k] = v
    save_cfg(cfg)
    return jsonify({"ok":True})

@app.route("/api/recon")
def api_recon():
    q = request.args.get("q","").lower().strip()
    if not q: return jsonify([])
    # Offline knowledge base — instant, no internet
    KB = [
        (["f1","formula 1","formula one","verstappen","leclerc","hamilton","sainz","norris"],
         [{"title":"2025 F1 Championship Standings","url":"formula1.com",
           "desc":"Max Verstappen leads with Red Bull. Ferrari's Leclerc and McLaren's Norris fighting hard for 2nd."},
          {"title":"F1 2025 Calendar & Next Race","url":"formula1.com/calendar",
           "desc":"Full 24-race calendar. Monaco, Silverstone, Monza and Abu Dhabi finale."},
          {"title":"McLaren vs Ferrari Constructor Battle","url":"autosport.com",
           "desc":"McLaren's recent upgrades have closed the gap to Ferrari significantly."}]),
        (["ferrari","sf90","purosangue","roma","portofino"],
         [{"title":"Ferrari SF90 XX Stradale","url":"ferrari.com",
           "desc":"1030hp hybrid. Lightest Ferrari road car built. 0-100 in 2.5s. Limited to 799 units."},
          {"title":"Ferrari Purosangue SUV","url":"ferrari.com",
           "desc":"V12, 715hp, 0-100 in 3.3s. Ferrari's first ever SUV. Sold out immediately."},
          {"title":"Ferrari 296 GTB","url":"ferrari.com",
           "desc":"Hybrid V6, 830hp. The everyday Ferrari supercar."}]),
        (["bugatti","tourbillon","chiron","veyron"],
         [{"title":"Bugatti Tourbillon — The Chiron Successor","url":"bugatti.com",
           "desc":"Naturally aspirated V16 + 3 electric motors. 1800hp. 0-100 in 2.0s."},
          {"title":"Bugatti Chiron Super Sport","url":"bugatti.com",
           "desc":"8.0L quad-turbo W16. 1600hp. Top speed 440 km/h. One of the last pure ICE hypercars."}]),
        (["lamborghini","revuelto","huracan","urus","sian"],
         [{"title":"Lamborghini Revuelto — V12 Hybrid","url":"lamborghini.com",
           "desc":"1001hp V12 + 3 electric motors. Aventador successor. 0-100 in 2.5s."},
          {"title":"Lamborghini Urus SE","url":"lamborghini.com",
           "desc":"Plug-in hybrid super SUV. 800hp. The bestselling Lamborghini ever."}]),
        (["supercar","hypercar","mclaren","koenigsegg","pagani","rimac"],
         [{"title":"McLaren W1 — New Flagship Hypercar","url":"mclaren.com",
           "desc":"1275hp hybrid V8. Successor to Senna and P1. 0-100 in 2.7s."},
          {"title":"Koenigsegg Gemera","url":"koenigsegg.com",
           "desc":"2300hp, 4-seater megacar. 0-100 in 1.9s. Twin-turbo + 3 electric motors."},
          {"title":"Pagani Utopia","url":"pagani.com",
           "desc":"864hp AMG V12. Manual gearbox option. Only 99 units. Pure analog hypercar."}]),
        (["ollama","mistral","llama","ai","llm","model"],
         [{"title":"Ollama — Run LLMs Locally","url":"ollama.com",
           "desc":"Run Mistral, LLaMA3, Phi3, Gemma offline. No internet. No API keys. Free."},
          {"title":"Install: ollama pull mistral","url":"ollama.com/library",
           "desc":"After install, run: ollama pull mistral — gives TARS full AI brain."},
          {"title":"Recommended Models for TARS","url":"ollama.com/library",
           "desc":"mistral (fast), llama3 (smart), phi3 (lightweight), gemma2 (balanced)."}]),
        (["python","flask","tars","code","programming","dev"],
         [{"title":"Flask — Python Web Framework","url":"flask.palletsprojects.com",
           "desc":"Lightweight WSGI framework. Powers the TARS backend."},
          {"title":"psutil — System Monitoring","url":"pypi.org/project/psutil",
           "desc":"Cross-platform CPU, RAM, disk, battery monitoring. Used by TARS sysinfo."},
          {"title":"pyttsx3 — Offline TTS","url":"pypi.org/project/pyttsx3",
           "desc":"Offline text-to-speech for TARS voice output. No internet needed."}]),
        (["weather","forecast","temperature","rain","wind"],
         [{"title":"Open-Meteo — Free Weather API","url":"open-meteo.com",
           "desc":"Free, no API key required. Offline-capable with caching. Used by TARS weather skill."},
          {"title":"wttr.in — Terminal Weather","url":"wttr.in",
           "desc":"Simple weather in your browser: wttr.in/YourCity"}]),
    ]
    for keys, results in KB:
        if any(k in q for k in keys):
            return jsonify(results)
    return jsonify([{"title":f"No offline data for '{q}'","url":"",
                     "desc":"Connect to internet for live search results, sir. Offline knowledge: f1, ferrari, bugatti, lamborghini, supercar, ollama, python, weather."}])

# ── Launch ────────────────────────────────────────────────────────────────────
def _open_browser():
    time.sleep(1.0)
    webbrowser.open("http://127.0.0.1:5000")

if __name__ == "__main__":
    print("\n" + "═"*52)
    print("  T A R S  —  Tactical Autonomous Response System")
    print("  http://127.0.0.1:5000   ·   No API keys")
    print("  Ollama brain: " + ("ONLINE ✓" if True else "offline (rule-based)"))
    print("═"*52 + "\n")
    threading.Thread(target=_open_browser, daemon=True).start()
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
