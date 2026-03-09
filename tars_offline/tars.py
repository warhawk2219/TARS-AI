"""
TARS OFFLINE — Full Local AI Assistant
Wake word: GHOST | Brain: Ollama | 100% Offline
No API keys required. Everything runs locally.
"""
import sys, os, subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

REQUIRED = [
    ("requests",         "requests"),
    ("pyttsx3",          "pyttsx3"),
    ("speech_recognition","SpeechRecognition"),
    ("pyaudio",          "pyaudio"),
    ("pyautogui",        "pyautogui"),
    ("psutil",           "psutil"),
    ("PIL",              "pillow"),
    ("colorama",         "colorama"),
    ("rich",             "rich"),
    ("win32api",         "pywin32"),
    ("yt_dlp",           "yt-dlp"),
    ("duckduckgo_search","duckduckgo-search"),
    ("sqlalchemy",       "sqlalchemy"),
    ("vosk",             "vosk"),
]

def install_deps():
    print("🔧 Checking dependencies (no API keys needed)...")
    for imp_name, pkg_name in REQUIRED:
        try:
            __import__(imp_name)
        except ImportError:
            print(f"  📦 Installing {pkg_name}...")
            subprocess.run([sys.executable,"-m","pip","install",pkg_name,"-q"], check=False)
    print("✅ All dependencies ready.\n")

def check_ollama():
    try:
        import requests
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        if r.status_code == 200:
            models = [m["name"] for m in r.json().get("models", [])]
            print(f"✅ Ollama running — models: {', '.join(models) if models else 'NONE'}")
            if not models:
                print("\n⚠  No models installed. Run ONE of:")
                print("     ollama pull mistral     (4GB, fast)")
                print("     ollama pull llama3       (8GB, best)")
                print("     ollama pull phi3         (2GB, lightweight)\n")
            return bool(models)
    except Exception:
        pass
    print("\n❌ Ollama is not running!")
    print("   ➜ Download: https://ollama.com")
    print("   ➜ Install and run: ollama pull mistral")
    print("   ➜ Then restart TARS\n")
    return False

def print_banner():
    print("\n" + "="*55)
    print("  ████████╗ █████╗ ██████╗ ███████╗")
    print("     ██╔══╝██╔══██╗██╔══██╗██╔════╝")
    print("     ██║   ███████║██████╔╝███████╗")
    print("     ██║   ██╔══██║██╔══██╗╚════██║")
    print("     ██║   ██║  ██║██║  ██║███████║")
    print("     ╚═╝   ╚═╝  ╚═╝╚═╝  ╚═╝╚══════╝")
    print("  Tactical Autonomous Response System")
    print("  ● Offline Brain: Ollama")
    print("  ● Wake Word: GHOST")
    print("  ● Memory: SQLite (local)")
    print("  ● Voice: pyttsx3 + vosk (offline)")
    print("  ● Zero API keys required")
    print("="*55 + "\n")

if __name__ == "__main__":
    print_banner()
    install_deps()
    if not check_ollama():
        cont = input("Ollama not ready. Continue anyway? (y/n): ").strip().lower()
        if cont != "y":
            sys.exit(0)
    from core.tars import TARS
    t = TARS()
    t.run()
