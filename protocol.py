port = 5555

empty = "-"
X = "X"
O = "O"

join = "JOIN"
move = "MOVE"
quit = "QUIT"

welcome = "WELCOME"
waiting = "WAITING"
start = "START"
board = "BOARD"
turn = "TURN"
win = "WIN"
draw = "DRAW"
opp_left = "OPPONENT_LEFT"
error = "ERROR"


def board_str(grid):
    s = ""
    for row in grid:
        for cell in row:
            s = s + cell
    return s
