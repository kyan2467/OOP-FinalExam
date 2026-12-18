import sqlite3
import threading


class Database:
    def __init__(self, path):
        self.lock = threading.Lock()
        self.conn = sqlite3.connect(path, check_same_thread=False)
        cur = self.conn.cursor()
        try:
            cur.execute(
                "CREATE TABLE IF NOT EXISTS users ("
                "name TEXT PRIMARY KEY, "
                "joined_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
            )
            cur.execute(
                "CREATE TABLE IF NOT EXISTS matches ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, "
                "player_x TEXT NOT NULL, "
                "player_o TEXT NOT NULL, "
                "result TEXT NOT NULL, "
                "played_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)"
            )
            self.conn.commit()
        finally:
            cur.close()

    def add_user(self, name):
        with self.lock:
            try:
                self.conn.execute(
                    "INSERT OR IGNORE INTO users(name) VALUES (?)", (name,)
                )
                self.conn.commit()
            except sqlite3.Error as e:
                print("[DB] add_user failed:", e, flush=True)

    def add_match(self, px, po, res):
        with self.lock:
            try:
                self.conn.execute(
                    "INSERT INTO matches(player_x, player_o, result) VALUES (?, ?, ?)",
                    (px, po, res),
                )
                self.conn.commit()
            except sqlite3.Error as e:
                print("[DB] add_match failed:", e, flush=True)

    def close(self):
        with self.lock:
            try:
                self.conn.close()
            except sqlite3.Error as e:
                print("[DB] close failed:", e, flush=True)
