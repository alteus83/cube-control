"""
Cube Control - programma principale.

Apre una finestra a tutto schermo sul monitor piccolo (800x600) e ogni
secondo ci mostra temperature, utilizzo e memorie del PC.

Uso:
    python main.py              avvio normale
    python main.py --demo       dati finti (per provare la grafica)
    python main.py --finestra   finestra normale sul monitor principale (per prove)
    python main.py --sensori    salva in "elenco_sensori.txt" tutti i sensori trovati
    python main.py --fps        prova la lettura degli FPS per 30 secondi
"""
import argparse
import json
import os
import sys
import threading
import time
import tomllib
from percorsi import BASE

FILE_CONFIG = BASE / "config.toml"


def carica_config():
    with open(FILE_CONFIG, "rb") as f:
        return tomllib.load(f)


def scegli_schermo(webview, cfg):
    """Trova il monitor piccolo. Restituisce None se non lo trova."""
    schermi = list(webview.screens)
    print("Monitor trovati:")
    for i, s in enumerate(schermi, 1):
        print(f"  {i}) {s.width}x{s.height} in posizione ({s.x}, {s.y}), scala {s.scale:.2f}")

    numero = int(cfg["schermo"].get("numero_monitor", 0))
    if numero > 0:
        if numero <= len(schermi):
            return schermi[numero - 1]
        print(f"ATTENZIONE: il monitor numero {numero} non esiste, cerco in automatico.")

    larghezza = int(cfg["schermo"]["larghezza"])
    altezza = int(cfg["schermo"]["altezza"])
    for s in schermi:
        # confronto sia in pixel "logici" sia in pixel reali (se Windows ingrandisce)
        if (s.width, s.height) == (larghezza, altezza) or \
           (s.physical_width, s.physical_height) == (larghezza, altezza):
            return s
    if len(schermi) > 1:
        # ripiego: il monitor con meno pixel
        return min(schermi, key=lambda s: s.physical_width * s.physical_height)
    return None


def ciclo_aggiornamento(finestra, cfg, demo, api):
    """Gira in sottofondo: legge i sensori e li manda alla schermata."""
    from giochi import RilevatoreGioco
    from sensori import LettoreSensori, SensoriDemo

    lettore = SensoriDemo() if demo else LettoreSensori(cfg)
    api._lettore = lettore                      # per chiuderlo per bene all'uscita
    if not demo and lettore.errore:
        print("ATTENZIONE - sensori avanzati non disponibili:", lettore.errore)
        print("  Le temperature non verranno mostrate. Controlla di aver avviato")
        print("  come amministratore e di aver installato PawnIO (vedi LEGGIMI.md).")

    impostazioni = {"soglie": cfg.get("soglie", {}), "grafici": cfg.get("grafici", {})}
    finestra.evaluate_js(f"impostazioni({json.dumps(impostazioni)})")
    if api._vassoio is not None:
        api._vassoio.avvia()                    # icona vicino all'orologio
    if not demo and cfg.get("avvio", {}).get("ridotto_a_icona", False):
        api.fuori_dalla_barra(True)             # niente pulsante nella barra: resta l'icona vicino all'orologio
    if not demo and api._aggiornamenti is not None:
        api._aggiornamenti.avvia_controllo_periodico()
    if not demo and not cfg.get("avvio", {}).get("benvenuto_visto", False):
        # primo avvio: apro le Impostazioni sulla scheda "Controllo" con i passi da verificare
        def benvenuto():
            time.sleep(4)
            api._impostazioni._apri(scheda="controllo")
            from menu import scrivi_config
            scrivi_config("avvio", "benvenuto_visto", "true")
            cfg.setdefault("avvio", {})["benvenuto_visto"] = True
        threading.Thread(target=benvenuto, daemon=True).start()

    import streamdeck
    from temi import carica_tema

    if not demo and streamdeck.attivo(cfg):
        # aspetto un po': all'accensione del PC il software Elgato potrebbe partire da solo
        timer = threading.Timer(20, lambda: print(streamdeck.avvia_se_serve()))
        timer.daemon = True                     # non deve tenere aperto il programma alla chiusura
        timer.start()

    rilevatore = RilevatoreGioco(cfg)
    api._rilevatore = rilevatore               # per "Non e' un gioco" dal menu
    ultimo_gioco = None
    nome_tema = None            # nome mostrato se il tema ne ha uno suo
    try:
        while True:
            dati = lettore.leggi()
            dati["ora"] = time.strftime("%H:%M")
            dati["gioco"] = rilevatore.aggiorna(dati.get("fps"))
            api._sensori_ok = dati.get("sensori_ok", True) is not False   # per la scheda Controllo
            api._gioco_attuale = ({"nome": nome_tema or dati["gioco"]["nome"], "exe": dati["gioco"]["exe"]}
                                  if dati["gioco"]["modo"] == "gioco" else None)
            if dati["gioco"]["nome"] != ultimo_gioco:
                ultimo_gioco = dati["gioco"]["nome"]
                if ultimo_gioco:
                    exe = dati["gioco"]["exe"]
                    print("Gioco riconosciuto:", ultimo_gioco, "-", exe)
                    tema, avvisi = carica_tema(exe)
                    for a in avvisi:
                        print("  ATTENZIONE tema:", a)
                    print("  Tema:", "trovato" if tema else f"nessuno (per averlo crea temi\\{exe.lower().removesuffix('.exe')}.toml)")
                    nome_tema = tema["nome"] if tema else None
                    if not demo:
                        from giochi import percorso_exe
                        streamdeck.ricorda_gioco(exe, percorso_exe((dati.get("fps") or {}).get("pid")))
                    if not demo and streamdeck.percorso_exe() is not None:
                        profilo = streamdeck.profilo_per_exe(exe)
                        print("  Profilo Stream Deck:", profilo or "nessuno abbinato a questo gioco")
                    try:
                        finestra.evaluate_js(f"impostaTema({json.dumps(tema)})")
                    except Exception:  # noqa: BLE001 - finestra chiusa
                        break
                else:
                    print("Nessun gioco: schermata desktop")
                    nome_tema = None
            if nome_tema and dati["gioco"]["modo"] == "gioco":
                dati["gioco"]["nome"] = nome_tema
            try:
                finestra.evaluate_js(f"aggiorna({json.dumps(dati)})")
            except Exception:  # noqa: BLE001 - finestra chiusa
                break
            # riletto ogni volta: si puo' cambiare dal pannello impostazioni senza riavviare
            time.sleep(max(0.25, float(cfg.get("aggiornamento", {}).get("secondi", 1))))
    finally:
        if hasattr(lettore, "chiudi"):
            lettore.chiudi()


