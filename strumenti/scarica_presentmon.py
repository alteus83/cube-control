"""
Scarica PresentMon (programma gratuito e open source di Intel) dal suo sito
ufficiale su GitHub e lo mette nella cartella "librerie" come PresentMon.exe.
Serve per leggere gli FPS senza RTSS.
"""
import sys
import urllib.request
from pathlib import Path

VERSIONE = "2.3.1"
URL = f"https://github.com/GameTechDev/PresentMon/releases/download/v{VERSIONE}/PresentMon-{VERSIONE}-x64.exe"
PAGINA = "https://github.com/GameTechDev/PresentMon/releases"
CARTELLA = Path(__file__).resolve().parent.parent / "librerie"
DEST = CARTELLA / "PresentMon.exe"


def main():
    CARTELLA.mkdir(exist_ok=True)
    if DEST.exists() and DEST.stat().st_size > 100_000:
        print("  PresentMon e' gia' presente.")
        return 0
    print(f"  Scarico PresentMon {VERSIONE} ...")
    try:
        richiesta = urllib.request.Request(URL, headers={"User-Agent": "CubeControl-installer"})
        with urllib.request.urlopen(richiesta, timeout=120) as r:
            dati = r.read()
    except Exception as e:  # noqa: BLE001
        return fallito(f"download non riuscito ({e})")
    if dati[:2] != b"MZ" or len(dati) < 100_000:
        return fallito("il file scaricato non sembra un programma valido")
    DEST.write_bytes(dati)
    print(f"  Fatto: {DEST}")
    return 0


def fallito(motivo):
    print(f"\n  ATTENZIONE: {motivo}.")
    print("  Gli FPS useranno RTSS (se acceso). Per usare PresentMon:")
    print(f"   1) apri {PAGINA}")
    print("   2) scarica il file PresentMon-...-x64.exe")
    print(f"   3) copialo in {CARTELLA} (puoi lasciargli il nome com'e')")
    return 1


if __name__ == "__main__":
    sys.exit(main())
