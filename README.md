# OOP Final Exam

**Group Members**

| NRP | Name |
| :---: | :---: |
| 5025251012 | Khumaidy Syafiq El Maududy |
| 5025251015 | Renato Kiran Arisandi |
| 5025251016 | Keven John Gondowardojo |

## Tic-Tac-Toe (Python GUI + Socket + SQLite)

### Requirements

Python 3.10 or newer with tkinter, included in the standard Windows installer.

### How to run

1. Start the server: `run_server.bat`
   Optional arguments: `run_server.bat 5555 tictactoe.db`
2. Start two clients: `run_client.bat`, run it twice.
3. In each client keep Host localhost and Port 5555, enter a name of 1 to 20 characters without spaces, then click Connect.
   The first player waits as X. The second player joins as O and the game starts.
4. After a win or draw the match is saved in `tictactoe.db` and a new game starts after 2 seconds.
   Click Disconnect or close the window to leave.

### How to test

Run `run_test.bat`, or run: `python test_integration.py`

The test starts a real server on a free port, connects two socket clients, plays a full game, and checks validation errors, rematch, database rows, and disconnect handling.

Expected result: Passed: 46 , Failed: 0
