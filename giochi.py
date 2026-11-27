"""
Riconoscimento del gioco avviato.

Il gioco e' il programma che sta disegnando fotogrammi (lo dice PresentMon, o RTSS).
Per evitare "ballonzolamenti":
  - serve disegnare per alcuni secondi di fila prima di essere considerati un gioco;
  - serve smettere per alcuni secondi prima di tornare alla schermata desktop.

Il nome mostrato viene preso, nell'ordine, da:
  1. [nomi_giochi] di config.toml (se ce l'hai scritto tu)
  2. le informazioni dentro il file .exe del gioco (Windows)
  3. il nome del file .exe "ripulito"
"""
import re
import sys
import time

# Nomi "generici" che i motori di gioco mettono nei file e che non sono il titolo
NOMI_GENERICI = {"unreal engine", "unity", "unity player", "microsoft® windows® operating system",
                 "microsoft windows operating system", "game", "application", ""}


def percorso_exe(pid):
    if not pid:
        return None
    try:
        import psutil
        return psutil.Process(int(pid)).exe()
    except Exception:  # noqa: BLE001
        return None


def info_exe(percorso):
    """Legge ProductName / FileDescription dal file .exe (solo Windows). Restituisce (prodotto, descrizione)."""
    if sys.platform != "win32" or not percorso:
        return None, None
    try:
        import ctypes
        from ctypes import wintypes
        v = ctypes.WinDLL("version", use_last_error=True)
        v.GetFileVersionInfoSizeW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
        v.GetFileVersionInfoSizeW.restype = wintypes.DWORD
        v.GetFileVersionInfoW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
        v.GetFileVersionInfoW.restype = wintypes.BOOL
        v.VerQueryValueW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR,
                                     ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.UINT)]
        v.VerQueryValueW.restype = wintypes.BOOL

        dim = v.GetFileVersionInfoSizeW(percorso, None)
        if not dim:
            return None, None
        buf = ctypes.create_string_buffer(dim)
        if not v.GetFileVersionInfoW(percorso, 0, dim, buf):
            return None, None

        ptr, lung = ctypes.c_void_p(), wintypes.UINT()
        lingue = []
        if v.VerQueryValueW(buf, "\\VarFileInfo\\Translation", ctypes.byref(ptr), ctypes.byref(lung)) and lung.value >= 4:
            lingua, pagina = ctypes.cast(ptr, ctypes.POINTER(ctypes.c_ushort * 2)).contents
            lingue.append(f"{lingua:04x}{pagina:04x}")
        lingue += ["040904b0", "040904e4", "000004b0"]

        def leggi(campo):
            for lg in lingue:
                if v.VerQueryValueW(buf, f"\\StringFileInfo\\{lg}\\{campo}", ctypes.byref(ptr), ctypes.byref(lung)) and lung.value:
                    testo = ctypes.wstring_at(ptr.value, lung.value).strip("\0 ").strip()
                    if testo:
                        return testo
            return None

        return leggi("ProductName"), leggi("FileDescription")
    except Exception:  # noqa: BLE001
        return None, None


def ripulisci_nome_exe(exe):
    """eldenring.exe -> Eldenring ; Game-Win64-Shipping.exe -> Game ; MyGame_x64.exe -> My Game"""
    nome = re.sub(r"\.exe$", "", exe, flags=re.I)
    nome = re.sub(r"[-_ ]?(win64|win32|x64|x86|shipping|dx11|dx12|vulkan|launcher)\b", "", nome, flags=re.I)
    nome = re.sub(r"[_\-.]+", " ", nome)
    nome = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", nome)
    return nome.strip().title() or exe


def nome_gioco(exe, pid, nomi_config):
    chiave = exe.lower()
    for k, v in (nomi_config or {}).items():
        if str(k).lower() == chiave:
            return str(v)
    prodotto, descrizione = info_exe(percorso_exe(pid))
    for candidato in (prodotto, descrizione):
        if candidato and candidato.lower() not in NOMI_GENERICI and len(candidato) <= 40:
            return candidato
    return ripulisci_nome_exe(exe)


class RilevatoreGioco:
    def __init__(self, cfg=None):
        cfg = cfg or {}
        self.entra_dopo = max(1, int(cfg.get("giochi", {}).get("secondi_per_entrare", 3)))
        self.esce_dopo = max(1, int(cfg.get("giochi", {}).get("secondi_per_uscire", 8)))
        self.nomi = cfg.get("nomi_giochi", {})
        self._attivo = None          # exe del gioco in corso
        self._nome = None
        self._inizio = 0.0
        self._ultimo = 0.0
        self._candidato = None
        self._conta = 0

    def aggiorna(self, fps, ora=None):
        """fps = dizionario di LettoreFPS.leggi(). Restituisce lo stato per la schermata."""
        ora = time.monotonic() if ora is None else ora
        app = fps.get("app") if fps and fps.get("valore") else None

        if app:
            if app == self._attivo:
                self._ultimo = ora
                self._candidato, self._conta = None, 0
            else:
                if app == self._candidato:
                    self._conta += 1
                else:
                    self._candidato, self._conta = app, 1
                if self._conta >= self.entra_dopo:
                    self._attivo = app
                    self._nome = nome_gioco(app, fps.get("pid"), self.nomi)
                    self._inizio = self._ultimo = ora
                    self._candidato, self._conta = None, 0
        else:
            self._candidato, self._conta = None, 0
            if self._attivo and ora - self._ultimo > self.esce_dopo:
                self._attivo = self._nome = None

        if self._attivo:
            return {"modo": "gioco", "exe": self._attivo, "nome": self._nome,
                    "secondi": int(ora - self._inizio)}
        return {"modo": "desktop", "exe": None, "nome": None, "secondi": 0}
