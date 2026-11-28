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


# ------------------------------------------------------------------ modifiche ai profili
# Il software Elgato riscrive i suoi file mentre e' aperto: per cambiare un profilo lo
# chiudo, faccio la modifica (dopo una copia di sicurezza) e lo riapro.

def _cartella_profilo(pid):
    base = CARTELLA_PROFILI / "ProfilesV3"
    f = (base / str(pid)).resolve()
    if f.parent != base.resolve() or not f.name.lower().endswith(".sdprofile") or not f.is_dir():
        raise ValueError("profilo non trovato")
    return f


def _cartella_copie():
    from percorsi import BASE
    c = BASE / "copie_streamdeck"
    c.mkdir(exist_ok=True)
    return c


def _copia_sicurezza(cartella, motivo):
    import shutil
    import time
    nome = json.loads((cartella / "manifest.json").read_text(encoding="utf-8-sig")).get("Name", "profilo")
    pulito = "".join(ch if ch.isalnum() or ch in " -_()" else "_" for ch in nome)[:40].strip()
    base = _cartella_copie() / f"{time.strftime('%Y%m%d-%H%M%S')} {motivo} - {pulito}"
    contenitore, n = base, 2
    while contenitore.exists():                      # due copie nello stesso secondo: nome diverso
        contenitore = base.with_name(f"{base.name} ({n})")
        n += 1
    dest = contenitore / cartella.name
    shutil.copytree(cartella, dest)
    return dest


def _chiudi_elgato():
    """Chiude il software Stream Deck. Restituisce True se era aperto."""
    import time
    if not in_esecuzione():
        return False
    flags = 0x08000000
    subprocess.run(["taskkill", "/IM", "StreamDeck.exe"], capture_output=True, creationflags=flags)
    for _ in range(20):                              # aspetto fino a 5 secondi che si chiuda da solo
        if not in_esecuzione():
            break
        time.sleep(0.25)
    else:
        subprocess.run(["taskkill", "/F", "/IM", "StreamDeck.exe"], capture_output=True, creationflags=flags)
        time.sleep(1)
    time.sleep(0.5)
    return True


def _con_elgato_chiuso(lavoro):
    """Esegue lavoro() con il software Stream Deck chiuso, poi lo riapre (se era aperto)."""
    era_aperto = _chiudi_elgato()
    try:
        return lavoro()
    finally:
        if era_aperto:
            avvia_se_serve()


def _scrivi_manifest(cartella, dati):
    (cartella / "manifest.json").write_text(json.dumps(dati, ensure_ascii=False, separators=(",", ":")),
                                            encoding="utf-8")


def applica_abbinamenti(scelte):
    """
    scelte = [{"exe_gioco": [...nomi .exe del gioco...], "profilo": id cartella o None, "percorso": percorso exe}]
    Per ogni gioco: toglie il gioco dai profili a cui era abbinato e, se scelto, lo abbina al profilo.
    Tutto in una volta sola (il software Elgato si chiude e si riapre una volta).
    """
    def lavoro():
        cambiati = []
        base = CARTELLA_PROFILI / "ProfilesV3"
        manifest = {}
        for m in base.glob("*.sdProfile/manifest.json"):
            try:
                manifest[m.parent] = json.loads(m.read_text(encoding="utf-8-sig"))
            except Exception:  # noqa: BLE001
                continue
        toccati = set()
        for s in scelte:
            nomi = {e.lower() for e in s["exe_gioco"]}
            for cartella, d in manifest.items():               # tolgo i vecchi abbinamenti del gioco
                app = d.get("AppIdentifier") or ""
                if Path(app).name.lower() in nomi and cartella.name != s.get("profilo"):
                    d.pop("AppIdentifier", None)
                    toccati.add(cartella)
            if s.get("profilo"):
                cartella = _cartella_profilo(s["profilo"])
                if (manifest[cartella].get("AppIdentifier") or "") != s["percorso"]:
                    manifest[cartella]["AppIdentifier"] = s["percorso"]
                    toccati.add(cartella)
        for cartella in toccati:
            _copia_sicurezza(cartella, "prima-di-abbinare")
            _scrivi_manifest(cartella, manifest[cartella])
            cambiati.append(manifest[cartella].get("Name", cartella.name))
        return cambiati
    return _con_elgato_chiuso(lavoro)


