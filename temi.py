"""
Temi personalizzati per ogni gioco.

Ogni gioco puo' avere un file nella cartella "temi", con lo stesso nome del suo .exe
(senza ".exe"): per "eldenring.exe" il file e' "temi/eldenring.toml".
I file il cui nome inizia con "_" (come "_modello.toml") vengono ignorati.

Il tema viene letto ogni volta che parte un gioco: se modifichi il file, basta
chiudere e riaprire il gioco, non serve riavviare Cube Control.
"""
import base64
import re
import tomllib
from percorsi import BASE

CARTELLA = BASE / "temi"
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
ESTENSIONI = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
MAX_IMMAGINE = 8 * 1024 * 1024          # 8 MB
PARTI = ("tempo", "fps", "fps_grafico", "statistiche", "cpu", "gpu", "ram", "vram")


def _trova_file(exe):
    """
    Cerca il tema del gioco: prima un file temi/<exe>.toml (maiuscole ininfluenti),
    poi un file che elenca questo exe nella riga  exe = ["a.exe", "b.exe"].
    """
    if not CARTELLA.is_dir() or not exe:
        return None
    exe = exe.lower()
    voluto = re.sub(r"\.exe$", "", exe) + ".toml"
    file_tema = [f for f in CARTELLA.glob("*.toml") if f.is_file() and not f.name.startswith("_")]
    for f in file_tema:
        if f.name.lower() == voluto:
            return f
    for f in file_tema:
        try:
            with open(f, "rb") as fh:
                altri = tomllib.load(fh).get("exe", [])
        except Exception:  # noqa: BLE001 - file con errori: lo segnala carica_tema se serve
            continue
        if isinstance(altri, str):
            altri = [altri]
        if exe in [str(x).lower() for x in altri]:
            return f
    return None


def elenco_temi():
    """Tutti i temi: [{'file', 'nome', 'exe' (lista, minuscolo), 'colore'}], per il pannello impostazioni."""
    temi = []
    if not CARTELLA.is_dir():
        return temi
    for f in sorted(CARTELLA.glob("*.toml")):
        if f.name.startswith("_"):
            continue
        try:
            with open(f, "rb") as fh:
                dati = tomllib.load(fh)
            errore = None
        except Exception as e:  # noqa: BLE001
            dati, errore = {}, str(e)
        altri = dati.get("exe", [])
        if isinstance(altri, str):
            altri = [altri]
        # prima i nomi scritti nel file (sono quelli veri del gioco), poi quello ricavato dal nome del tema
        exe = [str(x).lower() for x in altri]
        if f.stem.lower() + ".exe" not in exe:
            exe.append(f.stem.lower() + ".exe")
        colore = (dati.get("colori") or {}).get("principale")
        tasti = (dati.get("streamdeck") or {}).get("tasti", [])
        temi.append({"file": f.name, "nome": str(dati.get("nome") or f.stem), "exe": exe,
                     "tasti": len(tasti) if isinstance(tasti, list) else 0,
                     "colore": colore if isinstance(colore, str) and HEX.match(colore) else None,
                     "errore": errore})
    return temi


def _colore(valore, nome, avvisi):
    if valore is None or valore == "":
        return None
    if isinstance(valore, str) and HEX.match(valore.strip()):
        return valore.strip()
    avvisi.append(f'il colore "{nome}" deve essere scritto come #rrggbb (per esempio #d4af37), non "{valore}"')
    return None


def _immagine(nome_file, avvisi):
    if not nome_file:
        return None
    percorso = (CARTELLA / str(nome_file)).resolve()
    if CARTELLA.resolve() not in percorso.parents:
        avvisi.append("l'immagine deve stare dentro la cartella temi")
        return None
    if not percorso.is_file():
        avvisi.append(f'immagine "{nome_file}" non trovata nella cartella temi')
        return None
    tipo = ESTENSIONI.get(percorso.suffix.lower())
    if not tipo:
        avvisi.append("l'immagine deve essere .jpg, .png o .webp")
        return None
    if percorso.stat().st_size > MAX_IMMAGINE:
        avvisi.append("l'immagine pesa piu' di 8 MB: usane una piu' leggera (800x600 basta)")
        return None
    dati = base64.b64encode(percorso.read_bytes()).decode("ascii")
    return f"data:{tipo};base64,{dati}"


def carica_tema(exe):
    """
    Restituisce (tema, avvisi). 'tema' e' None se il gioco non ha un tema.
    'avvisi' e' una lista di frasi in italiano su cose da correggere nel file.
    """
    return carica_tema_file(_trova_file(exe))


def carica_tema_dal_nome(nome_file):
    """Carica un tema dal nome del suo file (es. "fortnite.toml"): serve per provarlo."""
    f = (CARTELLA / str(nome_file)).resolve()
    if f.parent != CARTELLA.resolve() or not f.is_file():
        return None, [f"tema {nome_file} non trovato"]
    return carica_tema_file(f)


def carica_tema_file(f):
    avvisi = []
    if f is None:
        return None, avvisi
    try:
        with open(f, "rb") as fh:
            dati = tomllib.load(fh)
    except Exception as e:  # noqa: BLE001
        return None, [f"il file {f.name} non si legge ({e}). Controlla virgolette e parentesi quadre"]

    colori = dati.get("colori", {}) or {}
    sfondo = dati.get("sfondo", {}) or {}
    mostra = dati.get("mostra", {}) or {}

    tema = {
        "nome": str(dati["nome"]) if dati.get("nome") else None,
        "colori": {
            "principale": _colore(colori.get("principale"), "principale", avvisi),
            "sfondo": _colore(colori.get("sfondo"), "sfondo", avvisi),
            "sfondo2": _colore(colori.get("sfondo2"), "sfondo2", avvisi),
            "testo": _colore(colori.get("testo"), "testo", avvisi),
        },
        "immagine": _immagine(sfondo.get("immagine"), avvisi),
        "scurisci": 0.55,
        "mostra": {},
    }

    if "scurisci" in sfondo:
        try:
            tema["scurisci"] = max(0, min(100, float(sfondo["scurisci"]))) / 100
        except (TypeError, ValueError):
            avvisi.append('"scurisci" deve essere un numero da 0 a 100')

    for parte in PARTI:
        if parte in mostra:
            if isinstance(mostra[parte], bool):
                tema["mostra"][parte] = mostra[parte]
            else:
                avvisi.append(f'"{parte}" sotto [mostra] deve essere true o false')
    return tema, avvisi
