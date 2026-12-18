from protocol import empty, board_str


class Board:
    def __init__(self):
        self.cells = []
        for r in range(3):
            row = []
            for c in range(3):
                row.append(empty)
            self.cells.append(row)

    def reset(self):
        for r in range(3):
            for c in range(3):
                self.cells[r][c] = empty

    def inside(self, r, c):
        return 0 <= r < 3 and 0 <= c < 3

    def empty(self, r, c):
        if not self.inside(r, c):
            return False
        return self.cells[r][c] == empty

    def place(self, r, c, sym):
        if not self.empty(r, c):
            return False
        self.cells[r][c] = sym
        return True

    def full(self):
        for r in range(3):
            for c in range(3):
                if self.cells[r][c] == empty:
                    return False
        return True

    def winner(self):
        for i in range(3):
            if (self.cells[i][0] != empty
                    and self.cells[i][0] == self.cells[i][1]
                    and self.cells[i][1] == self.cells[i][2]):
                return self.cells[i][0]
            if (self.cells[0][i] != empty
                    and self.cells[0][i] == self.cells[1][i]
                    and self.cells[1][i] == self.cells[2][i]):
                return self.cells[0][i]
        if (self.cells[0][0] != empty
                and self.cells[0][0] == self.cells[1][1]
                and self.cells[1][1] == self.cells[2][2]):
            return self.cells[0][0]
        if (self.cells[0][2] != empty
                and self.cells[0][2] == self.cells[1][1]
                and self.cells[1][1] == self.cells[2][0]):
            return self.cells[0][2]
        return None

    def text(self):
        return board_str(self.cells)
