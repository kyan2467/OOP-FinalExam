import socket
import sys
import threading

from database import Database
from game_room import GameRoom
from protocol import port as default_port, empty, join, move, quit, error


class ClientHandler(threading.Thread):
    def __init__(self, conn, room):
        super().__init__(daemon=True)
        self.conn = conn
        self.room = room
        self.lock = threading.Lock()
        self.name = "unknown"
        self.sym = empty
        self.closed = False

    def send(self, msg):
        with self.lock:
            if self.closed:
                return
            try:
                self.conn.sendall((msg + "\n").encode("utf-8"))
            except OSError:
                self.closed = True

    def run(self):
        joined = False
        reader = self.conn.makefile("r", encoding="utf-8")
        try:
            while True:
                line = reader.readline()
                if line == "":
                    break
                line = line.strip()
                if line == "":
                    continue
                parts = line.split()
                cmd = parts[0].upper()

                if cmd == join:
                    if joined:
                        self.send(error + " Already joined")
                    elif len(parts) < 2:
                        self.send(error + " JOIN requires a name")
                    elif len(parts[1]) > 20:
                        self.send(error + " Name too long")
                    else:
                        joined = self.room.join(self, parts[1])
                elif cmd == move:
                    if not joined:
                        self.send(error + " Join first")
                    elif len(parts) != 3:
                        self.send(error + " Usage: MOVE row col")
                    else:
                        try:
                            r = int(parts[1])
                            c = int(parts[2])
                            self.room.move(self, r, c)
                        except ValueError:
                            self.send(error + " Move coordinates must be numbers")
                elif cmd == quit:
                    break
                else:
                    self.send(error + " Unknown command: " + parts[0])
        except OSError as e:
            print(
                "[SERVER] Connection error with " + self.name + ": " + str(e),
                flush=True,
            )
        finally:
            self.closed = True
            try:
                reader.close()
            except OSError:
                pass
            if joined:
                self.room.leave(self)
            try:
                self.conn.close()
            except OSError:
                pass


class TicTacToeServer:
    def __init__(self, port, db_path):
        self.port = port
        self.db_path = db_path
        self.sock = None
        self.db = None
        self.running = False

    def start(self):
        self.db = Database(self.db_path)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("0.0.0.0", self.port))
        self.sock.listen(5)
        self.port = self.sock.getsockname()[1]
        self.running = True
        room = GameRoom(self.db)
        print(
            "[SERVER] Listening on port " + str(self.port)
            + " | DB: " + self.db_path,
            flush=True,
        )

        while self.running:
            try:
                conn, addr = self.sock.accept()
                conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                print("[SERVER] Client connected:", addr, flush=True)
                h = ClientHandler(conn, room)
                h.start()
            except OSError as e:
                if self.running:
                    print("[SERVER] Accept failed:", e, flush=True)

    def get_port(self):
        return self.port

    def stop(self):
        self.running = False
        if self.sock is not None:
            try:
                self.sock.close()
            except OSError:
                pass
        if self.db is not None:
            self.db.close()


def main():
    port = default_port
    if len(sys.argv) > 1:
        port = int(sys.argv[1])
    db_path = "tictactoe.db"
    if len(sys.argv) > 2:
        db_path = sys.argv[2]

    server = TicTacToeServer(port, db_path)
    try:
        server.start()
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down", flush=True)
    finally:
        server.stop()


if __name__ == "__main__":
    main()