def elimina_profilo(pid):
    """Sposta il profilo nella cartella delle copie di sicurezza (si puo' ripristinare)."""
    import shutil
    cartella = _cartella_profilo(pid)
    dati = json.loads((cartella / "manifest.json").read_text(encoding="utf-8-sig"))
    if dati.get("Name") == "Default Profile":
        raise ValueError("il profilo predefinito di Elgato non si puo' cancellare")

    def lavoro():
        dest = _copia_sicurezza(cartella, "eliminato")
        shutil.rmtree(cartella)
        return str(dest.parent)
    return _con_elgato_chiuso(lavoro)


def profili_eliminati():
    """Copie dei profili cancellati, dalla piu' recente: [{'id', 'nome'}]."""
    risultato = []
    c = _cartella_copie()
    for d in sorted(c.iterdir(), reverse=True):
        if d.is_dir() and " eliminato - " in d.name:
            prof = next(d.glob("*.sdProfile"), None)
            if prof:
                risultato.append({"id": d.name, "nome": d.name.split(" eliminato - ", 1)[1],
                                  "quando": f"{d.name[6:8]}/{d.name[4:6]} {d.name[9:11]}:{d.name[11:13]}"})
    return risultato


def ripristina_profilo(id_copia):
    """Rimette un profilo cancellato nel software Stream Deck."""
    import shutil
    copia = (_cartella_copie() / str(id_copia)).resolve()
    if copia.parent != _cartella_copie().resolve() or not copia.is_dir():
        raise ValueError("copia non trovata")
    prof = next(copia.glob("*.sdProfile"), None)
    dest = CARTELLA_PROFILI / "ProfilesV3" / prof.name

    def lavoro():
        if dest.exists():
            raise ValueError("il profilo e' gia' presente")
        shutil.copytree(prof, dest)
        shutil.rmtree(copia)                         # ripristinato: la copia non serve piu'
        return True
    return _con_elgato_chiuso(lavoro)


def profili():
    """Elenco dei profili: [{'id', 'nome', 'exe' (minuscolo o None), 'percorso_app'}]."""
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
            elenco.append({"id": m.parent.name, "nome": dati.get("Name") or "(senza nome)", "exe": exe,
                           "percorso_app": app or None, "dispositivo": (dati.get("Device") or {}).get("Model")})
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
    # il profilo arriva SENZA abbinamento: lo abbini tu dalla scheda Stream Deck (scelta dell'utente)
    contenuto = crea_profilo(nome, tasti, (dati.get("colori") or {}).get("principale"), None)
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
    """
    Per il pannello Impostazioni:
      giochi  = [{'gioco', 'file', 'exe' (lista), 'profilo' (nome o None), 'profilo_id', 'tasti', 'visto'}]
      profili = [{'id', 'nome', 'exe', 'percorso_app'}]  (tutti, tranne il "Default Profile")
    """
    from temi import elenco_temi
    elenco = [p for p in profili() if p["nome"] != "Default Profile"]
    giochi = []
    for t in elenco_temi():
        trovato = next((p for p in elenco if p["exe"] and p["exe"] in t["exe"]), None)
        giochi.append({"gioco": t["nome"], "file": t["file"], "exe": t["exe"],
                       "profilo": trovato["nome"] if trovato else None,
                       "profilo_id": trovato["id"] if trovato else None,
                       "tasti": t.get("tasti", 0), "visto": percorso_visto(t["exe"]) is not None})
    return {"giochi": giochi, "profili": elenco}
