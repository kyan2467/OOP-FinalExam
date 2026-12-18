import queue
import socket
import threading
import tkinter as tk

from protocol import (
    port as default_port, empty, X, O, welcome, waiting, start, board, turn,
    win, draw, opp_left, error, join, move, quit,
)

x_color = "#1E5AC8"
o_color = "#C83C28"


def err_msg(e):
    msg = str(e)
    if msg == "":
        return e.__class__.__name__
    return msg


class TicTacToeClient:
    def __init__(self, root):
        self.root = root
        self.root.title("Tic-Tac-Toe")
        self.root.geometry("480x570")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.sock = None
        self.reader = None
        self.writer = None
        self.connected = False
        self.sym = empty
        self.turn = False
        self.opp = ""
        self.events = queue.Queue()

        top = tk.Frame(root, padx=8, pady=8)
        top.pack(side="top", fill="x")

        tk.Label(top, text="Host:").grid(row=0, column=0, sticky="w")
        self.host = tk.Entry(top, width=14)
        self.host.insert(0, "localhost")
        self.host.grid(row=0, column=1, padx=(0, 6))

        tk.Label(top, text="Port:").grid(row=0, column=2, sticky="w")
        self.port = tk.Entry(top, width=6)
        self.port.insert(0, str(default_port))
        self.port.grid(row=0, column=3, padx=(0, 6))

        self.conn_btn = tk.Button(top, text="Connect", command=self.on_connect)
        self.conn_btn.grid(row=0, column=4)

        tk.Label(top, text="Name:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.name = tk.Entry(top, width=14)
        self.name.insert(0, "Player")
        self.name.grid(row=1, column=1, columnspan=4, sticky="w", pady=(6, 0))

        grid = tk.Frame(root)
        grid.pack(padx=10, pady=6)
        self.cells = [[None, None, None], [None, None, None], [None, None, None]]
        for r in range(3):
            for c in range(3):
                b = tk.Button(
                    grid,
                    text="",
                    width=4,
                    height=2,
                    font=("Arial", 34, "bold"),
                    state="disabled",
                )
                b.configure(command=self.cell_cmd(r, c))
                b.grid(row=r, column=c, padx=3, pady=3)
                self.cells[r][c] = b

        self.status = tk.Label(root, text="Not connected", wraplength=440, justify="center")
        self.status.pack(side="bottom", pady=10)

        self.root.after(50, self.pump)

    def cell_cmd(self, r, c):
        def cmd():
            self.on_cell(r, c)
        return cmd

    def on_connect(self):
        if self.connected:
            self.disconnect("Disconnected.")
        else:
            self.connect()

    def connect(self):
        host = self.host.get().strip()
        port_text = self.port.get().strip()
        name = self.name.get().strip()

        if host == "" or name == "":
            self.say("Enter host and name.")
            return
        if " " in name or len(name) > 20:
            self.say("Name must be 1-20 characters without spaces.")
            return
        try:
            port = int(port_text)
        except ValueError:
            self.say("Invalid port.")
            return

        self.conn_btn.config(state="disabled")
        self.say("Connecting to " + host + ":" + str(port) + "...")

        t = threading.Thread(target=self.do_connect, args=(host, port, name), daemon=True)
        t.start()

    def do_connect(self, host, port, name):
        try:
            sock = socket.create_connection((host, port), timeout=3)
            sock.settimeout(None)
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            reader = sock.makefile("r", encoding="utf-8")
            writer = sock.makefile("w", encoding="utf-8", newline="\n")
            self.events.put(("connected", sock, reader, writer, name))
        except OSError as e:
            self.events.put(("failed", err_msg(e)))

    def on_connected(self, sock, reader, writer, name):
        self.sock = sock
        self.reader = reader
        self.writer = writer
        self.connected = True
        self.sym = empty
        self.turn = False
        self.opp = ""
        self.reset_board()

        self.conn_btn.config(text="Disconnect", state="normal")
        self.host.config(state="disabled")
        self.port.config(state="disabled")
        self.name.config(state="disabled")

        self.send(join + " " + name)
        self.say("Connected as " + name + ". Waiting for server...")

        t = threading.Thread(target=self.read_loop, args=(sock, reader), daemon=True)
        t.start()

    def read_loop(self, src, reader):
        reason = "Server closed the connection."
        try:
            while True:
                line = reader.readline()
                if line == "":
                    break
                self.events.put(("line", src, line.strip()))
        except OSError as e:
            reason = "Connection to server lost (" + err_msg(e) + ")."
        self.events.put(("lost", src, reason))

    def pump(self):
        while True:
            try:
                ev = self.events.get_nowait()
            except queue.Empty:
                break

            kind = ev[0]
            if kind == "connected":
                self.on_connected(ev[1], ev[2], ev[3], ev[4])
            elif kind == "failed":
                if not self.connected:
                    self.conn_btn.config(state="normal")
                    self.say("Cannot connect: " + ev[1] + " (is the server running?)")
            elif kind == "line":
                if ev[1] is self.sock:
                    self.on_line(ev[2])
            elif kind == "lost":
                if ev[1] is self.sock:
                    self.on_lost(ev[2])

        self.root.after(50, self.pump)

    def on_lost(self, reason):
        s = self.sock
        rd = self.reader
        w = self.writer
        self.clear()
        self.reset_ui(reason)
        self.close_quiet(w)
        self.close_quiet(rd)
        self.close_quiet(s)

    def disconnect(self, msg):
        s = self.sock
        w = self.writer
        if w is not None:
            try:
                w.write(quit + "\n")
                w.flush()
            except OSError:
                pass
        self.clear()
        self.reset_ui(msg)
        self.close_quiet(w)
        self.close_quiet(s)

    def clear(self):
        self.connected = False
        self.turn = False
        self.sym = empty
        self.opp = ""
        self.sock = None
        self.reader = None
        self.writer = None

    def reset_ui(self, msg):
        self.reset_board()
        self.conn_btn.config(text="Connect", state="normal")
        self.host.config(state="normal")
        self.port.config(state="normal")
        self.name.config(state="normal")
        self.say(msg)

    def close_quiet(self, stream):
        if stream is not None:
            try:
                stream.close()
            except OSError:
                pass

    def on_line(self, line):
        if line == "":
            return
        parts = line.split(maxsplit=1)
        cmd = parts[0]
        arg = ""
        if len(parts) > 1:
            arg = parts[1]

        if cmd == welcome:
            if arg != "":
                self.sym = arg[0]
            self.say("You are " + self.sym + ". Waiting for an opponent...")
        elif cmd == waiting:
            self.say("You are " + self.sym + ". Waiting for an opponent...")
        elif cmd == start:
            sp = arg.split(maxsplit=1)
            if len(sp) == 2:
                self.sym = sp[0]
                self.opp = sp[1]
            self.reset_board()
            self.turn = False
            self.say("New game vs " + self.opp + " - you are " + self.sym)
        elif cmd == board:
            self.draw_board(arg)
        elif cmd == turn:
            self.turn = (arg == self.sym)
            if self.turn:
                self.say("Your turn (" + self.sym + ")")
            else:
                self.say("Opponent's turn (" + arg + ")")
            self.refresh()
        elif cmd == win:
            self.turn = False
            if arg == self.sym:
                self.say("You win!")
            else:
                self.say("You lose - " + self.opp + " wins.")
            self.refresh()
        elif cmd == draw:
            self.turn = False
            self.say("Draw!")
            self.refresh()
        elif cmd == opp_left:
            self.turn = False
            self.opp = ""
            self.reset_board()
            self.say("Opponent left. Waiting for a new opponent...")
        elif cmd == error:
            self.say("Error: " + arg)
        else:
            self.say("Unknown server message: " + line)

    def draw_board(self, cells):
        n = len(cells)
        if n > 9:
            n = 9
        for i in range(n):
            cell = cells[i]
            b = self.cells[i // 3][i % 3]
            color = "black"
            if cell == X:
                color = x_color
            elif cell == O:
                color = o_color
            if cell == empty:
                b.config(text="", fg=color, disabledforeground=color)
            else:
                b.config(text=cell, fg=color, disabledforeground=color)
        self.refresh()

    def refresh(self):
        for r in range(3):
            for c in range(3):
                b = self.cells[r][c]
                free = (b.cget("text") == "")
                if self.connected and self.turn and free:
                    b.config(state="normal")
                else:
                    b.config(state="disabled")

    def reset_board(self):
        for r in range(3):
            for c in range(3):
                b = self.cells[r][c]
                b.config(text="", state="disabled")

    def on_cell(self, r, c):
        if not self.connected or not self.turn:
            return
        if self.cells[r][c].cget("text") != "":
            return
        self.turn = False
        self.refresh()
        self.send(move + " " + str(r) + " " + str(c))

    def send(self, msg):
        if not self.connected or self.writer is None:
            return
        try:
            self.writer.write(msg + "\n")
            self.writer.flush()
        except OSError as e:
            self.say("Could not send: " + err_msg(e))

    def say(self, msg):
        self.status.config(text=msg)

    def on_close(self):
        w = self.writer
        if w is not None:
            try:
                w.write(quit + "\n")
                w.flush()
            except OSError:
                pass
        self.close_quiet(w)
        self.close_quiet(self.sock)
        self.root.destroy()


def main():
    root = tk.Tk()
    TicTacToeClient(root)
    root.mainloop()


if __name__ == "__main__":
    main()
