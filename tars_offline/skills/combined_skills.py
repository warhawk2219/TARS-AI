"""TARS App Skill"""
import subprocess

class AppSkill:
    def install(self, name: str) -> str:
        try:
            r = subprocess.run(["winget","install","--silent","--accept-package-agreements","--accept-source-agreements", name],
                capture_output=True, text=True, timeout=180)
            return f"Installed {name}, sir." if r.returncode==0 else f"winget: {(r.stdout or r.stderr)[:200]}"
        except FileNotFoundError:
            return "winget not available. Install 'App Installer' from Microsoft Store, sir."
        except subprocess.TimeoutExpired:
            return f"Install timed out. Try manually: winget install {name}"


"""TARS Weather Skill"""
import requests as _req

class WeatherSkill:
    def get(self, city: str) -> str:
        try:
            # Open-Meteo geocoding (free, no key)
            geo = _req.get(f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1", timeout=5).json()
            if not geo.get("results"): return f"City not found: {city}"
            loc = geo["results"][0]
            lat, lon, name = loc["latitude"], loc["longitude"], loc["name"]
            w = _req.get(
                f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
                f"&current_weather=true&hourly=relativehumidity_2m&timezone=auto", timeout=5
            ).json()
            cw = w["current_weather"]
            temp = cw["temperature"]
            wind = cw["windspeed"]
            code = cw["weathercode"]
            desc = {0:"Clear",1:"Mainly clear",2:"Partly cloudy",3:"Overcast",45:"Foggy",
                    51:"Drizzle",61:"Rain",71:"Snow",80:"Showers",95:"Thunderstorm"}.get(code,"Unknown")
            return f"Weather in {name}: {temp}°C, {desc}, Wind {wind} km/h, sir."
        except Exception as e:
            return f"Weather unavailable: {e}"


"""TARS Notes Skill"""
import os as _os, sqlite3 as _sq
from datetime import datetime as _dt

_NOTES_DB = _os.path.join(_os.path.dirname(__file__), "..", "memory", "tars.db")

class NotesSkill:
    def _con(self):
        c = _sq.connect(_NOTES_DB, check_same_thread=False)
        c.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT, created TEXT)")
        c.commit(); return c

    def save(self, content: str) -> str:
        con = self._con()
        con.execute("INSERT INTO notes (content,created) VALUES (?,?)", (content, _dt.now().isoformat()))
        con.commit(); con.close()
        return f"Note saved, sir: '{content}'"

    def read(self) -> str:
        con = self._con()
        rows = con.execute("SELECT content,created FROM notes ORDER BY id DESC LIMIT 20").fetchall()
        con.close()
        if not rows: return "No notes yet, sir."
        return "\n".join([f"[{r[1][:16]}] {r[0]}" for r in rows])
