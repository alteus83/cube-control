"""
Aggiornamento automatico da GitHub.

- All'avvio (dopo 15 secondi) e poi ogni 6 ore chiede a GitHub qual e' l'ultima
  versione pubblicata di Cube Control (pagina "Releases" del progetto).
- Se e' piu' nuova di quella installata, nel menu del tasto destro e nelle
  Impostazioni compare "Aggiorna alla versione X".
- Con un clic: scarica l'installatore, controlla che sia integro (codice SHA-256
  pubblicato insieme), lo avvia in modo silenzioso e chiude Cube Control.
  L'installatore sostituisce il programma, tiene impostazioni e temi, e lo riapre.

Si disattiva con [aggiornamenti] controlla = false in config.toml.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from versione import VERSIONE

REPO = "alteus83/cube-control"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
PREFISSO_DOWNLOAD = f"https://github.com/{REPO}/releases/download/"
SETUP = re.compile(r"^CubeControl-Setup-[\d.]+\.exe$", re.I)
OGNI = 6 * 3600                                  # secondi tra un controllo e l'altro


def _numeri(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3])


def _scarica(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": f"CubeControl/{VERSIONE}",
                                               "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


class Aggiornamenti:
    def __init__(self, cfg):
        self._cfg = cfg
        self._blocco = threading.Lock()
        self.stato = {"attuale": VERSIONE, "controllato": False, "disponibile": False,
                      "versione": None, "note": "", "errore": None, "in_corso": None}
        self._setup_url = self._sha_url = None

    # ---------- controllo
    def attivo(self):
        return bool(self._cfg.get("aggiornamenti", {}).get("controlla", True))

    def avvia_controllo_periodico(self):
        def giro():
            time.sleep(15)
            while True:
                if self.attivo():
                    self.controlla()
                time.sleep(OGNI)
        threading.Thread(target=giro, daemon=True, name="aggiornamenti").start()

    def controlla(self):
        """Chiede a GitHub l'ultima versione. Restituisce lo stato aggiornato."""
        try:
            dati = json.loads(_scarica(API, timeout=15))
            nuova = str(dati.get("tag_name", "")).lstrip("vV")
            setup = sha = None
            for a in dati.get("assets", []):
                url = a.get("browser_download_url", "")
                if not url.startswith(PREFISSO_DOWNLOAD):
                    continue                         # scarico solo dal progetto Cube Control
                if SETUP.match(a.get("name", "")):
                    setup = url
                elif a.get("name", "").lower().endswith(".exe.sha256"):
                    sha = url
            with self._blocco:
                self._setup_url, self._sha_url = setup, sha
                self.stato.update(controllato=True, errore=None, versione=nuova or None,
                                  note=str(dati.get("body") or "")[:3000],
                                  disponibile=bool(nuova and setup and sha and _numeri(nuova) > _numeri(VERSIONE)))
            if self.stato["disponibile"]:
                print(f"Aggiornamento disponibile: versione {nuova} (installata {VERSIONE})")
        except Exception as e:  # noqa: BLE001 - niente internet, GitHub non raggiungibile...
            with self._blocco:
                self.stato.update(controllato=True, errore=f"controllo non riuscito ({e})")
        return dict(self.stato)

    # ---------- installazione
    def installa(self, chiudi_programma):
        """Scarica e avvia l'installatore, poi chiude Cube Control. Restituisce un messaggio."""
        if not getattr(sys, "frozen", False):
            return "Aggiornamento automatico disponibile solo nella versione installata (CubeControl.exe)"
        with self._blocco:
            if not self.stato["disponibile"] or not self._setup_url:
                return "Nessun aggiornamento disponibile"
            if self.stato["in_corso"]:
                return "Aggiornamento gia' in corso"
            self.stato["in_corso"] = "download"
            setup_url, sha_url, versione = self._setup_url, self._sha_url, self.stato["versione"]
        try:
            print(f"Scarico l'aggiornamento {versione}...")
            dati = _scarica(setup_url, timeout=300)
            atteso = _scarica(sha_url).decode("ascii", "replace").split()[0].lower()
            if hashlib.sha256(dati).hexdigest().lower() != atteso or dati[:2] != b"MZ":
                raise ValueError("il file scaricato non e' integro")
            cartella = Path(tempfile.gettempdir()) / "CubeControl-Aggiornamento"
            cartella.mkdir(exist_ok=True)
            file = cartella / f"CubeControl-Setup-{versione}.exe"
            file.write_bytes(dati)
            print("Avvio l'installatore e chiudo Cube Control")
            # /SILENT: solo la barra di avanzamento; l'installatore riapre Cube Control alla fine
            subprocess.Popen([str(file), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/SP-", "/AGGIORNAMENTO"],
                             cwd=str(cartella))
            self.stato["in_corso"] = "installazione"
            chiudi_programma()
            return "ok"
        except Exception as e:  # noqa: BLE001
            self.stato["in_corso"] = None
            print("Aggiornamento non riuscito:", e)
            return f"Aggiornamento non riuscito: {e}"
