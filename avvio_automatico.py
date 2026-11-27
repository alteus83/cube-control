"""
Avvio automatico con Windows.

Si attiva o disattiva con config.toml, sezione [avvio], voce "automatico".
Il programma crea (o toglie) un'attivita' nell'Utilita' di pianificazione di Windows
che lo avvia all'accesso, con i permessi di amministratore e senza chiedere conferma.
Serve che il programma sia avviato come amministratore (avvia.bat o CubeControl.exe lo fanno).
"""
import subprocess
import sys

from percorsi import BASE

NOME_ATTIVITA = "Cube Control"
VECCHI_NOMI = ["GameDeck Display"]          # nome precedente del programma: va tolto
CREATE_NO_WINDOW = 0x08000000


def _schtasks(*argomenti):
    r = subprocess.run(["schtasks", *argomenti], capture_output=True, text=True,
                       encoding="mbcs", errors="replace", creationflags=CREATE_NO_WINDOW)
    return r.returncode, (r.stdout + r.stderr).strip()


def _comando():
    """Cosa deve lanciare Windows all'accesso."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    pythonw = BASE / ".venv" / "Scripts" / "pythonw.exe"
    return f'"{pythonw}" "{BASE / "main.py"}"'


def _e_amministratore():
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:  # noqa: BLE001
        return False


def esiste():
    codice, _ = _schtasks("/Query", "/TN", NOME_ATTIVITA)
    return codice == 0


def sincronizza(cfg):
    """Mette Windows d'accordo con quello che c'e' scritto in config.toml."""
    if sys.platform != "win32":
        return
    if _e_amministratore():
        for vecchio in VECCHI_NOMI:             # toglie l'avvio automatico registrato col vecchio nome
            if _schtasks("/Query", "/TN", vecchio)[0] == 0:
                _schtasks("/Delete", "/F", "/TN", vecchio)
                print(f'Avvio automatico "{vecchio}" (vecchio nome) rimosso.')
    voluto = bool(cfg.get("avvio", {}).get("automatico", False))
    attuale = esiste()
    if not voluto and not attuale:
        return
    if not _e_amministratore():
        print("Avvio automatico: non posso cambiarlo, il programma non e' avviato come amministratore.")
        return
    if voluto:
        # /F sovrascrive: cosi' il percorso resta giusto anche se sposti la cartella
        codice, testo = _schtasks("/Create", "/F", "/TN", NOME_ATTIVITA, "/TR", _comando(),
                                  "/SC", "ONLOGON", "/RL", "HIGHEST", "/DELAY", "0000:15")
        print("Avvio automatico con Windows: ATTIVO" if codice == 0
              else f"Avvio automatico: non riuscito ({testo})")
    else:
        codice, testo = _schtasks("/Delete", "/F", "/TN", NOME_ATTIVITA)
        print("Avvio automatico con Windows: DISATTIVATO" if codice == 0
              else f"Avvio automatico: non riesco a toglierlo ({testo})")