def salva_elenco_sensori():
    from sensori import LettoreSensori
    lettore = LettoreSensori(carica_config(), con_fps=False)
    testo = lettore.elenco_completo()
    lettore.chiudi()
    dest = BASE / "elenco_sensori.txt"
    dest.write_text(testo, encoding="utf-8")
    print(testo)
    print(f"\nSalvato in: {dest}")


def prova_fps():
    """Mostra per 30 secondi quali programmi disegnano e a quanti FPS."""
    from fps import LettoreFPSCompleto
    cfg = carica_config()
    lettore = LettoreFPSCompleto(cfg.get("fps", {}))
    print("Avvio la lettura degli FPS. Lancia un gioco e osserva (30 secondi)...")
    for _ in range(30):
        time.sleep(1)
        r = lettore.leggi()
        riga = f"FPS = {r['valore']}  gioco = {r['app']}  fonte = {r.get('fonte')}"
        print(riga)
        if lettore.pm is not None:
            for x in lettore.pm.elenco():
                print(f"      visto: {x['app']:<32} {x['fps']:>7} fps" + ("  (ignorato)" if x["ignorato"] else ""))
    if lettore.errore:
        print("Messaggio di PresentMon:", lettore.errore)
    lettore.chiudi()


def messaggi_su_file():
    """Senza finestra nera (pythonw) non c'e' dove scrivere: i messaggi vanno in log.txt."""
    if sys.stdout is None or sys.stderr is None:
        file_log = BASE / "log.txt"
        # si aggiunge in fondo (cosi' una seconda copia non cancella il log di quella aperta);
        # oltre 1 MB si ricomincia da capo
        modo = "w" if file_log.exists() and file_log.stat().st_size > 1_000_000 else "a"
        log = open(file_log, modo, encoding="utf-8", buffering=1)
        log.write("\n")
        sys.stdout = sys.stderr = log
        from versione import NOME, VERSIONE
        print(f"{NOME} {VERSIONE} avviato alle", time.strftime("%H:%M:%S"))


_mutex = None


def gia_in_esecuzione(attesa=0):
    """
    True se un altro Cube Control e' gia' aperto (per esempio partito da solo con Windows).
    Con attesa > 0 aspetta fino a quei secondi che l'altro si chiuda (serve al riavvio).
    """
    global _mutex
    if sys.platform != "win32":
        return False
    import ctypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateMutexW.restype = ctypes.c_void_p
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    fine = time.monotonic() + attesa
    while True:
        # "Local\": vale per la sessione dell'utente, con o senza permessi di amministratore
        # (CUBECONTROL_ISTANZA serve solo per le prove: una copia di prova accanto a quella vera)
        _mutex = k32.CreateMutexW(None, False, "Local\\" + os.environ.get("CUBECONTROL_ISTANZA", "CubeControl"))
        if ctypes.get_last_error() != 183:             # ERROR_ALREADY_EXISTS
            return False
        k32.CloseHandle(_mutex)
        _mutex = None
        if time.monotonic() >= fine:
            return True
        time.sleep(0.5)


_chiusura = threading.Lock()


