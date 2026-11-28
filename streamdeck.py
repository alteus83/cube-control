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


def crea_e_importa(nome_file_tema):
    """
    Crea il profilo Stream Deck del gioco (dal suo tema) e lo apre con il software Elgato,
    che lo importa. Restituisce una frase per l'utente.
    """
    import tomllib
    from percorsi import BASE
    from profili_streamdeck import controlla_tasti, crea_profilo
    tema = (BASE / "temi" / str(nome_file_tema)).resolve()
    if tema.parent != (BASE / "temi").resolve() or not tema.is_file():
        return {"ok": False, "messaggio": "Tema non trovato"}
    try:
        dati = tomllib.loads(tema.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "messaggio": f"Il tema ha un errore: {e}"}
    nome = str(dati.get("nome") or tema.stem)
    tasti = (dati.get("streamdeck") or {}).get("tasti", [])
    errori = controlla_tasti(tasti)
    if errori:
        return {"ok": False, "messaggio": "Tasti non validi nel tema: " + "; ".join(errori)}
    altri = dati.get("exe", [])
    elenco_exe = ([altri] if isinstance(altri, str) else list(altri)) + [tema.stem + ".exe"]
    percorso = percorso_visto(elenco_exe)
    contenuto = crea_profilo(nome, tasti, (dati.get("colori") or {}).get("principale"), percorso)
    cartella = BASE / "profili_streamdeck"
    cartella.mkdir(exist_ok=True)
    file = cartella / f"{tema.stem}.streamDeckProfile"
    file.write_bytes(contenuto)
    if percorso_exe() is None:
        return {"ok": False, "messaggio": f"Profilo creato in {file}, ma il software Stream Deck non e' installato"}
    # tramite explorer.exe il file si apre con i permessi normali: il software Elgato lo importa
    subprocess.Popen(["explorer.exe", str(file)])
    if percorso:
        testo = (f'Profilo "{nome}" creato e inviato al software Stream Deck, gia\' abbinato a {Path(percorso).name}. '
                 "Nel software Elgato conferma l'importazione.")
    else:
        testo = (f'Profilo "{nome}" creato e inviato al software Stream Deck. Cube Control non ha ancora visto '
                 f"il gioco: nel software Elgato abbinalo al file {elenco_exe[0]} (vedi GUIDA_STREAMDECK.md).")
    return {"ok": True, "messaggio": testo, "abbinato": bool(percorso)}


def _file_visti():
    from percorsi import BASE
    return BASE / "giochi_visti.json"


def ricorda_gioco(exe, percorso):
    """Ricorda dove sta il .exe di un gioco riconosciuto (serve per creare profili gia' abbinati)."""
    if not exe or not percorso:
        return
    f = _file_visti()
    try:
        visti = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except Exception:  # noqa: BLE001
        visti = {}
    if visti.get(exe.lower()) != str(percorso):
        visti[exe.lower()] = str(percorso)
        f.write_text(json.dumps(visti, ensure_ascii=False, indent=1), encoding="utf-8")


def percorso_visto(elenco_exe):
    """Il percorso completo del primo .exe dell'elenco che Cube Control ha gia' visto girare."""
    f = _file_visti()
    try:
        visti = json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}
    except Exception:  # noqa: BLE001
        return None
    for exe in elenco_exe:
        if exe.lower() in visti:
            return visti[exe.lower()]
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
        righe.append({"gioco": t["nome"], "profilo": profilo, "file": t["file"],
                      "tasti": t.get("tasti", 0), "visto": percorso_visto(t["exe"]) is not None})
    # profili abbinati a programmi che non hanno un tema
    for p in elenco:
        if p["exe"] and p["nome"] not in usati:
            righe.append({"gioco": f"({p['exe']})", "profilo": p["nome"]})
    # profili che esistono ma non sono abbinati a nessun programma
    for p in elenco:
        if not p["exe"] and p["nome"] != "Default Profile":
            righe.append({"gioco": "(nessun gioco abbinato)", "profilo": p["nome"], "da_abbinare": True})
    return righe
