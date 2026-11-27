"""
Prepara il testo della pagina GitHub "Releases" per una versione:
prende la sezione "## X.Y.Z" da NOVITA.md e aggiunge come installare.
Uso: python strumenti/note_rilascio.py 1.4.0 > note.md
"""
import re
import sys
from pathlib import Path

versione = sys.argv[1]
testo = (Path(__file__).resolve().parent.parent / "NOVITA.md").read_text(encoding="utf-8")
m = re.search(rf"^## {re.escape(versione)}\b.*?$\n(.*?)(?=^## |\Z)", testo, re.M | re.S)
novita = m.group(1).strip() if m else "Vedi NOVITA.md."
sys.stdout.reconfigure(encoding="utf-8")
print(f"""{novita}

---
**Prima installazione:** scarica `CubeControl-Setup-{versione}.exe` qui sotto e aprilo: la procedura
guidata fa tutto (anche il driver PawnIO per le temperature).

**Hai già Cube Control?** Non serve scaricare niente: tasto destro sulla schermata piccola →
"Aggiorna alla versione {versione}". Impostazioni e temi restano.""")