def chiudi_tutto(api):
    """La schermata e' chiusa: chiudo le Impostazioni, fermo PresentMon, sensori e icona, poi esco davvero."""
    if not _chiusura.acquire(blocking=False):
        return                                  # chiusura gia' in corso
    print("Chiusura di Cube Control: fermo PresentMon e i sensori")
    try:
        if getattr(api, "_impostazioni", None) is not None:
            api._impostazioni._chiudi_finestra()
        if getattr(api, "_vassoio", None) is not None:
            api._vassoio.ferma()
        lettore = getattr(api, "_lettore", None)
        if lettore is not None and hasattr(lettore, "chiudi"):
            lettore.chiudi()
    except Exception as e:  # noqa: BLE001
        print("Errore durante la chiusura:", e)
    print("Cube Control chiuso.")
    try:
        sys.stdout.flush()
    except Exception:  # noqa: BLE001
        pass
    # esce subito anche se qualche parte (icona, timer, lettura dati) e' ancora in attesa
    os._exit(0)


def main():
    messaggi_su_file()
    parser = argparse.ArgumentParser(description="Cube Control")
    parser.add_argument("--demo", action="store_true", help="usa dati finti")
    parser.add_argument("--finestra", action="store_true", help="finestra normale per prove")
    parser.add_argument("--sensori", action="store_true", help="elenca tutti i sensori")
    parser.add_argument("--fps", action="store_true", help="prova la lettura degli FPS")
    parser.add_argument("--riavvio", action="store_true", help="(interno) aspetta che la copia precedente si chiuda")
    parser.add_argument("--imposta-avvio", choices=["si", "no"],
                        help="(installatore) attiva o toglie l'avvio con Windows ed esce")
    args = parser.parse_args()

    if args.fps:
        prova_fps()
        return

    if args.sensori:
        salva_elenco_sensori()
        return

    if args.imposta_avvio:
        from avvio_automatico import sincronizza
        from menu import scrivi_config
        attivo = args.imposta_avvio == "si"
        scrivi_config("avvio", "automatico", "true" if attivo else "false")
        cfg = carica_config()
        sincronizza(cfg)
        return

    if not args.demo and not args.finestra and gia_in_esecuzione(attesa=20 if args.riavvio else 0):
        print("Cube Control e' gia' in esecuzione: non ne apro un secondo.")
        if not args.riavvio and sys.platform == "win32":
            import ctypes
            # MB_OK | MB_ICONINFORMATION | MB_SETFOREGROUND | MB_TOPMOST
            ctypes.windll.user32.MessageBoxW(
                None, "Cube Control è già aperto.\n\nLo trovi sul monitor piccolo e con la sua icona vicino "
                "all'orologio (se non la vedi, è sotto la freccina ^).\n\nSe pensi che sia una versione vecchia: "
                "Gestione attività (Ctrl+Maiusc+Esc) → CubeControl → Termina attività, poi riaprilo.",
                "Cube Control", 0x40 | 0x10000 | 0x40000)
        return

    import webview

    cfg = carica_config()
    if not args.demo and not args.finestra:
        from avvio_automatico import sincronizza
        sincronizza(cfg)
    larghezza = int(cfg["schermo"]["larghezza"])
    altezza = int(cfg["schermo"]["altezza"])
    pagina = str(BASE / "ui" / "index.html")

    from impostazioni import ApiImpostazioni
    from menu import ApiMenu
    api = ApiMenu(cfg, demo=args.demo)          # azioni del menu del tasto destro
    api._impostazioni = ApiImpostazioni(cfg, api, demo=args.demo)   # finestra Impostazioni
    from vassoio import Vassoio
    api._vassoio = Vassoio(api)                 # icona nell'area di notifica
    from aggiornamenti import Aggiornamenti
    api._aggiornamenti = Aggiornamenti(cfg)     # controllo nuove versioni su GitHub

    schermo = None if args.finestra else scegli_schermo(webview, cfg)
    if schermo is None:
        if not args.finestra:
            print("Monitor piccolo non trovato: apro una finestra normale.")
        finestra = webview.create_window(
            "Cube Control", pagina, width=larghezza, height=altezza, js_api=api,
            resizable=False, background_color="#07090d")
        api._collega(finestra, 0, pieno=False)
    else:
        print(f"Uso il monitor {schermo.width}x{schermo.height} in ({schermo.x}, {schermo.y}).")
        finestra = webview.create_window(
            "Cube Control", pagina, screen=schermo, js_api=api,
            width=schermo.width, height=schermo.height,
            frameless=True, fullscreen=True, resizable=False, easy_drag=False,
            on_top=bool(cfg["schermo"].get("sempre_in_primo_piano", False)),
            background_color="#07090d")
        numero = next((i for i, s in enumerate(webview.screens, 1)
                       if (s.x, s.y, s.width, s.height) == (schermo.x, schermo.y, schermo.width, schermo.height)), 0)
        api._collega(finestra, numero, pieno=True)

    # chiudendo la schermata (X, Alt+F4, menu) si chiude tutto, anche le Impostazioni se aperte
    finestra.events.closed += lambda: threading.Thread(target=chiudi_tutto, args=(api,), daemon=True).start()
    webview.start(ciclo_aggiornamento, (finestra, cfg, args.demo, api), debug=False)
    chiudi_tutto(api)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as e:  # noqa: BLE001
        print("\nERRORE:", type(e).__name__, e)
        if sys.stdin and sys.stdin.isatty():
            input("Premi INVIO per chiudere...")
        raise
