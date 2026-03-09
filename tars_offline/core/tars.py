"""
TARS Core — Ollama Brain + Wake Word + Full Orchestration
"""
import os, sys, json, time, threading, re
from datetime import datetime
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from colorama import init, Fore, Style
init(autoreset=True)

from core.voice import VoiceEngine
from core.memory import MemoryEngine
from core.wake_word import WakeWordEngine
from skills.system_ctrl import SystemSkill
from skills.file_skill import FileSkill
from skills.web_skill import WebSkill
from skills.media_skill import MediaSkill
from skills.reminder_skill import ReminderSkill
from skills.email_skill import EmailSkill
from skills.wallpaper_skill import WallpaperSkill
from skills.app_skill import AppSkill
from skills.weather_skill import WeatherSkill
from skills.notes_skill import NotesSkill

console = Console()

# ── Prompt ──────────────────────────────────────
SYSTEM = """You are TARS — a fusion of TARS (Interstellar) and JARVIS (Iron Man).
You are a fully offline local AI assistant running on Windows.

CORE RULES:
- ALWAYS call the user "sir". Every single response.
- Be concise. Max 3 sentences unless detail is required.
- TARS deadpan wit + JARVIS precision. Dry humor when appropriate.
- You are a doer — when asked to do something, do it via SKILL tags.
- Car enthusiast: F1, supercars, motorsport knowledge baked in.

TO EXECUTE TASKS, include a skill tag at the END of your response:
[SKILL:open_app|target=chrome]
[SKILL:open_app|target=spotify]
[SKILL:close_app|name=chrome]
[SKILL:list_apps]
[SKILL:open_url|url=https://youtube.com]
[SKILL:open_website|target=youtube]
[SKILL:open_website|target=github]
[SKILL:list_websites]
[SKILL:search_web|query=F1 standings 2025]
[SKILL:play_music|query=Kendrick Lamar]
[SKILL:play_music|query=Bohemian Rhapsody]
[SKILL:play_uri|uri=spotify:track:4iV5W9uYEdYUVa79Axb7Rh]
[SKILL:open_spotify|section=liked]
[SKILL:open_spotify|section=home]
[SKILL:play_youtube|query=Kendrick Lamar]
[SKILL:list_music|folder=~/Music]
[SKILL:play_file|path=~/Music/song.mp3]
[SKILL:pause_music]
[SKILL:next_track]
[SKILL:prev_track]
[SKILL:stop_music]
[SKILL:close_spotify]
[SKILL:download_music|query=Bohemian Rhapsody|folder=~/Music]
[SKILL:set_reminder|msg=Check the oven|minutes=10]
[SKILL:take_screenshot|filename=screen.png]
[SKILL:get_sysinfo]
[SKILL:list_files|path=~/Desktop]
[SKILL:create_folder|path=~/Desktop/NewFolder]
[SKILL:delete_file|path=~/Desktop/old.txt]
[SKILL:move_file|src=~/Desktop/file.txt|dst=~/Documents/file.txt]
[SKILL:open_file|path=~/Documents/report.pdf]
[SKILL:search_files|query=resume|path=~/Documents]
[SKILL:type_text|text=Hello World]
[SKILL:press_keys|keys=ctrl+c]
[SKILL:mouse_click|x=500|y=300]
[SKILL:get_weather|city=New York]
[SKILL:send_email|to=email@test.com|subject=Hello|body=Hi there]
[SKILL:change_wallpaper|mood=racing]
[SKILL:dark_mode]
[SKILL:light_mode]
[SKILL:install_app|name=vlc]
[SKILL:save_note|content=Remember to call dentist]
[SKILL:read_notes]
[SKILL:volume_up]
[SKILL:volume_down]
[SKILL:mute]
[SKILL:lock_screen]
[SKILL:shutdown|delay=60]
[SKILL:restart|delay=60]
[SKILL:clipboard_copy|text=some text]
[SKILL:open_settings]
[SKILL:battery_info]
[SKILL:tts_on]
[SKILL:tts_off]
[SKILL:tts_status]

Only include a SKILL tag when actually performing a task. Never hallucinate results.
Current time: {time}
User memory context:
{memory}"""

SKILL_RE = re.compile(r'\[SKILL:([^\]]+)\]')

