import threading

from board import Board
from protocol import (
    X, O, welcome, waiting, start, board, turn, win, draw,
    opp_left, error,
)


class GameRoom:
    def __init__(self, db):
        self.db = db
        self.board = Board()
        self.players = [None, None]
        self.turn = X
        self.active = False
        self.round = 0
        self.lock = threading.RLock()

    def join(self, client, name):
        with self.lock:
            slot = -1
            if self.players[0] is None:
                slot = 0
            elif self.players[1] is None:
                slot = 1
            if slot == -1:
                client.send(error + " Room is full")
                return False

            if slot == 0:
                sym = X
            else:
                sym = O

            client.name = name
            client.sym = sym
            self.players[slot] = client
            self.db.add_user(name)
            client.send(welcome + " " + sym)
            print("[ROOM] " + name + " joined as " + sym, flush=True)

            if self.players[0] is None or self.players[1] is None:
                client.send(waiting)
                return True

            self.start()
            return True

    def start(self):
        self.round = self.round + 1
        self.board.reset()
        self.turn = X
        self.active = True
        self.send_start(self.players[0])
        self.send_start(self.players[1])
        self.send_board()
        self.send_all(turn + " " + self.turn)
        print(
            "[ROOM] New game: " + self.players[0].name + " (X) vs "
            + self.players[1].name + " (O)",
            flush=True,
        )

    def send_start(self, client):
        if client.sym == X:
            i = 0
        else:
            i = 1
        other = self.players[1 - i]
        client.send(start + " " + client.sym + " " + other.name)

    def move(self, client, r, c):
        with self.lock:
            if not self.active:
                client.send(error + " Game is not active")
                return
            if client is not self.players[0] and client is not self.players[1]:
                client.send(error + " Not in game")
                return
            if client.sym != self.turn:
                client.send(error + " Not your turn")
                return
            if not self.board.place(r, c, client.sym):
                client.send(error + " Invalid move")
                return

            self.send_board()

            w = self.board.winner()
            if w is not None:
                self.finish(win + " " + w, w)
                return
            if self.board.full():
                self.finish(draw, "DRAW")
                return

            if self.turn == X:
                self.turn = O
            else:
                self.turn = X
            self.send_all(turn + " " + self.turn)

    def finish(self, msg, res):
        self.active = False
        rid = self.round
        self.db.add_match(self.players[0].name, self.players[1].name, res)
        print(
            "[ROOM] " + self.players[0].name + " (X) vs "
            + self.players[1].name + " (O): " + res,
            flush=True,
        )
        self.send_all(msg)

        t = threading.Timer(2.0, self.rematch, args=(rid,))
        t.daemon = True
        t.start()

    def rematch(self, rid):
        with self.lock:
            if self.active:
                return
            if self.round != rid:
                return
            if self.players[0] is None or self.players[1] is None:
                return
            self.start()

    def leave(self, client):
        with self.lock:
            for i in range(2):
                if self.players[i] is client:
                    self.players[i] = None
                    self.active = False
                    self.board.reset()
                    other = self.players[1 - i]
                    if other is not None:
                        other.send(opp_left)
                    print("[ROOM] " + client.name + " left", flush=True)
                    return

    def send_board(self):
        self.send_all(board + " " + self.board.text())

    def send_all(self, msg):
        for p in self.players:
            if p is not None:
                p.send(msg)
