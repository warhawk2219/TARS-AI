"""TARS System Skills — Windows automation"""
import os, subprocess, webbrowser, pyautogui, psutil, platform
from datetime import datetime

class SystemSkill:

    def open_app(self, target: str) -> str:
        t = target.strip().lower()
        MAP = {
            "chrome":"chrome.exe","firefox":"firefox.exe","edge":"msedge.exe",
            "notepad":"notepad.exe","calculator":"calc.exe","paint":"mspaint.exe",
            "explorer":"explorer.exe","task manager":"taskmgr.exe","cmd":"cmd.exe",
            "terminal":"wt.exe","powershell":"powershell.exe","spotify":"spotify.exe",
            "discord":"discord.exe","vscode":"code.exe","vs code":"code.exe",
            "word":"winword.exe","excel":"excel.exe","outlook":"outlook.exe",
            "teams":"teams.exe","vlc":"vlc.exe","steam":"steam.exe",
            "settings":"ms-settings:","control panel":"control.exe",
            "camera":"microsoft.windows.camera:","clock":"ms-clock:",
            "maps":"bingmaps:","photos":"ms-photos:","calendar":"outlookcal:"
        }
        exe = MAP.get(t, target)
        try:
            if exe.startswith("ms-") or exe.endswith(":"):
                os.startfile(exe)
            else:
                subprocess.Popen(exe, shell=True)
            return f"Opened {target}, sir."
        except Exception as e:
            return f"Could not open {target}: {e}"

    def open_url(self, url: str) -> str:
        if not url.startswith("http"):
            url = "https://" + url
        webbrowser.open(url)
        return f"Opened {url}, sir."

    def screenshot(self, filename=None) -> str:
        if not filename:
            filename = f"TARS_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        path = os.path.join(os.path.expanduser("~"), "Pictures", filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        pyautogui.screenshot().save(path)
        return f"Screenshot saved: {path}"

    def sysinfo(self) -> str:
        cpu = psutil.cpu_percent(interval=1)
        ram = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        lines = [
            f"CPU: {cpu:.1f}%",
            f"RAM: {ram.percent}% ({ram.used//1024**3}GB/{ram.total//1024**3}GB)",
            f"Disk C: {disk.percent}% ({disk.used//1024**3}GB/{disk.total//1024**3}GB)",
            f"OS: {platform.system()} {platform.release()}",
        ]
        try:
            bat = psutil.sensors_battery()
            if bat: lines.append(f"Battery: {bat.percent:.0f}% {'⚡charging' if bat.power_plugged else '🔋on battery'}")
        except: pass
        return "\n".join(lines)

    def battery(self) -> str:
        try:
            bat = psutil.sensors_battery()
            if not bat: return "No battery detected (desktop?), sir."
            return f"Battery: {bat.percent:.0f}% — {'Charging' if bat.power_plugged else 'On battery'}. ~{int(bat.secsleft/60)} min remaining."
        except: return "Battery info unavailable."

    def type_text(self, text: str) -> str:
        import time; time.sleep(0.3)
        pyautogui.typewrite(text, interval=0.03)
        return f"Typed: {text}"

    def press_keys(self, keys: str) -> str:
        combo = [k.strip() for k in keys.replace("+",",").split(",")]
        pyautogui.hotkey(*combo)
        return f"Pressed: {keys}"

    def click(self, x: int, y: int) -> str:
        pyautogui.click(x, y)
        return f"Clicked at ({x},{y}), sir."

    def volume(self, action: str) -> str:
        from ctypes import cast, POINTER
        try:
            from comtypes import CLSCTX_ALL
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            devices = AudioUtilities.GetSpeakers()
            interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            vol = cast(interface, POINTER(IAudioEndpointVolume))
            if action == "up":
                cur = vol.GetMasterVolumeLevelScalar()
                vol.SetMasterVolumeLevelScalar(min(1.0, cur + 0.1), None)
                return f"Volume up: {min(100, int((cur+0.1)*100))}%"
            elif action == "down":
                cur = vol.GetMasterVolumeLevelScalar()
                vol.SetMasterVolumeLevelScalar(max(0.0, cur - 0.1), None)
                return f"Volume down: {max(0, int((cur-0.1)*100))}%"
            elif action == "mute":
                muted = vol.GetMute()
                vol.SetMute(not muted, None)
                return f"{'Unmuted' if muted else 'Muted'}, sir."
        except Exception:
            # Fallback via pyautogui keyboard
            key = {"up":"volumeup","down":"volumedown","mute":"volumemute"}.get(action,"volumeup")
            pyautogui.press(key)
            return f"Volume {action}, sir."

    def dark_mode(self) -> str:
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",0,winreg.KEY_SET_VALUE)
            winreg.SetValueEx(key,"AppsUseLightTheme",0,winreg.REG_DWORD,0)
            winreg.SetValueEx(key,"SystemUsesLightTheme",0,winreg.REG_DWORD,0)
            winreg.CloseKey(key)
            return "Dark mode enabled, sir."
        except Exception as e: return f"Dark mode failed: {e}"

    def light_mode(self) -> str:
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",0,winreg.KEY_SET_VALUE)
            winreg.SetValueEx(key,"AppsUseLightTheme",0,winreg.REG_DWORD,1)
            winreg.SetValueEx(key,"SystemUsesLightTheme",0,winreg.REG_DWORD,1)
            winreg.CloseKey(key)
            return "Light mode enabled, sir."
        except Exception as e: return f"Light mode failed: {e}"

    def lock(self) -> str:
        subprocess.run(["rundll32.exe","user32.dll,LockWorkStation"])
        return "Screen locked, sir."

    def shutdown(self, delay=60) -> str:
        subprocess.run(["shutdown","/s","/t",str(delay)])
        return f"Shutdown scheduled in {delay}s, sir. Type 'shutdown /a' in cmd to cancel."

    def restart(self, delay=60) -> str:
        subprocess.run(["shutdown","/r","/t",str(delay)])
        return f"Restart scheduled in {delay}s, sir."

    def clipboard(self, text: str) -> str:
        import pyperclip
        pyperclip.copy(text)
        return f"Copied to clipboard, sir."
