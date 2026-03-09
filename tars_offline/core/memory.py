"""
TARS Memory — Long-term SQLite-based persistent memory
Stores conversations, facts, preferences across all sessions
"""
import os, sqlite3, json
from datetime import datetime
from rich.console import Console
from rich.table import Table

console = Console()
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "memory", "tars.db")

class MemoryEngine:
    def __init__(self):
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        self.con = sqlite3.connect(DB_PATH, check_same_thread=False)
        self._init_db()

    def _init_db(self):
        cur = self.con.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT, user TEXT, tars TEXT
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS facts (
            key TEXT PRIMARY KEY, value TEXT, updated TEXT
        )""")
        cur.execute("""CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT, created TEXT
        )""")
        self.con.commit()

    def store(self, user: str, tars: str):
        self.con.execute(
            "INSERT INTO conversations (timestamp,user,tars) VALUES (?,?,?)",
            (datetime.now().isoformat(), user[:500], tars[:500])
        )
        self.con.commit()

    def remember(self, key: str, value: str):
        self.con.execute(
            "INSERT OR REPLACE INTO facts (key,value,updated) VALUES (?,?,?)",
            (key, value, datetime.now().isoformat())
        )
        self.con.commit()

    def recall(self, key: str) -> str:
        row = self.con.execute("SELECT value FROM facts WHERE key=?", (key,)).fetchone()
        return row[0] if row else ""

    def context(self) -> str:
        """Generate memory context for system prompt"""
        lines = []
        # Recent conversations
        rows = self.con.execute(
            "SELECT timestamp,user,tars FROM conversations ORDER BY id DESC LIMIT 8"
        ).fetchall()
        if rows:
            lines.append("Recent interactions (newest first):")
            for ts, u, t in rows:
                lines.append(f"  [{ts[:16]}] Sir: {u[:70]} | TARS: {t[:70]}")
        # Known facts
        facts = self.con.execute("SELECT key,value FROM facts ORDER BY updated DESC LIMIT 10").fetchall()
        if facts:
            lines.append("Known facts about sir:")
            for k, v in facts:
                lines.append(f"  {k}: {v}")
        return "\n".join(lines) if lines else "No previous memory."

    def save_note(self, content: str) -> str:
        self.con.execute("INSERT INTO notes (content,created) VALUES (?,?)", (content, datetime.now().isoformat()))
        self.con.commit()
        return f"Note saved, sir."

    def get_notes(self) -> str:
        rows = self.con.execute("SELECT content,created FROM notes ORDER BY id DESC LIMIT 20").fetchall()
        if not rows: return "No notes saved, sir."
        return "\n".join([f"[{r[1][:16]}] {r[0]}" for r in rows])

    def show(self):
        table = Table(title="◈ TARS Memory", border_style="red")
        table.add_column("Category", style="red")
        table.add_column("Data", style="white")
        count = self.con.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        facts = self.con.execute("SELECT COUNT(*) FROM facts").fetchone()[0]
        notes = self.con.execute("SELECT COUNT(*) FROM notes").fetchone()[0]
        table.add_row("Total conversations", str(count))
        table.add_row("Stored facts", str(facts))
        table.add_row("Notes", str(notes))
        for k, v in self.con.execute("SELECT key,value FROM facts").fetchall():
            table.add_row(f"  {k}", v)
        console.print(table)
