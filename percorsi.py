"""
Cartella del programma.

- Avviato con Python: la cartella dei file .py.
- Avviato come CubeControl.exe: la cartella dell'exe. Li' accanto ci sono config.toml,
  temi, ui e librerie, cosi' restano modificabili con il Blocco note.
"""
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    BASE = Path(sys.executable).resolve().parent
else:
    BASE = Path(__file__).resolve().parent

LIBRERIE = BASE / "librerie"
