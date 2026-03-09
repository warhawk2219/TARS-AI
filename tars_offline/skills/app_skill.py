"""TARS App Skill — Open & Install Apps (Offline, No API Key)"""
import os
import subprocess
import webbrowser

# ── Expanded App Launch Map ─────────────────────────────────────────────────
APP_MAP = {
    # Browsers
    "chrome":           "chrome.exe",
    "google chrome":    "chrome.exe",
    "firefox":          "firefox.exe",
    "edge":             "msedge.exe",
    "microsoft edge":   "msedge.exe",
    "brave":            "brave.exe",
    "opera":            "opera.exe",
    "tor":              "tor browser\\start tor browser.exe",
    # Media Players
    "vlc":              "vlc.exe",
    "media player":     "wmplayer.exe",
    "windows media":    "wmplayer.exe",
    "groove":           "mswindowsmusic:",
    "movies":           "mswindowsvideo:",
    "photos":           "ms-photos:",
    # Music
    "spotify":          "spotify.exe",
    "itunes":           "itunes.exe",
    "winamp":           "winamp.exe",
    "foobar":           "foobar2000.exe",
    "foobar2000":       "foobar2000.exe",
    "aimp":             "aimp.exe",
    "musicbee":         "musicbee.exe",
    # Communication
    "discord":          "discord.exe",
    "teams":            "teams.exe",
    "slack":            "slack.exe",
    "zoom":             "zoom.exe",
    "skype":            "skype.exe",
    "whatsapp":         "whatsapp:",
    "telegram":         "telegram.exe",
    # Office / Productivity
    "word":             "winword.exe",
    "excel":            "excel.exe",
    "powerpoint":       "powerpnt.exe",
    "outlook":          "outlook.exe",
    "onenote":          "onenote.exe",
    "notepad":          "notepad.exe",
    "notepad++":        "notepad++.exe",
    "wordpad":          "wordpad.exe",
    "libreoffice":      "soffice.exe",
    "libre":            "soffice.exe",
    # Development
    "vscode":           "code.exe",
    "vs code":          "code.exe",
    "visual studio":    "devenv.exe",
    "pycharm":          "pycharm64.exe",
    "intellij":         "idea64.exe",
    "android studio":   "studio64.exe",
    "git bash":         "git-bash.exe",
    "sublime":          "sublime_text.exe",
    "atom":             "atom.exe",
    "cursor":           "cursor.exe",
    # Games / Launchers
    "steam":            "steam.exe",
    "epic":             "epicgameslauncher.exe",
    "epic games":       "epicgameslauncher.exe",
    "xbox":             "ms-xbox:",
    "origin":           "origin.exe",
    "battle.net":       "battle.net.exe",
    "roblox":           "robloxplayerlauncher.exe",
    "minecraft":        "minecraftlauncher.exe",
    # System Tools
    "cmd":              "cmd.exe",
    "terminal":         "wt.exe",
    "powershell":       "powershell.exe",
    "explorer":         "explorer.exe",
    "file explorer":    "explorer.exe",
    "task manager":     "taskmgr.exe",
    "registry":         "regedit.exe",
    "control panel":    "control.exe",
    "settings":         "ms-settings:",
    "calculator":       "calc.exe",
    "paint":            "mspaint.exe",
    "snipping tool":    "snippingtool.exe",
    "sticky notes":     "stikynot.exe",
    "clock":            "ms-clock:",
    "calendar":         "outlookcal:",
    "maps":             "bingmaps:",
    "camera":           "microsoft.windows.camera:",
    "store":            "ms-windows-store:",
    # Design / Creative
    "photoshop":        "photoshop.exe",
    "illustrator":      "illustrator.exe",
    "premiere":         "premiere.exe",
    "after effects":    "afterfx.exe",
    "figma":            "figma.exe",
    "canva":            "canva.exe",
    "gimp":             "gimp-2.10.exe",
    "inkscape":         "inkscape.exe",
    "obs":              "obs64.exe",
    "obs studio":       "obs64.exe",
    "blender":          "blender.exe",
    # Utilities
    "winrar":           "winrar.exe",
    "7zip":             "7zfm.exe",
    "7-zip":            "7zfm.exe",
    "ccleaner":         "ccleaner.exe",
    "everything":       "everything.exe",
    "rufus":            "rufus.exe",
    "putty":            "putty.exe",
    "winscp":           "winscp.exe",
    "anydesk":          "anydesk.exe",
    "teamviewer":       "teamviewer.exe",
    "virtualbox":       "virtualbox.exe",
    "vmware":           "vmware.exe",
    "docker":           "docker desktop.exe",
    # Security
    "windows defender": "windowsdefender:",
    "bitdefender":      "bdagent.exe",
    "malwarebytes":     "mbam.exe",
    "avast":            "avastui.exe",
}

