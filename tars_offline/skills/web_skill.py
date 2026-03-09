"""
TARS Web Skill — Offline-first search + smart website opener
1. DuckDuckGo (if internet available)
2. Wikipedia offline summary (always works)
3. Local knowledge base fallback
4. Smart website opener with shortcut dictionary
"""
import os
import webbrowser

# ── Smart Website Shortcuts ─────────────────────────────────────────────────
WEBSITE_SHORTCUTS = {
    # Video / Streaming
    "youtube":      "https://www.youtube.com",
    "yt":           "https://www.youtube.com",
    "netflix":      "https://www.netflix.com",
    "twitch":       "https://www.twitch.tv",
    "primevideo":   "https://www.primevideo.com",
    "hotstar":      "https://www.hotstar.com",
    "disneyplus":   "https://www.disneyplus.com",
    "hulu":         "https://www.hulu.com",
    "crunchyroll":  "https://www.crunchyroll.com",
    # Music
    "spotify":      "https://open.spotify.com",
    "soundcloud":   "https://soundcloud.com",
    "apple music":  "https://music.apple.com",
    "gaana":        "https://gaana.com",
    "jiosaavn":     "https://www.jiosaavn.com",
    "saavn":        "https://www.jiosaavn.com",
    # Social
    "instagram":    "https://www.instagram.com",
    "facebook":     "https://www.facebook.com",
    "twitter":      "https://www.twitter.com",
    "x":            "https://www.x.com",
    "reddit":       "https://www.reddit.com",
    "linkedin":     "https://www.linkedin.com",
    "tiktok":       "https://www.tiktok.com",
    "snapchat":     "https://www.snapchat.com",
    "pinterest":    "https://www.pinterest.com",
    "discord":      "https://discord.com/app",
    "whatsapp":     "https://web.whatsapp.com",
    "telegram":     "https://web.telegram.org",
    # Search / Productivity
    "google":       "https://www.google.com",
    "bing":         "https://www.bing.com",
    "duckduckgo":   "https://duckduckgo.com",
    "yahoo":        "https://www.yahoo.com",
    "gmail":        "https://mail.google.com",
    "mail":         "https://mail.google.com",
    "drive":        "https://drive.google.com",
    "google drive": "https://drive.google.com",
    "docs":         "https://docs.google.com",
    "sheets":       "https://sheets.google.com",
    "slides":       "https://slides.google.com",
    "calendar":     "https://calendar.google.com",
    "meet":         "https://meet.google.com",
    "classroom":    "https://classroom.google.com",
    "notion":       "https://www.notion.so",
    "trello":       "https://trello.com",
    "slack":        "https://app.slack.com",
    "zoom":         "https://zoom.us/join",
    "teams":        "https://teams.microsoft.com",
    # Dev / Tech
    "github":       "https://www.github.com",
    "gitlab":       "https://gitlab.com",
    "stackoverflow":"https://stackoverflow.com",
    "stack overflow":"https://stackoverflow.com",
    "codepen":      "https://codepen.io",
    "replit":       "https://replit.com",
    "vercel":       "https://vercel.com",
    "aws":          "https://console.aws.amazon.com",
    "azure":        "https://portal.azure.com",
    "gcp":          "https://console.cloud.google.com",
    "chatgpt":      "https://chat.openai.com",
    "claude":       "https://claude.ai",
    "gemini":       "https://gemini.google.com",
    "huggingface":  "https://huggingface.co",
    "kaggle":       "https://www.kaggle.com",
    # Shopping / Finance
    "amazon":       "https://www.amazon.com",
    "flipkart":     "https://www.flipkart.com",
    "ebay":         "https://www.ebay.com",
    "myntra":       "https://www.myntra.com",
    "meesho":       "https://www.meesho.com",
    "paytm":        "https://paytm.com",
    "phonepe":      "https://www.phonepe.com",
    "gpay":         "https://pay.google.com",
    "binance":      "https://www.binance.com",
    "coinbase":     "https://www.coinbase.com",
    "zerodha":      "https://kite.zerodha.com",
    # News / Sports
    "bbc":          "https://www.bbc.com/news",
    "cnn":          "https://www.cnn.com",
    "ndtv":         "https://www.ndtv.com",
    "thehindu":     "https://www.thehindu.com",
    "indiatimes":   "https://timesofindia.indiatimes.com",
    "espn":         "https://www.espn.com",
    "formula1":     "https://www.formula1.com",
    "f1":           "https://www.formula1.com",
    "motorsport":   "https://www.motorsport.com",
    # Travel / Maps
    "maps":         "https://maps.google.com",
    "google maps":  "https://maps.google.com",
    "booking":      "https://www.booking.com",
    "airbnb":       "https://www.airbnb.com",
    "makemytrip":   "https://www.makemytrip.com",
    # Other
    "wikipedia":    "https://www.wikipedia.org",
    "wiki":         "https://www.wikipedia.org",
    "archive":      "https://archive.org",
    "imdb":         "https://www.imdb.com",
    "goodreads":    "https://www.goodreads.com",
    "duolingo":     "https://www.duolingo.com",
    "coursera":     "https://www.coursera.org",
    "udemy":        "https://www.udemy.com",
    "leetcode":     "https://www.leetcode.com",
    "hackerrank":   "https://www.hackerrank.com",
    "translate":    "https://translate.google.com",
    "wolframalpha": "https://www.wolframalpha.com",
    "wolfram":      "https://www.wolframalpha.com",
}


