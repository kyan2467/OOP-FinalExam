import os
import shutil
import socket
import sqlite3
import tempfile
import threading
import time

from server import TicTacToeServer

ok = 0
bad = 0


class TestClient:
    def __init__(self, port, name):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=8)
        self.sock.settimeout(8)
        self.reader = self.sock.makefile("r", encoding="utf-8", newline="\n")
        self.send("JOIN " + name)

    def send(self, msg):
        self.sock.sendall((msg + "\n").encode("utf-8"))

    def read(self):
        line = self.reader.readline()
        if line == "":
            raise EOFError("server closed the connection")
        return line.rstrip("\r\n")

    def close(self):
        try:
            self.reader.close()
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


def expect(got, want, desc):
    check(want == got, desc + " [expected: " + want + ", got: " + got + "]")


def check(cond, desc):
    global ok, bad
    if cond:
        ok = ok + 1
        print("PASS:", desc, flush=True)
    else:
        bad = bad + 1
        print("FAIL:", desc, flush=True)


def serve(srv):
    try:
        srv.start()
    except Exception as e:
        print("[TEST] Server stopped:", e, flush=True)


def check_db(db):
    conn = sqlite3.connect(db)
    try:
        cur = conn.cursor()
        try:
            cur.execute("SELECT COUNT(*) FROM users")
            n = cur.fetchone()[0]
            check(n == 2, "DB has 2 users after two joins")

            cur.execute("SELECT player_x, player_o, result FROM matches")
            rows = cur.fetchall()
            check(len(rows) == 1, "DB recorded one match")
            if rows:
                px, po, res = rows[0]
                check(px == "Alice", "DB match player_x is Alice")
                check(po == "Bob", "DB match player_o is Bob")
                check(res == "X", "DB match result is X")
        finally:
            cur.close()
    finally:
        conn.close()


def main():
    tmp = tempfile.mkdtemp(prefix="ttt-test-")
    db = os.path.join(tmp, "test.db")
    srv = TicTacToeServer(0, db)

    t = threading.Thread(target=serve, args=(srv,), daemon=True)
    t.start()

    end = time.time() + 5
    while srv.get_port() == 0 and time.time() < end:
        time.sleep(0.02)
    port = srv.get_port()
    if port == 0:
        raise RuntimeError("Server did not start")
    print("Server started on port", port, flush=True)

    a = None
    b = None
    try:
        a = TestClient(port, "Alice")
        expect(a.read(), "WELCOME X", "Alice gets X")
        expect(a.read(), "WAITING", "Alice waits for opponent")

        b = TestClient(port, "Bob")
        expect(b.read(), "WELCOME O", "Bob gets O")
        expect(b.read(), "START O Alice", "Bob is told opponent is Alice")
        expect(b.read(), "BOARD ---------", "Bob sees empty board")
        expect(b.read(), "TURN X", "X moves first")

        expect(a.read(), "START X Bob", "Alice is told opponent is Bob")
        expect(a.read(), "BOARD ---------", "Alice sees empty board")
        expect(a.read(), "TURN X", "Alice is told it is her turn")

        a.send("MOVE 0 0")
        expect(a.read(), "BOARD X--------", "Alice sees her X placed")
        expect(a.read(), "TURN O", "Turn passes to O")
        expect(b.read(), "BOARD X--------", "Bob sees Alice's X placed")
        expect(b.read(), "TURN O", "Bob is told it is his turn")

        b.send("MOVE 0 1")
        expect(a.read(), "BOARD XO-------", "Alice sees Bob's O placed")
        expect(a.read(), "TURN X", "Turn passes to X")
        expect(b.read(), "BOARD XO-------", "Bob sees his O placed")
        expect(b.read(), "TURN X", "Bob is told it is X's turn")

        a.send("MOVE 0 1")
        expect(a.read(), "ERROR Invalid move", "Occupied cell is rejected")
        a.send("MOVE 3 3")
        expect(a.read(), "ERROR Invalid move", "Out-of-range cell is rejected")
        b.send("MOVE 1 0")
        expect(b.read(), "ERROR Not your turn", "Out-of-turn move is rejected")
        a.send("MOVE x y")
        expect(a.read(), "ERROR Move coordinates must be numbers", "Non-numeric move is rejected")
        a.send("HELLO")
        expect(a.read(), "ERROR Unknown command: HELLO", "Unknown command is rejected")

        a.send("MOVE 1 0")
        expect(a.read(), "BOARD XO-X-----", "Alice sees her second X placed")
        expect(a.read(), "TURN O", "Turn passes to O")
        expect(b.read(), "BOARD XO-X-----", "Bob sees the new board")
        expect(b.read(), "TURN O", "Bob is told it is his turn")

        b.send("MOVE 1 1")
        expect(a.read(), "BOARD XO-XO----", "Alice sees Bob's second O")
        expect(a.read(), "TURN X", "Turn passes to X")
        expect(b.read(), "BOARD XO-XO----", "Bob sees the new board")
        expect(b.read(), "TURN X", "Bob is told it is X's turn")

        a.send("MOVE 2 0")
        expect(a.read(), "BOARD XO-XO-X--", "Alice sees winning move on board")
        expect(a.read(), "WIN X", "Alice is told she wins")
        expect(b.read(), "BOARD XO-XO-X--", "Bob sees winning move on board")
        expect(b.read(), "WIN X", "Bob is told X wins")

        expect(a.read(), "START X Bob", "Rematch starts for Alice")
        expect(a.read(), "BOARD ---------", "Rematch board is empty")
        expect(a.read(), "TURN X", "X moves first in rematch")
        expect(b.read(), "START O Alice", "Rematch starts for Bob")
        expect(b.read(), "BOARD ---------", "Rematch board is empty for Bob")
        expect(b.read(), "TURN X", "Bob is told X moves first in rematch")

        check_db(db)

        b.close()
        expect(a.read(), "OPPONENT_LEFT", "Server tells Alice when Bob disconnects")
    finally:
        if a is not None:
            a.close()
        if b is not None:
            b.close()
        srv.stop()
        shutil.rmtree(tmp, ignore_errors=True)

    print(flush=True)
    print("Passed:", ok, ", Failed:", bad, flush=True)
    if bad > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
