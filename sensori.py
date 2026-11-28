"""
Lettura dei sensori del PC (temperature, utilizzo, memorie, FPS) senza AIDA64.

Usa LibreHardwareMonitorLib (gratuita, open source) per i sensori e PresentMon
(oppure RTSS) per gli FPS.
Se la libreria non si carica (per esempio manca il driver PawnIO o il programma
non e' avviato come amministratore), i dati di CPU e RAM vengono presi comunque
da Windows con "psutil", mentre le temperature restano vuote.
"""
import math
import sys
import time
from pathlib import Path

import psutil

from fps import LettoreFPSCompleto

from percorsi import LIBRERIE as CARTELLA_LIBRERIE


def _arrotonda(v, cifre=0):
    if v is None:
        return None
    return round(float(v), cifre) if cifre else int(round(float(v)))


class LettoreSensori:
    def __init__(self, cfg=None, con_fps=True):
        cfg = cfg or {}
        self.vrm_sensore = int(cfg.get("sensori", {}).get("vrm_sensore", 0))
        self.fps = LettoreFPSCompleto(cfg.get("fps", {})) if con_fps else None
        self.computer = None
        self.errore = None
        self._tipi = None
        try:
            self._apri()
        except Exception as e:  # noqa: BLE001 - qualsiasi errore: si va avanti senza LHM
            self.errore = f"{type(e).__name__}: {e}"
        psutil.cpu_percent(None)  # la prima lettura serve solo ad "avviare" il conteggio

    # ------------------------------------------------------------------ avvio
    def _apri(self):
        if sys.platform != "win32":
            raise RuntimeError("i sensori funzionano solo su Windows")
        if not (CARTELLA_LIBRERIE / "LibreHardwareMonitorLib.dll").exists():
            raise FileNotFoundError("librerie mancanti: esegui prima installa.bat")

        import clr  # fornito da pythonnet
        import System
        from System.Reflection import Assembly

        # Carica tutte le .dll della cartella e, se una libreria ne chiede
        # un'altra con versione diversa, le da' quella che c'e' (evita errori
        # di "versione non trovata").
        caricate = {}
        for dll in CARTELLA_LIBRERIE.glob("*.dll"):
            try:
                a = Assembly.LoadFrom(str(dll))
                caricate[a.GetName().Name] = a
            except Exception:  # noqa: BLE001 - dll native o non .NET
                pass

        def risolvi(_mittente, args):
            nome = args.Name.split(",")[0]
            return caricate.get(nome)

        System.AppDomain.CurrentDomain.AssemblyResolve += System.ResolveEventHandler(risolvi)
        clr.AddReference(str(CARTELLA_LIBRERIE / "LibreHardwareMonitorLib.dll"))

        from LibreHardwareMonitor.Hardware import Computer, HardwareType, SensorType
        self._tipi = (HardwareType, SensorType)

        c = Computer()
        c.IsCpuEnabled = True
        c.IsGpuEnabled = True
        c.IsMemoryEnabled = True
        c.IsMotherboardEnabled = True
        c.IsStorageEnabled = False
        c.IsNetworkEnabled = False
        c.Open()
        self.computer = c

    def chiudi(self):
        if self.fps is not None:
            self.fps.chiudi()
        if self.computer is not None:
            computer, self.computer = self.computer, None     # chiuso una volta sola
            try:
                computer.Close()
            except Exception:  # noqa: BLE001
                pass

    # ------------------------------------------------------------- utilita'
    def _aggiorna_tutto(self):
        for hw in self.computer.Hardware:
            hw.Update()
            for sub in hw.SubHardware:
                sub.Update()

    @staticmethod
    def _sensori(hw):
        lista = list(hw.Sensors)
        for sub in hw.SubHardware:
            lista.extend(sub.Sensors)
        return lista

    @staticmethod
    def _cerca(sensori, tipo, *nomi, massimo=False):
        """Restituisce il valore del primo sensore con uno dei nomi indicati."""
        candidati = [s for s in sensori if s.SensorType == tipo and s.Value is not None]
        for nome in nomi:
            for s in candidati:
                if s.Name.lower() == nome.lower():
                    return float(s.Value)
        for nome in nomi:
            for s in candidati:
                if nome.lower() in s.Name.lower():
                    return float(s.Value)
        if massimo and candidati:
            return max(float(s.Value) for s in candidati)
        return None

    # --------------------------------------------------------------- lettura
    def leggi(self):
        dati = {
            "cpu": {"nome": None, "temp": None, "uso": None, "frequenza": None,
                    "potenza": None, "vcore": None, "vrm": None, "ram_temp": None},
            "gpu": {"nome": None, "temp": None, "temp_memoria": None, "uso": None,
                    "frequenza": None, "potenza": None,
                    "vram_usata": None, "vram_libera": None, "vram_totale": None},
            "ram": {},
            "fps": {"attivo": False, "valore": None, "app": None},
            "sensori_ok": self.computer is not None,
            "errore": self.errore,
        }

        if self.computer is not None:
            try:
                self._leggi_lhm(dati)
            except Exception as e:  # noqa: BLE001
                dati["errore"] = f"{type(e).__name__}: {e}"

        # RAM e (se serve) uso CPU direttamente da Windows
        vm = psutil.virtual_memory()
        usata = (vm.total - vm.available) / 1024**3
        totale = vm.total / 1024**3
        dati["ram"] = {
            "usata": round(usata, 1),
            "libera": round(totale - usata, 1),
            "totale": round(totale, 1),
            "uso": _arrotonda(vm.percent),
        }
        uso_cpu = psutil.cpu_percent(None)
        if dati["cpu"]["uso"] is None:
            dati["cpu"]["uso"] = _arrotonda(uso_cpu)

        if self.fps is not None:
            dati["fps"] = self.fps.leggi()
        return dati

    def _leggi_lhm(self, dati):
        HardwareType, SensorType = self._tipi
        self._aggiorna_tutto()
        tipi_gpu = (HardwareType.GpuNvidia, HardwareType.GpuAmd, HardwareType.GpuIntel)
        gpu_scelta = None
        temp_ram = []

        for hw in self.computer.Hardware:
            s = self._sensori(hw)
            if hw.HardwareType == HardwareType.Cpu:
                c = dati["cpu"]
                c["nome"] = str(hw.Name)
                c["temp"] = _arrotonda(self._cerca(
                    s, SensorType.Temperature, "Core (Tctl/Tdie)", "CPU Package",
                    "Core (Tctl)", "Package", "Core Average", massimo=True))
                c["uso"] = _arrotonda(self._cerca(s, SensorType.Load, "CPU Total"))
                # Frequenza: media dei core "P-Core" (Intel recenti) oppure "Core #"
                freq = [float(x.Value) for x in s if x.SensorType == SensorType.Clock
                        and x.Value is not None and x.Name.startswith("P-Core")]
                if not freq:
                    freq = [float(x.Value) for x in s if x.SensorType == SensorType.Clock
                            and x.Value is not None and x.Name.lower().startswith("core #")]
                c["frequenza"] = _arrotonda(sum(freq) / len(freq)) if freq else None
                c["potenza"] = _arrotonda(self._cerca(s, SensorType.Power, "CPU Package", "Package"))
                c["vcore"] = _arrotonda(self._cerca(s, SensorType.Voltage, "CPU Core", "Vcore"), 3)
            elif hw.HardwareType == HardwareType.Motherboard:
                if self.vrm_sensore > 0:
                    dati["cpu"]["vrm"] = _arrotonda(self._cerca(
                        s, SensorType.Temperature, f"Temperature #{self.vrm_sensore}"))
            elif hw.HardwareType == HardwareType.Memory:
                for x in s:
                    if (x.SensorType == SensorType.Temperature and x.Value is not None
                            and x.Name.upper().startswith("DIMM")):
                        temp_ram.append(float(x.Value))
            elif hw.HardwareType in tipi_gpu:
                # Se ci sono piu' schede video (es. integrata + dedicata) si preferisce
                # NVIDIA/AMD rispetto a Intel.
                if gpu_scelta is not None and hw.HardwareType == HardwareType.GpuIntel:
                    continue
                gpu_scelta = hw
                g = dati["gpu"]
                g["nome"] = str(hw.Name)
                g["temp"] = _arrotonda(self._cerca(s, SensorType.Temperature, "GPU Core", massimo=True))
                g["temp_memoria"] = _arrotonda(self._cerca(
                    s, SensorType.Temperature, "GPU Memory Junction", "GPU Memory"))
                g["uso"] = _arrotonda(self._cerca(s, SensorType.Load, "GPU Core", "D3D 3D"))
                g["frequenza"] = _arrotonda(self._cerca(s, SensorType.Clock, "GPU Core"))
                g["potenza"] = _arrotonda(self._cerca(s, SensorType.Power, "GPU Package", "GPU Power", massimo=True), 1)
                usata = self._cerca(s, SensorType.SmallData, "GPU Memory Used", "D3D Dedicated Memory Used")
                totale = self._cerca(s, SensorType.SmallData, "GPU Memory Total", "D3D Dedicated Memory Total")
                libera = self._cerca(s, SensorType.SmallData, "GPU Memory Free")
                if libera is None and usata is not None and totale is not None:
                    libera = totale - usata
                g["vram_usata"] = round(usata / 1024, 1) if usata is not None else None
                g["vram_libera"] = round(libera / 1024, 1) if libera is not None else None
                g["vram_totale"] = round(totale / 1024, 1) if totale is not None else None

        if temp_ram:
            dati["cpu"]["ram_temp"] = _arrotonda(max(temp_ram))

    # ------------------------------------------------------ elenco completo
    def elenco_completo(self):
        """Testo con TUTTI i sensori trovati: utile per capire i nomi sul tuo PC."""
        if self.computer is None:
            return f"Sensori non disponibili: {self.errore}"
        self._aggiorna_tutto()
        righe = []
        for hw in self.computer.Hardware:
            righe.append(f"\n=== {hw.Name}  [{hw.HardwareType}]")
            for s in self._sensori(hw):
                righe.append(f"   {str(s.SensorType):<12} {s.Name:<40} {s.Value}")
        return "\n".join(righe)