class WebSkill:

    # ── Open Website ────────────────────────────────────────────────────────
    def open_website(self, target: str) -> str:
        """
        Open a website by name, shortcut, or full URL.
        Works offline — browser opens locally, no API key needed.
        """
        t = target.strip().lower()

        # 1. Direct URL (http/https)
        if target.startswith("http://") or target.startswith("https://"):
            webbrowser.open(target)
            return f"Opened {target}, sir."

        # 2. Exact shortcut match
        if t in WEBSITE_SHORTCUTS:
            url = WEBSITE_SHORTCUTS[t]
            webbrowser.open(url)
            return f"Opening {target.title()}, sir."

        # 3. Fuzzy match — key contains query or query contains key
        matches = [k for k in WEBSITE_SHORTCUTS if t in k or k in t]
        if matches:
            best = min(matches, key=len)   # prefer shortest/most specific match
            url = WEBSITE_SHORTCUTS[best]
            webbrowser.open(url)
            return f"Opening {best.title()}, sir."

        # 4. Domain-like (has dot, no spaces)
        if "." in target and " " not in target:
            url = "https://" + target
            webbrowser.open(url)
            return f"Opened {url}, sir."

        # 5. Fall back to Google search
        query = target.replace(" ", "+")
        url = f"https://www.google.com/search?q={query}"
        webbrowser.open(url)
        return f"No direct shortcut for '{target}', sir. Opened Google search."

    def list_websites(self) -> str:
        """Return a categorized list of all known website shortcuts."""
        categories = {
            "🎬 Video/Streaming": ["youtube","netflix","twitch","primevideo","hotstar","disneyplus","crunchyroll"],
            "🎵 Music":           ["spotify","soundcloud","gaana","jiosaavn"],
            "💬 Social":          ["instagram","facebook","twitter","reddit","linkedin","tiktok","discord","whatsapp","telegram"],
            "📧 Google Suite":    ["gmail","drive","docs","sheets","slides","calendar","meet"],
            "💻 Dev/Tech":        ["github","stackoverflow","chatgpt","claude","huggingface","leetcode"],
            "🛒 Shopping":        ["amazon","flipkart","ebay","myntra","meesho","paytm"],
            "📰 News/Sports":     ["bbc","cnn","ndtv","espn","formula1"],
            "🗂  Productivity":    ["notion","trello","slack","zoom","teams"],
        }
        lines = ["Known website shortcuts, sir:"]
        for cat, sites in categories.items():
            lines.append(f"  {cat}: " + ", ".join(sites))
        return "\n".join(lines)

    # ── Web Search ──────────────────────────────────────────────────────────
    def search(self, query: str) -> str:
        # Try DuckDuckGo first (if online)
        try:
            from duckduckgo_search import DDGS
            with DDGS() as d:
                results = list(d.text(query, max_results=4))
            if results:
                return "\n".join([f"• {r['title']}: {r['body'][:200]}" for r in results])
        except Exception:
            pass
        # Offline fallback: Wikipedia
        return self._wiki_search(query)

    def _wiki_search(self, query: str) -> str:
        try:
            import urllib.request, json, urllib.parse
            q = urllib.parse.quote(query)
            url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{q}"
            req = urllib.request.Request(url, headers={"User-Agent": "TARS/1.0"})
            with urllib.request.urlopen(req, timeout=5) as r:
                data = json.loads(r.read())
            return data.get("extract","")[:500] or f"No Wikipedia entry for: {query}"
        except Exception:
            return self._local_knowledge(query)

    def _local_knowledge(self, query: str) -> str:
        q = query.lower()
        KB = {
            "f1": "Formula 1 2024 champion: Max Verstappen (Red Bull). 2025 season ongoing.",
            "formula 1": "F1 teams: Red Bull, Ferrari, Mercedes, McLaren, Aston Martin, Alpine, Williams, Haas, Sauber, RB.",
            "fastest car": "Bugatti Chiron Super Sport 300+: 304.77 mph. Koenigsegg Jesko Absolut: 330 mph theoretical.",
            "ferrari": "Ferrari SF-24. Drivers: Charles Leclerc, Carlos Sainz. Founded 1939. Maranello, Italy.",
            "lamborghini": "Lamborghini Revuelto: 1001hp V12 hybrid. 0-62mph: 2.5s. Top speed: 217mph.",
            "porsche": "Porsche 911 GT3 RS: 518hp, 0-60 in 3.0s. Nürburgring: 6:49.328.",
            "mclaren": "McLaren P1: 903hp hybrid. 0-60: 2.8s.",
            "time": "I don't have real-time data in offline mode, sir.",
            "weather": "Weather data requires internet connection, sir.",
            "news": "News requires internet. Connect to get live updates, sir.",
        }
        for key, val in KB.items():
            if key in q:
                return val
        return f"Offline knowledge base has no entry for '{query}'. Connect to internet for live search, sir."
