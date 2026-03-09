"""TARS Reminder Skill"""
import threading, time

class ReminderSkill:
    def __init__(self, voice, callback):
        self.voice = voice
        self.callback = callback
        self.reminders = []
        self._lock = threading.Lock()

    def set(self, message: str, minutes: float = 5) -> str:
        seconds = minutes * 60
        fire_at = time.time() + seconds
        with self._lock:
            self.reminders.append({"msg": message, "fire_at": fire_at, "fired": False})
        m = int(minutes)
        return f"Reminder set for {m} minute{'s' if m!=1 else ''}: '{message}', sir."

    def run_loop(self):
        while True:
            now = time.time()
            with self._lock:
                for r in self.reminders:
                    if not r["fired"] and r["fire_at"] <= now:
                        r["fired"] = True
                        threading.Thread(target=self.callback, args=(r["msg"],), daemon=True).start()
            time.sleep(5)
