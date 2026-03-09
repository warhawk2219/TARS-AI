"""TARS Notes Skill"""
import os, sqlite3
from datetime import datetime

DB = os.path.join(os.path.dirname(__file__), "..", "memory", "tars.db")

class NotesSkill:
    def _con(self):
        c = sqlite3.connect(DB, check_same_thread=False)
        c.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, content TEXT, created TEXT)")
        c.commit(); return c

    def save(self, content: str) -> str:
        con = self._con()
        con.execute("INSERT INTO notes (content,created) VALUES (?,?)", (content, datetime.now().isoformat()))
        con.commit(); con.close()
        return f"Note saved, sir."

    def read(self) -> str:
        con = self._con()
        rows = con.execute("SELECT content,created FROM notes ORDER BY id DESC LIMIT 20").fetchall()
        con.close()
        if not rows: return "No notes yet, sir."
        return "\n".join([f"[{r[1][:16]}] {r[0]}" for r in rows])
