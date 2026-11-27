"""
Lavoro in coppia con lo Stream Deck (software ufficiale Elgato).

Cube Control non cambia i profili dello Stream Deck: lo fa il software Elgato da solo
con gli "Smart Profiles" (un profilo abbinato al file .exe di un gioco).
Con la spunta "lavora in coppia" ([streamdeck] coppia = true in config.toml):
  - se il software Stream Deck non e' aperto, Cube Control lo avvia;
  - nelle impostazioni si vede quali giochi hanno un profilo abbinato e quali no;
  - quando parte un gioco, log.txt scrive quale profilo Stream Deck dovrebbe attivarsi.
Solo lettura: i file dei profili Elgato non vengono mai modificati.
"""
import json
import os
import subprocess
from pathlib import Path

import psutil

CARTELLA_PROFILI = Path(os.environ.get("APPDATA", "")) / "Elgato" / "StreamDeck"
PERCORSI_EXE = [
    Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Elgato" / "StreamDeck" / "StreamDeck.exe",
    Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Elgato" / "StreamDeck" / "StreamDeck.exe",
]


def attivo(cfg):
    return bool(cfg.get("streamdeck", {}).get("coppia", False))


def percorso_exe():
    for p in PERCORSI_EXE:
        if p.is_file():
            return p
    return None


def in_esecuzione():
    for p in psutil.process_iter(["name"]):
        if (p.info["name"] or "").lower() == "streamdeck.exe":
            return True
    return False


def avvia_se_serve():
    """Avvia il software Stream Deck se non e' aperto. Restituisce una frase per il log."""
    if in_esecuzione():
        return "Stream Deck: gia' aperto"
    exe = percorso_exe()
    if exe is None:
        return "Stream Deck: software Elgato non trovato"
    # tramite explorer.exe parte con i permessi normali, non da amministratore come Cube Control
    subprocess.Popen(["explorer.exe", str(exe)])
    return "Stream Deck: avviato"


def profili():
    """Elenco dei profili: [{'nome', 'exe' (minuscolo o None), 'percorso_app'}]."""
    elenco = []
    for cartella in ("ProfilesV3", "ProfilesV2"):
        base = CARTELLA_PROFILI / cartella
        if not base.is_dir():
            continue
        for m in base.glob("*.sdProfile/manifest.json"):
            try:
                dati = json.loads(m.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001 - profilo illeggibile: lo salto
                continue
            app = dati.get("AppIdentifier") or ""
            exe = Path(app).name.lower() if app.lower().endswith(".exe") else None
            elenco.append({"nome": dati.get("Name") or "(senza nome)", "exe": exe, "percorso_app": app or None})
        if elenco:
            break                           # se ci sono i profili V3 non guardo i vecchi V2
    return sorted(elenco, key=lambda p: p["nome"].lower())


def profilo_per_exe(exe, elenco=None):
    exe = (exe or "").lower()
    for p in (elenco if elenco is not None else profili()):
        if p["exe"] and p["exe"] == exe:
            return p["nome"]
    return None


def abbinamenti():
    """Per ogni gioco con un tema: quale profilo Stream Deck ha (o None)."""
    from temi import elenco_temi
    elenco = profili()
    righe = []
    usati = set()
    for t in elenco_temi():
        profilo = None
        for exe in t["exe"]:
            profilo = profilo_per_exe(exe, elenco)
            if profilo:
                usati.add(profilo)
                break
        righe.append({"gioco": t["nome"], "profilo": profilo})
    # profili abbinati a programmi che non hanno un tema
    for p in elenco:
        if p["exe"] and p["nome"] not in usati:
            righe.append({"gioco": f"({p['exe']})", "profilo": p["nome"]})
    # profili che esistono ma non sono abbinati a nessun programma
    for p in elenco:
        if not p["exe"] and p["nome"] != "Default Profile":
            righe.append({"gioco": "(nessun gioco abbinato)", "profilo": p["nome"], "da_abbinare": True})
    return righe
