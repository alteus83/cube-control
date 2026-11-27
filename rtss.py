"""
Lettura degli FPS da RTSS (RivaTuner Statistics Server).

RTSS (quello che usi anche con AIDA64) pubblica in una "memoria condivisa" di
Windows, chiamata RTSSSharedMemoryV2, quanti fotogrammi sta disegnando ogni
programma. Qui la leggiamo ogni secondo. RTSS deve restare acceso.

Se RTSS non e' acceso, "attivo" e' False e gli FPS restano vuoti ("--").
Se RTSS e' acceso ma non c'e' nessun gioco, gli FPS sono 0.
"""
import struct
import sys

FIRMA = 0x52545353              # le lettere "RTSS"
NOME_MAPPA = "RTSSSharedMemoryV2"
VERSIONE_MIN = 0x00020000
FILE_MAP_READ = 4

# Posizioni (in byte) dei campi dentro ogni "voce" (un programma monitorato)
INIZIO_NOME = 4                 # dopo il numero del processo
FINE_NOME = 264                 # il nome occupa 260 byte
OFF_TIME0 = 268                 # istante del primo fotogramma
# seguono: istante dell'ultimo fotogramma (272) e numero fotogrammi (276)
FINE_VOCE = 280

ETA_MAX_MS = 3000               # dati piu' vecchi di 3 secondi = programma fermo
MAX_VOCI = 512


def analizza(buf, tick):
    """
    Legge il contenuto della memoria condivisa (buf) e restituisce
    (fps, nome_programma) di chi sta disegnando adesso, oppure (None, None).
    tick = orologio di Windows in millisecondi (GetTickCount).
    """
    if len(buf) < 36:
        return None, None
    firma, versione, dim_voce, off_voci, num_voci = struct.unpack_from("<5I", buf, 0)
    if firma != FIRMA or versione < VERSIONE_MIN or dim_voce < FINE_VOCE:
        return None, None

    migliore = None
    for i in range(min(num_voci, MAX_VOCI)):
        base = off_voci + i * dim_voce
        if base + FINE_VOCE > len(buf):
            break
        if struct.unpack_from("<I", buf, base)[0] == 0:      # voce vuota
            continue
        t0, t1, fotogrammi = struct.unpack_from("<3I", buf, base + OFF_TIME0)
        eta = (tick - t1) & 0xFFFFFFFF
        durata = (t1 - t0) & 0xFFFFFFFF
        if eta > ETA_MAX_MS or durata == 0:
            continue
        if migliore is None or eta < migliore[0]:
            grezzo = buf[base + INIZIO_NOME:base + FINE_NOME].split(b"\0")[0]
            nome = grezzo.decode("utf-8", "replace").replace("\\", "/").split("/")[-1]
            migliore = (eta, 1000.0 * fotogrammi / durata, nome)

    if migliore is None:
        return None, None
    return migliore[1], migliore[2]


class LettoreRTSS:
    def __init__(self):
        self._k = None
        self._ct = None
        if sys.platform == "win32":
            try:
                self._prepara()
            except Exception:  # noqa: BLE001
                self._k = None

    def _prepara(self):
        import ctypes
        from ctypes import wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenFileMappingW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
        k.OpenFileMappingW.restype = wintypes.HANDLE
        k.MapViewOfFile.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD,
                                    wintypes.DWORD, ctypes.c_size_t]
        k.MapViewOfFile.restype = ctypes.c_void_p
        k.UnmapViewOfFile.argtypes = [ctypes.c_void_p]
        k.UnmapViewOfFile.restype = wintypes.BOOL
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        k.CloseHandle.restype = wintypes.BOOL
        k.GetTickCount.argtypes = []
        k.GetTickCount.restype = wintypes.DWORD
        self._k = k
        self._ct = ctypes

    def leggi(self):
        vuoto = {"attivo": False, "valore": None, "app": None}
        if self._k is None:
            return vuoto
        k, ct = self._k, self._ct
        # Si riapre ogni volta: cosi' funziona anche se RTSS viene riavviato
        handle = k.OpenFileMappingW(FILE_MAP_READ, False, NOME_MAPPA)
        if not handle:
            return vuoto
        vista = None
        try:
            vista = k.MapViewOfFile(handle, FILE_MAP_READ, 0, 0, 0)
            if not vista:
                return vuoto
            firma, _, dim_voce, off_voci, num_voci = struct.unpack("<5I", ct.string_at(vista, 20))
            if firma != FIRMA:
                return vuoto
            totale = min(off_voci + dim_voce * min(num_voci, MAX_VOCI), 1 << 20)
            buf = ct.string_at(vista, totale)
            fps, app = analizza(buf, k.GetTickCount())
            return {"attivo": True,
                    "valore": int(round(fps)) if fps is not None else 0,
                    "app": app}
        except Exception:  # noqa: BLE001
            return vuoto
        finally:
            if vista:
                k.UnmapViewOfFile(vista)
            k.CloseHandle(handle)
