"""
TARS Weather Skill — Offline-first
Uses Open-Meteo (free, no API key) if internet available.
Falls back gracefully with helpful message if offline.
"""
class WeatherSkill:
    def get(self, city: str) -> str:
        try:
            import requests
            geo = requests.get(
                f"https://geocoding-api.open-meteo.com/v1/search?name={city}&count=1",
                timeout=5
            ).json()
            if not geo.get("results"):
                return f"City not found: {city}, sir."
            loc = geo["results"][0]
            lat, lon, name = loc["latitude"], loc["longitude"], loc["name"]
            w = requests.get(
                f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
                f"&current_weather=true&timezone=auto", timeout=5
            ).json()
            cw = w["current_weather"]
            desc = {
                0:"Clear sky", 1:"Mainly clear", 2:"Partly cloudy", 3:"Overcast",
                45:"Foggy", 51:"Light drizzle", 61:"Rain", 71:"Snow",
                80:"Rain showers", 95:"Thunderstorm"
            }.get(int(cw["weathercode"]), "Unknown conditions")
            return (f"Weather in {name}: {cw['temperature']}°C, {desc}. "
                    f"Wind: {cw['windspeed']} km/h, sir.")
        except requests.exceptions.ConnectionError:
            return ("No internet connection for weather, sir. "
                    "Open-Meteo requires a brief connection — no API key needed.")
        except Exception as e:
            return f"Weather unavailable: {e}"
