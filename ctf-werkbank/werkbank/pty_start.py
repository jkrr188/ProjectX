"""Startet ein Programm mit dem Pseudo-Terminal auf Ein-/Ausgabe als steuerndem Terminal.

Wird von terminal.py in einer neuen Sitzung aufgerufen: `python3 pty_start.py programm argumente…`.
ssh fragt Passwörter über das steuernde Terminal ab, deshalb reicht ein bloßes Umleiten nicht.
"""

import fcntl
import os
import sys
import termios

if __name__ == "__main__":
    try:
        fcntl.ioctl(0, termios.TIOCSCTTY, 0)
    except OSError:
        pass
    try:
        os.execvp(sys.argv[1], sys.argv[1:])
    except OSError as fehler:
        print(f"{sys.argv[1]} lässt sich nicht starten: {fehler.strerror}")
        sys.exit(127)
