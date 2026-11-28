"""
Trova dove sono installati i giochi, per abbinarli ai profili Stream Deck senza dover
cercare il file .exe a mano.

- Steam: legge le librerie (anche su altri dischi) e i file "appmanifest" dei giochi.
- Epic: legge i file "Manifests" del launcher Epic.
- Collegamenti del desktop: .lnk normali e collegamenti Internet di Steam
  (steam://rungameid/NUMERO) ed Epic (com.epicgames.launcher://apps/...).
Solo lettura: non cambia niente in Steam o in Epic.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ESCLUDI = re.compile(r"unins|crash|redist|vc_redist|dxsetup|setup|report|helper|install|bootstrap|"
                     r"easyanticheat|dotnet|qtwebengine|downloader|attestation|launcher", re.I)


def _steam_cartella():
    if sys.platform != "win32":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
            return Path(winreg.QueryValueEx(k, "SteamPath")[0])
    except OSError:
        return None


def giochi_steam():
    """[{'id', 'nome', 'cartella'}] di tutte le librerie Steam."""
    steam = _steam_cartella()
    if not steam:
        return []
    librerie = {steam}
    vdf = steam / "steamapps" / "libraryfolders.vdf"
    if vdf.is_file():
        testo = vdf.read_text(encoding="utf-8", errors="ignore")
        librerie |= {Path(p.replace("\\\\", "\\")) for p in re.findall(r'"path"\s+"([^"]+)"', testo)}
    giochi, visti = [], set()
    for lib in librerie:
        for m in (lib / "steamapps").glob("appmanifest_*.acf"):
            t = m.read_text(encoding="utf-8", errors="ignore")
            app = re.search(r'"appid"\s+"(\d+)"', t)
            nome = re.search(r'"name"\s+"([^"]+)"', t)
            cart = re.search(r'"installdir"\s+"([^"]+)"', t)
            if app and cart and app.group(1) not in visti:
                visti.add(app.group(1))
                giochi.append({"id": app.group(1), "nome": nome.group(1) if nome else cart.group(1),
                               "cartella": lib / "steamapps" / "common" / cart.group(1)})
    return giochi


def giochi_epic():
    """[{'id', 'nome', 'cartella', 'exe'}] dei giochi installati con il launcher Epic."""
    cartella = Path(os.environ.get("ProgramData", r"C:\ProgramData")) / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"
    giochi = []
    for f in cartella.glob("*.item"):
        try:
            d = json.loads(f.read_text(encoding="utf-8-sig", errors="ignore"))
        except Exception:  # noqa: BLE001
            continue
        if d.get("InstallLocation"):
            codici = {str(d.get(k, "")).lower() for k in ("AppName", "CatalogItemId", "MainGameAppName",
                                                            "MainGameCatalogItemId") if d.get(k)}
            giochi.append({"id": d.get("AppName", ""), "nome": d.get("DisplayName", ""), "codici": codici,
                           "cartella": Path(d["InstallLocation"]), "exe": d.get("LaunchExecutable", "")})
    return giochi


def _exe_nella_cartella(cartella, nomi_voluti, profondita=5):
    """Cerca nella cartella un .exe con uno dei nomi voluti; altrimenti il .exe piu' grande "da gioco"."""
    cartella = Path(cartella)
    if not cartella.is_dir():
        return None
    voluti = [n.lower() for n in nomi_voluti]
    trovati, candidati = {}, []
    base = len(cartella.parts)
    for radice, cartelle, file in os.walk(cartella):
        if len(Path(radice).parts) - base >= profondita:
            cartelle[:] = []
        for f in file:
            if f.lower().endswith(".exe"):
                p = Path(radice) / f
                if f.lower() in voluti:
                    trovati[f.lower()] = p
                elif not ESCLUDI.search(f):
                    candidati.append(p)
    for n in voluti:                                 # nell'ordine scritto nel tema
        if n in trovati:
            return _maiuscole_vere(trovati[n])
    if candidati:
        return _maiuscole_vere(max(candidati, key=lambda p: p.stat().st_size))
    return None


def _maiuscole_vere(percorso):
    """Steam salva i percorsi in minuscolo: li riscrivo con le maiuscole vere, come li vede Windows."""
    try:
        return Path(percorso).resolve(strict=True)
    except OSError:
        return Path(percorso)


def trova_exe(nomi_exe, nome_gioco=""):
    """Cerca il gioco tra quelli installati con Steam ed Epic. Restituisce il percorso o None."""
    nomi = [n.lower() for n in nomi_exe]
    nome_gioco = nome_gioco.lower()
    for g in giochi_steam() + giochi_epic():
        # prima i giochi che contengono uno dei .exe del tema
        p = _exe_nella_cartella(g["cartella"], nomi)
        if p and p.name.lower() in nomi:
            return str(p)
    for g in giochi_steam() + giochi_epic():
        # poi per nome del gioco (es. "RimWorld" nel nome della libreria)
        if nome_gioco and (nome_gioco in g["nome"].lower() or g["nome"].lower() in nome_gioco):
            p = _exe_nella_cartella(g["cartella"], nomi)
            if p:
                return str(p)
    return None


def da_collegamento(file, nomi_exe=()):
    """
    Dal collegamento del desktop al file .exe del gioco:
      .exe -> se stesso; .lnk -> la sua destinazione;
      .url di Steam o Epic -> il .exe del gioco nella cartella di installazione.
    """
    f = Path(file)
    est = f.suffix.lower()
    if est == ".exe":
        return str(f)
    if est == ".lnk":
        ps = f"(New-Object -ComObject WScript.Shell).CreateShortcut('{str(f).replace(chr(39), chr(39) * 2)}').TargetPath"
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True,
                           creationflags=0x08000000)
        dest = r.stdout.strip()
        if dest.lower().endswith(".exe"):
            return dest
        return None
    if est == ".url":
        testo = f.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"^URL=(.+)$", testo, re.M)
        url = m.group(1).strip() if m else ""
        m = re.match(r"steam://(?:rungameid|run)/(\d+)", url)
        if m:
            g = next((x for x in giochi_steam() if x["id"] == m.group(1)), None)
            p = _exe_nella_cartella(g["cartella"], nomi_exe) if g else None
            return str(p) if p else None
        m = re.search(r"apps/([^?]+)", url)
        if "epicgames" in url and m:
            # es. apps/fn%3A4fe75bbc...%3AFortnite = spazio:catalogo:nome
            from urllib.parse import unquote
            parti = {x.lower() for x in unquote(m.group(1)).split(":") if x}
            g = next((x for x in giochi_epic() if x["codici"] & parti), None)
            p = _exe_nella_cartella(g["cartella"], nomi_exe) if g else None
            return str(p) if p else None
    return None
