"""
Crea la cartella "dist/CubeControl" con CubeControl.exe pronto da usare.

Accanto all'exe vengono copiati:
  - ui, librerie         (sempre aggiornati)
  - config.toml, temi    (solo se mancano: non cancella le tue modifiche)
"""
import shutil
import subprocess
import sys
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
DIST = RADICE / "build" / "dist"        # PyInstaller lavora qui (svuota la cartella a ogni giro)
TEMP = DIST / "CubeControl"
USCITA = RADICE / "dist" / "CubeControl"   # cartella finale: config.toml e temi non vengono toccati


def cubecontrol_aperto():
    import psutil
    for p in psutil.process_iter(["name"]):
        if (p.info["name"] or "").lower() in ("cubecontrol.exe", "gamedeck.exe"):
            return True
    return False


def file_versione():
    """Scrive le informazioni di versione che Windows mostra in Proprieta' > Dettagli dell'exe."""
    sys.path.insert(0, str(RADICE))
    from versione import NOME, VERSIONE
    n = [int(x) for x in VERSIONE.split(".")] + [0]
    testo = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers=({n[0]}, {n[1]}, {n[2]}, 0), prodvers=({n[0]}, {n[1]}, {n[2]}, 0)),
  kids=[StringFileInfo([StringTable('041004b0', [
    StringStruct('ProductName', '{NOME}'),
    StringStruct('FileDescription', '{NOME}'),
    StringStruct('FileVersion', '{VERSIONE}'),
    StringStruct('ProductVersion', '{VERSIONE}'),
    StringStruct('OriginalFilename', 'CubeControl.exe')])]),
    VarFileInfo([VarStruct('Translation', [0x0410, 1200])])]
)
"""
    percorso = RADICE / "build" / "versione_exe.txt"
    percorso.parent.mkdir(exist_ok=True)
    percorso.write_text(testo, encoding="utf-8")
    return percorso, VERSIONE


def main():
    if cubecontrol_aperto():
        print("ERRORE: Cube Control e' aperto. Chiudilo (tasto destro sulla schermata > Chiudi Cube Control)")
        print("e rilancia crea_exe.bat.")
        sys.exit(1)
    info_versione, versione = file_versione()
    print(f"Versione {versione}")
    comando = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--onedir", "--noconsole", "--uac-admin",
        "--name", "CubeControl", "--icon", str(RADICE / "icona.ico"),
        "--version-file", str(info_versione),
        "--distpath", str(DIST), "--workpath", str(RADICE / "build"), "--specpath", str(RADICE / "build"),
        "--collect-all", "webview", "--collect-all", "clr_loader", "--collect-all", "pythonnet",
        "--hidden-import", "clr",
        *[x for m in ("giochi", "sensori", "fps", "rtss", "temi", "avvio_automatico", "percorsi", "menu", "versione", "impostazioni", "streamdeck", "vassoio", "pystray._win32", "aggiornamenti", "profili_streamdeck")
          for x in ("--hidden-import", m)],
        "--paths", str(RADICE),
        str(RADICE / "main.py"),
    ]
    print("Creo l'eseguibile (ci vuole qualche minuto)...")
    subprocess.run(comando, check=True, cwd=RADICE)

    print("Aggiorno CubeControl.exe nella cartella finale...")
    USCITA.mkdir(parents=True, exist_ok=True)
    try:
        if (USCITA / "_internal").exists():
            shutil.rmtree(USCITA / "_internal")
        shutil.copytree(TEMP / "_internal", USCITA / "_internal")
        shutil.copy2(TEMP / "CubeControl.exe", USCITA / "CubeControl.exe")
    except PermissionError:
        print("\nERRORE: Cube Control e' ancora aperto. Chiudilo (Gestione attivita') e riprova.")
        sys.exit(1)

    print("Copio grafica e librerie...")
    for nome in ("ui", "librerie"):
        dest = USCITA / nome
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(RADICE / nome, dest)

    vecchia = RADICE / "dist" / "GameDeck"     # cartella con il nome precedente del programma
    if vecchia.is_dir() and not (USCITA / "config.toml").exists():
        print("Recupero impostazioni e temi dalla vecchia cartella dist\\GameDeck...")
        if (vecchia / "config.toml").exists():
            shutil.copy2(vecchia / "config.toml", USCITA / "config.toml")
        if (vecchia / "temi").is_dir():
            shutil.copytree(vecchia / "temi", USCITA / "temi", dirs_exist_ok=True)

    print("Copio impostazioni e temi (solo quelli che mancano)...")
    if not (USCITA / "config.toml").exists():
        shutil.copy2(RADICE / "config.toml", USCITA / "config.toml")
    (USCITA / "temi").mkdir(exist_ok=True)
    for f in (RADICE / "temi").iterdir():
        if f.is_file() and (f.name == "_modello.toml" or not (USCITA / "temi" / f.name).exists()):
            shutil.copy2(f, USCITA / "temi" / f.name)
    for doc in ("LEGGIMI.md", "GUIDA_STREAMDECK.md", "NOVITA.md"):
        shutil.copy2(RADICE / doc, USCITA / doc)

    print(f"\nFatto! Il programma e' in: {USCITA}")
    print("Avvialo con CubeControl.exe")


if __name__ == "__main__":
    main()
