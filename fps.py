"""
Lettura degli FPS SENZA RTSS, con PresentMon (programma gratuito e open source di Intel).

PresentMon legge da Windows (sistema ETW) ogni fotogramma che i programmi
disegnano a schermo e lo stampa. Questo modulo lo avvia in sottofondo (senza
finestra), legge le righe che stampa e calcola gli FPS del gioco in corso,
riconoscendo anche il nome del programma.

Serve l'avvio come amministratore (lo fa gia' avvia.bat).
Se PresentMon non c'e' o non parte, si usa RTSS come ripiego (se e' acceso).
"""
import atexit
import csv
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

from rtss import LettoreRTSS

from percorsi import LIBRERIE as CARTELLA_LIBRERIE

FINESTRA_S = 1.5          # gli FPS sono la media degli ultimi 1,5 secondi
MIN_FOTOGRAMMI = 3        # meno di cosi' = il programma non sta davvero disegnando
NOME_SESSIONE = "CubeControl"
CREATE_NO_WINDOW = 0x08000000

# Opzioni di PresentMon. Se la prima serie non parte, si prova la seconda.
VARIANTI = [["--v1_metrics", "--no_track_gpu", "--no_track_input"], []]

# Programmi che disegnano di continuo ma NON sono giochi (desktop, browser, launcher...)
IGNORA_DI_BASE = {
    "dwm.exe", "explorer.exe", "searchhost.exe", "searchapp.exe", "shellexperiencehost.exe",
    "startmenuexperiencehost.exe", "textinputhost.exe", "applicationframehost.exe",
    "widgets.exe", "lockapp.exe", "systemsettings.exe", "taskmgr.exe", "notepad.exe",
    "msedge.exe", "msedgewebview2.exe", "chrome.exe", "firefox.exe", "opera.exe", "brave.exe",
    "steamwebhelper.exe", "steam.exe", "epicgameslauncher.exe", "galaxyclient.exe",
    "discord.exe", "spotify.exe", "python.exe", "pythonw.exe", "streamdeck.exe",
    "aida64.exe", "rtss.exe", "msiafterburner.exe", "nvidia overlay.exe", "nvcontainer.exe",
    "presentmon.exe", "obs64.exe", "cubecontrol.exe",
    # launcher dei giochi (disegnano anche loro, ma non sono giochi)
    "rsi launcher.exe", "battle.net.exe", "eadesktop.exe", "eabackgroundservice.exe",
    "ubisoftconnect.exe", "upc.exe", "xboxpcapp.exe", "gamingservices.exe",
    "riotclientux.exe", "riotclientservices.exe", "rockstarlauncher.exe", "launcher.exe",
    "playnite.desktopapp.exe", "playnite.fullscreenapp.exe", "heroicgameslauncher.exe",
    # programmi normali che disegnano come un gioco (fatti con Electron e simili)
    "claude.exe", "code.exe", "ms-teams.exe", "teams.exe", "whatsapp.exe", "telegram.exe",
    "slack.exe", "notion.exe", "obsidian.exe", "elgato stream deck.exe",
}


def trova_presentmon():
    """Cerca PresentMon*.exe nella cartella "librerie" (prende il piu' recente)."""
    if not CARTELLA_LIBRERIE.exists():
        return None
    trovati = sorted(CARTELLA_LIBRERIE.glob("PresentMon*.exe"),
                     key=lambda p: p.stat().st_mtime, reverse=True)
    return trovati[0] if trovati else None