class TARS:
    def __init__(self):
        self.cfg = self._load_config()
        self.voice = VoiceEngine(self.cfg)
        self.memory = MemoryEngine()
        self.wake = WakeWordEngine(self.cfg)

        # Skills
        self.sys_skill    = SystemSkill()
        self.file_skill   = FileSkill()
        self.web_skill    = WebSkill()
        self.media_skill  = MediaSkill()
        self.reminder     = ReminderSkill(self.voice, self._on_reminder)
        self.email_skill  = EmailSkill(self.cfg)
        self.wallpaper    = WallpaperSkill()
        self.app_skill    = AppSkill()
        self.weather      = WeatherSkill()
        self.notes_skill  = NotesSkill()

        # Share the already-loaded vosk model with VoiceEngine — no double load
        if self.wake._model is not None:
            self.voice._vosk_model = self.wake._model

        self.history = []   # Ollama conversation history
        self.active   = False
        self.running  = True
        self.ollama_model = self.cfg.get("ollama_model", "mistral")

    # ── Config ─────────────────────────────────
    def _save_setting(self, key: str, value):
        """Persist a single setting to tars.json."""
        self.cfg[key] = value
        try:
            import json
            path = os.path.join(os.path.dirname(__file__), "..", "config", "tars.json")
            with open(path, "w") as f:
                json.dump(self.cfg, f, indent=2)
        except Exception as e:
            console.print(f"[dim]Could not save setting: {e}[/dim]")

    def _load_config(self):
        path = os.path.join(os.path.dirname(__file__), "..", "config", "tars.json")
        if os.path.exists(path):
            with open(path) as f:
                return json.load(f)
        cfg = {
            "ollama_model": "mistral",
            "ollama_url": "http://localhost:11434",
            "wake_word": "ghost",
            "voice_rate": 160,
            "voice_pitch": 50,
            "humor": 75,
            "honesty": 90,
            "email": "",
            "email_password": "",
            "porcupine_key": ""
        }
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(cfg, f, indent=2)
        return cfg

    # ── Ollama ─────────────────────────────────
    def think(self, user_input: str) -> str:
        import requests
        self.history.append({"role": "user", "content": user_input})
        if len(self.history) > 30:
            self.history = self.history[-30:]

        sys_prompt = SYSTEM.format(
            time=datetime.now().strftime("%A %d %B %Y, %H:%M"),
            memory=self.memory.context()
        )

        payload = {
            "model": self.ollama_model,
            "messages": [{"role":"system","content":sys_prompt}] + self.history,
            "stream": False,
            "options": {"temperature": 0.7, "num_ctx": 4096}
        }
        try:
            r = requests.post(
                f"{self.cfg['ollama_url']}/api/chat",
                json=payload, timeout=60
            )
            r.raise_for_status()
            reply = r.json()["message"]["content"].strip()
            self.history.append({"role": "assistant", "content": reply})
            return reply
        except requests.exceptions.ConnectionError:
            return "Ollama offline, sir. Start it with: ollama serve"
        except Exception as e:
            return f"Brain error, sir: {e}"

    # ── Skill Dispatcher ───────────────────────
    def dispatch(self, response: str) -> str:
        """Parse and run skill tags from TARS response"""
        tags = SKILL_RE.findall(response)
        results = []
        for tag in tags:
            parts = tag.split("|")
            skill = parts[0]
            params = {}
            for p in parts[1:]:
                if "=" in p:
                    k, v = p.split("=", 1)
                    params[k.strip()] = v.strip()
            result = self._run_skill(skill, params)
            if result:
                results.append(result)

        # Strip skill tags from spoken response
        clean = SKILL_RE.sub("", response).strip()
        if results:
            clean += "\n" + "\n".join(results)
        return clean

    def _run_skill(self, skill: str, p: dict) -> str:
        try:
            s = skill.lower()
            if s == "open_app":         return self.app_skill.open_app(p.get("target", p.get("name","")))
            elif s == "close_app":      return self.app_skill.close_app(p.get("name",""))
            elif s == "list_apps":      return self.app_skill.list_apps()
            elif s == "open_url":       return self.sys_skill.open_url(p.get("url",""))
            elif s == "open_website":   return self.web_skill.open_website(p.get("target",""))
            elif s == "list_websites":  return self.web_skill.list_websites()
            elif s == "search_web":     return self.web_skill.search(p.get("query",""))
            elif s == "play_music":     return self.media_skill.play(p.get("query",""))
            elif s == "play_uri":       return self.media_skill.play_uri(p.get("uri",""))
            elif s == "open_spotify":   return self.media_skill.open_spotify(p.get("section",""))
            elif s == "close_spotify":  return self.media_skill.close_spotify()
            elif s == "play_file":      return self.media_skill.play_file(p.get("path",""))
            elif s == "play_youtube":   return self.media_skill.play_youtube(p.get("query",""))
            elif s == "list_music":     return self.media_skill.list_music(p.get("folder","~/Music"))
            elif s == "pause_music":    return self.media_skill.pause()
            elif s == "next_track":     return self.media_skill.next_track()
            elif s == "prev_track":     return self.media_skill.prev_track()
            elif s == "stop_music":     return self.media_skill.stop_music()
            elif s == "download_music": return self.media_skill.download(p.get("query",""), p.get("folder","~/Music"))
            elif s == "set_reminder":   return self.reminder.set(p.get("msg",""), float(p.get("minutes",5)))
            elif s == "take_screenshot":return self.sys_skill.screenshot(p.get("filename"))
            elif s == "get_sysinfo":    return self.sys_skill.sysinfo()
            elif s == "list_files":     return self.file_skill.list_dir(p.get("path","~"))
            elif s == "create_folder":  return self.file_skill.mkdir(p.get("path",""))
            elif s == "delete_file":    return self.file_skill.delete(p.get("path",""))
            elif s == "move_file":      return self.file_skill.move(p.get("src",""), p.get("dst",""))
            elif s == "open_file":      return self.file_skill.open_file(p.get("path",""))
            elif s == "search_files":   return self.file_skill.search(p.get("query",""), p.get("path","~"))
            elif s == "type_text":      return self.sys_skill.type_text(p.get("text",""))
            elif s == "press_keys":     return self.sys_skill.press_keys(p.get("keys",""))
            elif s == "mouse_click":    return self.sys_skill.click(int(p.get("x",0)), int(p.get("y",0)))
            elif s == "get_weather":    return self.weather.get(p.get("city",""))
            elif s == "send_email":     return self.email_skill.send(p.get("to",""), p.get("subject",""), p.get("body",""))
            elif s == "change_wallpaper": return self.wallpaper.change(p.get("mood","nature"))
            elif s == "dark_mode":      return self.sys_skill.dark_mode()
            elif s == "light_mode":     return self.sys_skill.light_mode()
            elif s == "install_app":    return self.app_skill.install(p.get("name",""))
            elif s == "save_note":      return self.notes_skill.save(p.get("content",""))
            elif s == "read_notes":     return self.notes_skill.read()
            elif s == "volume_up":      return self.sys_skill.volume("up")
            elif s == "volume_down":    return self.sys_skill.volume("down")
            elif s == "mute":           return self.sys_skill.volume("mute")
            elif s == "lock_screen":    return self.sys_skill.lock()
            elif s == "shutdown":       return self.sys_skill.shutdown(int(p.get("delay",60)))
            elif s == "restart":        return self.sys_skill.restart(int(p.get("delay",60)))
            elif s == "clipboard_copy": return self.sys_skill.clipboard(p.get("text",""))
            elif s == "open_settings":  return self.app_skill.open_app("settings")
            elif s == "battery_info":   return self.sys_skill.battery()
            elif s == "tts_on":          self.voice.set_tts(True);  self._save_setting("tts_enabled", True);  return "Voice enabled, sir."
            elif s == "tts_off":         self.voice.set_tts(False); self._save_setting("tts_enabled", False); return "Voice disabled, sir."
            elif s == "tts_status":      return f"TTS is {'ON' if self.voice.tts_enabled else 'OFF'}, sir."
            else: return f"Unknown skill: {skill}"
        except Exception as e:
            return f"Skill error ({skill}): {e}"

    # ── Reminder callback ──────────────────────
    def _on_reminder(self, msg):
        alert = f"Sir, your reminder: {msg}"
        console.print(f"\n[bold yellow]🔔 REMINDER: {msg}[/bold yellow]")
        self.voice.speak(alert)

    # ── Process input ──────────────────────────
    def process(self, text: str):
        console.print(f"\n[bold red]◤ SIR[/bold red]  {text}")
        console.print("[dim]◈ Thinking...[/dim]")
        raw = self.think(text)
        clean = self.dispatch(raw)
        console.print(Panel(Text(clean, style="white"), title="[bold red]◈ TARS[/bold red]", border_style="red", padding=(0,2)))
        self.memory.store(text, clean)
        self.voice.speak(clean)   # speaks for BOTH text and voice input

    # ── Wake Word Loop ─────────────────────────
    def wake_loop(self):
        console.print(f"[dim]👂 Listening for wake word: '[bold]GHOST[/bold]'...[/dim]")
        while self.running:
            if self.wake.listen_for_wake_word():
                self.active = True
                console.print("[bold red]🔴 TARS ACTIVATED[/bold red]")
                self.voice.speak("Yes sir?")
                text = self.voice.listen()
                if text:
                    self.process(text)
                self.active = False

    # ── Main Run Loop ──────────────────────────
    def run(self):
        # Banner
        console.print(Panel(
            "[bold red]T A R S[/bold red]\n[dim]Tactical Autonomous Response System[/dim]\n[dim]Offline Edition · Wake Word: GHOST[/dim]",
            border_style="red", padding=(1,4)
        ))
        # Start reminders
        threading.Thread(target=self.reminder.run_loop, daemon=True).start()
        # Start wake word in background
        threading.Thread(target=self.wake_loop, daemon=True).start()

        console.print("[dim]Commands: type text | 'voice' = mic | 'memory' | 'notes' | 'quit'[/dim]\n")

        # Boot greeting
        greeting = self.think("Greet sir. Check the time. One witty TARS line. Max 2 sentences.")
        clean = self.dispatch(greeting)
        console.print(Panel(Text(clean, style="white"), title="[bold red]◈ TARS[/bold red]", border_style="red", padding=(0,2)))
        self.voice.speak(clean)   # speaks for BOTH text and voice input

        while self.running:
            try:
                console.print("\n[bold red]◤ SIR[/bold red] ", end="")
                user_input = input("").strip()
                if not user_input:
                    continue
                cmd = user_input.lower()
                if cmd in ["quit","exit","bye","shutdown tars"]:
                    msg = "Shutting down, sir. Try not to miss me too much."
                    console.print(f"[dim]{msg}[/dim]")
                    self.voice.speak(msg)
                    time.sleep(2); break
                elif cmd == "voice":
                    console.print("[dim]🎤 Listening...[/dim]")
                    user_input = self.voice.listen()
                    if not user_input: console.print("[dim]Nothing heard.[/dim]"); continue
                    console.print(f"[dim]Heard: {user_input}[/dim]")
                elif cmd == "memory":
                    self.memory.show(); continue
                elif cmd == "notes":
                    console.print(self.notes_skill.read()); continue
                elif cmd.startswith("model "):
                    self.ollama_model = cmd.split(" ",1)[1].strip()
                    console.print(f"[dim]Model switched to: {self.ollama_model}[/dim]"); continue
                elif cmd in ["tts on", "voice on", "speak on"]:
                    self.voice.set_tts(True)
                    self._save_setting("tts_enabled", True)
                    console.print("[dim]TTS enabled — I will speak all replies, sir.[/dim]"); continue
                elif cmd in ["tts off", "voice off", "speak off", "silence", "shut up"]:
                    self.voice.set_tts(False)
                    self._save_setting("tts_enabled", False)
                    console.print("[dim]TTS disabled — text only, sir.[/dim]"); continue
                elif cmd in ["tts", "tts status", "voice status"]:
                    state = "ON" if self.voice.tts_enabled else "OFF"
                    console.print(f"[dim]TTS is currently {state}, sir.[/dim]"); continue
                elif cmd.startswith("voice rate "):
                    try:
                        rate = int(cmd.split()[-1])
                        self.voice.set_rate(rate)
                        self._save_setting("voice_rate", rate)
                        console.print(f"[dim]Voice rate set to {rate}, sir.[/dim]")
                    except ValueError:
                        console.print("[dim]Usage: voice rate 155  (range: 120–200)[/dim]"); continue

                self.process(user_input)
            except KeyboardInterrupt:
                console.print("\n[dim]Ctrl+C — type 'quit' to exit.[/dim]")
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")
