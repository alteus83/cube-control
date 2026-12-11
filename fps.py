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
    # visti nel log di Cube Control (11/12/2026): non sono giochi
    "windowsterminal.exe", "telemetria sc.exe", "nvidia app.exe", "nvidia broadcast.exe",
    "csrss.exe", "windowscamera.exe", "samsungmagician.exe", "winstore.app.exe", "atom.exe",
    "icue.exe", "gcc.exe", "minecraft.exe", "minecraftlauncher.exe",
}


_TEMI = {"quando": 0.0, "nomi": set()}


def _ha_un_tema(exe):
    """True se il programma ha un tema (cioe' e' uno dei giochi conosciuti). Elenco riletto ogni minuto."""
    if time.monotonic() - _TEMI["quando"] > 60:
        try:
            from temi import elenco_temi
            _TEMI["nomi"] = {e for t in elenco_temi() for e in t["exe"]}
        except Exception:  # noqa: BLE001
            _TEMI["nomi"] = set()
        _TEMI["quando"] = time.monotonic()
    return exe.lower() in _TEMI["nomi"]


def _a_tutto_schermo_in_primo_piano(pid):
    """True se la finestra in primo piano e' di questo programma e copre tutto il suo monitor."""
    if not pid or sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        u = ctypes.windll.user32
        u.GetForegroundWindow.restype = wintypes.HWND
        h = u.GetForegroundWindow()
        if not h:
            return False
        proprietario = wintypes.DWORD()
        u.GetWindowThreadProcessId(h, ctypes.byref(proprietario))
        if proprietario.value != int(pid):
            return False
        fin = wintypes.RECT()
        u.GetWindowRect(h, ctypes.byref(fin))

        class INFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
        u.MonitorFromWindow.restype = wintypes.HANDLE
        mon = u.MonitorFromWindow(h, 2)                  # MONITOR_DEFAULTTONEAREST
        info = INFO()
        info.cbSize = ctypes.sizeof(INFO)
        if not u.GetMonitorInfoW(mon, ctypes.byref(info)):
            return False
        m = info.rcMonitor
        tolleranza = 2
        return (fin.left <= m.left + tolleranza and fin.top <= m.top + tolleranza
                and fin.right >= m.right - tolleranza and fin.bottom >= m.bottom - tolleranza)
    except Exception:  # noqa: BLE001
        return False


def e_un_gioco(exe, pid):
    """Un programma che disegna e' un gioco se ha un tema, o se e' a tutto schermo e in primo piano."""
    return _ha_un_tema(exe) or _a_tutto_schermo_in_primo_piano(pid)


_JOB = None


def _lega_a_cube_control(proc):
    """
    Mette PresentMon in un "Job" di Windows che si chiude insieme a Cube Control:
    se Cube Control termina in qualsiasi modo (anche chiuso a forza), Windows chiude
    anche PresentMon, che cosi' non resta mai aperto da solo.
    """
    global _JOB
    if sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        if _JOB is None:
            class LIMITI(ctypes.Structure):          # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
                _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                            ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                            ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                            ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD),
                            ("SchedulingClass", wintypes.DWORD),
                            ("IoInfo", ctypes.c_uint64 * 6),
                            ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                            ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]
            k32.CreateJobObjectW.restype = wintypes.HANDLE
            job = k32.CreateJobObjectW(None, None)
            info = LIMITI()
            info.LimitFlags = 0x2000                   # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            k32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
            if not k32.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
                return
            _JOB = job                                 # resta aperto finche' vive Cube Control
        k32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
        k32.AssignProcessToJobObject(_JOB, int(proc._handle))
    except Exception as e:  # noqa: BLE001
        print("Avviso: PresentMon non legato a Cube Control:", e)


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
        self._chiuso = False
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
        _lega_a_cube_control(self._proc)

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
            validi = [c for c in cand if c[0].lower() not in self.ignora]
            if self._corrente:       # si resta sul gioco gia' scelto, per non "ballare"
                scelto = next((c for c in validi if c[0] == self._corrente), None)
            if scelto is None:
                # un programma nuovo conta come gioco solo se ha un tema, oppure se e' in primo
                # piano e occupa tutto lo schermo (come i giochi). Cosi' Telemetria SC sull'altro
                # monitor, il Terminale o le app NVIDIA in finestra non vengono presi per giochi.
                giochi = [c for c in validi if e_un_gioco(c[0], self._pid.get(c[0]))]
                if giochi:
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
        if self._chiuso:
            return
        self._chiuso = True
        self._ferma.set()
        p = self._proc
        if p is not None and p.poll() is None:
            try:
                p.terminate()
                p.wait(timeout=3)
            except Exception:  # noqa: BLE001
                pass
        # chiude anche la "sessione di registrazione" di Windows che PresentMon usava
        if self.exe and sys.platform == "win32":
            try:
                subprocess.run([str(self.exe), "--terminate_existing_session", "--session_name", NOME_SESSIONE],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                               timeout=5, creationflags=CREATE_NO_WINDOW)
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