# Apps that use ms-protocol URIs (no .exe, use os.startfile)
MS_PROTOCOLS = {"ms-", "bingmaps:", "outlookcal:", "microsoft.windows", "mswindows"}


class AppSkill:

    def open_app(self, name: str) -> str:
        """
        Open an installed app by name. 100% offline, no API key.
        Supports 80+ apps with fuzzy matching fallback.
        """
        t = name.strip().lower()

        # 1. Exact match in map
        exe = APP_MAP.get(t)

        # 2. Fuzzy match
        if not exe:
            matches = [k for k in APP_MAP if t in k or k in t]
            if matches:
                best = min(matches, key=len)
                exe = APP_MAP[best]
                name = best  # use canonical name for response

        # 3. Launch
        if exe:
            return self._launch(exe, name)

        # 4. Try raw name as exe (user may have typed exact exe name)
        return self._launch(name, name)

    def _launch(self, exe: str, label: str) -> str:
        try:
            # MS protocol URIs (settings, xbox, store, etc.)
            if any(exe.startswith(p) or exe == p for p in MS_PROTOCOLS) or exe.endswith(":"):
                os.startfile(exe)
                return f"Opened {label.title()}, sir."

            # Normal executable
            subprocess.Popen(exe, shell=True,
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
            return f"Launched {label.title()}, sir."
        except Exception as e:
            return f"Could not open '{label}', sir. Error: {e}"

    def list_apps(self) -> str:
        """List all known app shortcuts."""
        names = sorted(set(APP_MAP.keys()))
        cols = [names[i:i+6] for i in range(0, len(names), 6)]
        lines = ["Known app shortcuts, sir:"]
        for row in cols:
            lines.append("  " + ",  ".join(row))
        return "\n".join(lines)

    def install(self, name: str) -> str:
        """Install an app via winget (requires internet)."""
        try:
            r = subprocess.run(
                ["winget", "install", "--silent",
                 "--accept-package-agreements",
                 "--accept-source-agreements", name],
                capture_output=True, text=True, timeout=180
            )
            return f"Installed {name}, sir." if r.returncode == 0 \
                else f"winget: {(r.stdout or r.stderr)[:200]}"
        except FileNotFoundError:
            return "winget not available. Install 'App Installer' from Microsoft Store, sir."
        except subprocess.TimeoutExpired:
            return f"Install timed out. Try manually: winget install {name}"

    def close_app(self, name: str) -> str:
        """Force-close a running app by process name."""
        t = name.strip().lower()
        exe = APP_MAP.get(t, name)
        # strip path, keep just filename
        proc = os.path.basename(exe).replace(":", "")
        if not proc.endswith(".exe"):
            proc += ".exe"
        try:
            r = subprocess.run(["taskkill", "/f", "/im", proc],
                               capture_output=True, text=True)
            if r.returncode == 0:
                return f"Closed {name}, sir."
            return f"Couldn't close {name}: {r.stderr.strip()[:100]}"
        except Exception as e:
            return f"Close failed: {e}"