class LettoreFPS:
    """Lettore basato su PresentMon."""

    def __init__(self, cfg=None, exe=None):
        cfg = cfg or {}
        self.exe = exe or trova_presentmon()
        self.ignora = IGNORA_DI_BASE | {str(x).lower() for x in cfg.get("ignora", [])}
        self.forzato = str(cfg.get("programma", "")).strip().lower()
        self.errore = None
        self.pronto = False          # True quando PresentMon ha iniziato a mandare dati
        self._frames = {}            # nome programma -> ultimi fotogrammi (istante, ms)
        self._pid = {}               # nome programma -> numero del processo
        self._lock = threading.Lock()
        self._ferma = threading.Event()
        self._proc = None
        self._corrente = None
        self._thread = None
        if self.exe is None:
            self.errore = "PresentMon non trovato (esegui installa.bat)"
        else:
            self._thread = threading.Thread(target=self._ciclo, daemon=True)
            self._thread.start()
            atexit.register(self.chiudi)

    # ------------------------------------------------- sottofondo: legge PresentMon
    def _ciclo(self):
        variante = 0
        while not self._ferma.is_set():
            inizio = time.monotonic()
            try:
                ok = self._esegui(variante)
            except Exception as e:  # noqa: BLE001
                ok = False
                self.errore = f"{type(e).__name__}: {e}"
            self.pronto = False
            if self._ferma.is_set():
                break
            if not ok and time.monotonic() - inizio < 10:
                variante = (variante + 1) % len(VARIANTI)   # prova l'altra serie di opzioni
            self._ferma.wait(3)

    def _esegui(self, variante):
        args = [str(self.exe), "--output_stdout", "--no_console_stats",
                "--stop_existing_session", "--session_name", NOME_SESSIONE] + VARIANTI[variante]
        flags = CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self._proc = subprocess.Popen(
            args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
            text=True, encoding="utf-8", errors="replace", creationflags=flags)

        colonne = None
        ultime = deque(maxlen=6)     # righe non-dati (messaggi di errore), utili per capire
        for riga in self._proc.stdout:
            riga = riga.strip()
            if not riga:
                continue
            if colonne is None:      # si aspetta la riga con i nomi delle colonne
                nomi = [c.strip().lower() for c in riga.split(",")]
                nome_ms = next((n for n in ("msbetweenpresents", "frametime") if n in nomi), None)
                if "application" in nomi and nome_ms:
                    colonne = (nomi.index("application"), nomi.index(nome_ms),
                               nomi.index("processid") if "processid" in nomi else None)
                    self.pronto = True
                    self.errore = None
                else:
                    ultime.append(riga)
                continue
            try:
                valori = next(csv.reader([riga]))
                ms = float(valori[colonne[1]])
                app = valori[colonne[0]].strip()
            except (ValueError, IndexError, StopIteration):
                continue
            if ms <= 0 or not app:
                continue
            with self._lock:
                self._frames.setdefault(app, deque()).append((time.monotonic(), ms))
                if colonne[2] is not None:
                    try:
                        self._pid[app] = int(valori[colonne[2]])
                    except (ValueError, IndexError):
                        pass

        self._proc.wait()
        if colonne is None:
            self.errore = "PresentMon si e' chiuso subito: " + " | ".join(ultime)
            return False
        if not self._ferma.is_set():
            self.errore = "PresentMon si e' fermato, lo riavvio"
        return True

    # ------------------------------------------------------------------- lettura
    def _candidati(self):
        """Elenco (nome, fps, n.fotogrammi) dei programmi che stanno disegnando ora."""
        ora = time.monotonic()
        risultato = []
        with self._lock:
            for nome in list(self._frames):
                dq = self._frames[nome]
                while dq and ora - dq[0][0] > FINESTRA_S:
                    dq.popleft()
                if not dq:
                    del self._frames[nome]
                    continue
                media = sum(ms for _, ms in dq) / len(dq)
                risultato.append((nome, 1000.0 / media if media > 0 else 0.0, len(dq)))
        return risultato

    def leggi(self):
        if not self.pronto:
            return {"attivo": False, "valore": None, "app": None}
        cand = [c for c in self._candidati() if c[2] >= MIN_FOTOGRAMMI]
        scelto = None
        if self.forzato:
            scelto = next((c for c in cand if c[0].lower() == self.forzato), None)
        else:
            giochi = [c for c in cand if c[0].lower() not in self.ignora]
            if self._corrente:       # si resta sul gioco gia' scelto, per non "ballare"
                scelto = next((c for c in giochi if c[0] == self._corrente), None)
            if scelto is None and giochi:
                scelto = max(giochi, key=lambda c: c[1])
        self._corrente = scelto[0] if scelto else None
        if scelto is None:
            return {"attivo": True, "valore": 0, "app": None, "pid": None}
        return {"attivo": True, "valore": int(round(scelto[1])), "app": scelto[0],
                "pid": self._pid.get(scelto[0])}

    def elenco(self):
        """Per la diagnostica: tutti i programmi visti, anche quelli ignorati."""
        return [{"app": n, "fps": round(f, 1), "ignorato": n.lower() in self.ignora}
                for n, f, k in sorted(self._candidati(), key=lambda c: -c[1]) if k >= MIN_FOTOGRAMMI]

    def chiudi(self):
        self._ferma.set()
        p = self._proc
        if p is not None and p.poll() is None:
            try:
                p.terminate()
            except Exception:  # noqa: BLE001
                pass


class LettoreFPSCompleto:
    """Sceglie tra PresentMon e RTSS in base all'impostazione "metodo" di config.toml."""

    def __init__(self, cfg=None):
        cfg = cfg or {}
        self.metodo = str(cfg.get("metodo", "auto")).lower()
        self.pm = LettoreFPS(cfg) if self.metodo in ("auto", "presentmon") else None
        self.rtss = LettoreRTSS() if self.metodo in ("auto", "rtss") else None

    @property
    def errore(self):
        return self.pm.errore if self.pm is not None else None

    def leggi(self):
        if self.pm is not None:
            r = self.pm.leggi()
            if r["attivo"]:
                r["fonte"] = "PresentMon"
                return r
        if self.rtss is not None:
            r = self.rtss.leggi()
            r["fonte"] = "RTSS"
            if r["attivo"] or self.pm is None:
                return r
        return {"attivo": False, "valore": None, "app": None, "fonte": None}

    def chiudi(self):
        if self.pm is not None:
            self.pm.chiudi()