class SensoriDemo:
    """Dati finti che si muovono: servono per provare la grafica senza sensori."""

    def __init__(self):
        self.t0 = time.time()

    def leggi(self):
        t = time.time() - self.t0

        def onda(base, ampiezza, velocita):
            return base + ampiezza * (0.5 + 0.5 * math.sin(t * velocita))

        in_gioco = (t % 40) > 8      # prova: 8 secondi sul desktop, poi 32 in "gioco"
        vram_usata = round(onda(1.5, 8, 0.1), 1)
        ram_usata = round(onda(9, 14, 0.1), 1)
        return {
            "cpu": {"nome": "Intel Core i7-14700F", "temp": int(onda(34, 40, 0.3)),
                    "uso": int(onda(5, 90, 0.4)), "frequenza": int(onda(2800, 2500, 0.5)),
                    "potenza": int(onda(30, 90, 0.4)), "vcore": round(onda(0.78, 0.5, 0.5), 3),
                    "vrm": int(onda(35, 12, 0.2)), "ram_temp": int(onda(36, 8, 0.15))},
            "gpu": {"nome": "NVIDIA GeForce RTX 5070", "temp": int(onda(38, 35, 0.25)),
                    "temp_memoria": int(onda(48, 25, 0.25)), "uso": int(onda(0, 100, 0.35)),
                    "frequenza": int(onda(800, 2000, 0.3)), "potenza": round(onda(25, 200, 0.35), 1),
                    "vram_usata": vram_usata, "vram_libera": round(12.0 - vram_usata, 1),
                    "vram_totale": 12.0},
            "ram": {"usata": ram_usata, "libera": round(31.9 - ram_usata, 1), "totale": 31.9,
                    "uso": int(ram_usata / 31.9 * 100)},
            "fps": {"attivo": True, "valore": int(onda(55, 90, 0.3)) if in_gioco else 0,
                    "app": "eldenring.exe" if in_gioco else None, "pid": None},
            "sensori_ok": True,
            "errore": None,
        }
