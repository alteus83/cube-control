"""
Azioni del menu che si apre con il tasto destro sulla schermata.

La pagina (ui/app.js) chiama questi metodi con  window.pywebview.api.<nome>(...).
Le scelte che devono restare (monitor, avvio automatico) vengono scritte in
config.toml cambiando solo la riga interessata: i commenti restano.
"""
import os
import re
import subprocess
import threading

from percorsi import BASE

FILE_CONFIG = BASE / "config.toml"


def scrivi_config(sezione, chiave, valore):
    """Cambia 'chiave = ...' dentro [sezione] di config.toml. valore e' gia' in formato TOML."""
    righe = FILE_CONFIG.read_text(encoding="utf-8").splitlines(keepends=True)
    nuova = f"{chiave} = {valore}\n"
    intestazione = None                     # riga di [sezione]
    for i, riga in enumerate(righe):
        r = riga.strip()
        if r.startswith("["):
            if intestazione is not None:    # finita la sezione senza trovare la chiave
                break
            if r == f"[{sezione}]":
                intestazione = i
        elif intestazione is not None and re.match(rf"{re.escape(chiave)}\s*=", r):
            righe[i] = nuova                # trovata: la sostituisco
            break
    if nuova not in righe:                  # chiave (o sezione) mancante: la aggiungo
        if intestazione is None:
            righe.append(f"\n[{sezione}]\n{nuova}")
        else:
            righe.insert(intestazione + 1, nuova)
    FILE_CONFIG.write_text("".join(righe), encoding="utf-8")


class ApiMenu:
    """I metodi pubblici sono quelli che la pagina puo' chiamare."""

    def __init__(self, cfg, demo=False):
        self._cfg = cfg
        self._demo = demo
        self._finestra = None
        self._monitor_attuale = 0
        self._pieno = False
        self._impostazioni = None               # ApiImpostazioni, collegata da main.py
        self._vassoio = None                    # icona nell'area di notifica, collegata da main.py
        self._fuori_barra = False
        self._aggiornamenti = None              # controllo versioni su GitHub, collegato da main.py
        self._sensori_ok = None                 # True/False appena arrivano i primi dati (per il Controllo)
        self._lettore = None                    # lettore dei sensori, chiuso da main.chiudi_tutto
        self._senza_profilo = None              # ultimo gioco riconosciuto senza profilo Stream Deck
        self._avvisati = set()

    def _collega(self, finestra, monitor_attuale, pieno):
        self._finestra = finestra
        self._monitor_attuale = monitor_attuale
        self._pieno = pieno

    # ---------- letture
    def stato(self):
        import webview
        from avvio_automatico import esiste
        schermi = []
        for i, s in enumerate(webview.screens, 1):
            schermi.append({"n": i, "testo": f"Monitor {i} - {s.width}x{s.height}"})
        from versione import NOME, VERSIONE
        return {
            "nome": NOME,
            "versione": VERSIONE,
            "monitor": schermi,
            "monitor_attuale": self._monitor_attuale,
            "avvio_automatico": esiste(),
            "ridotto_a_icona": bool(self._cfg.get("avvio", {}).get("ridotto_a_icona", False)),
            "aggiornamento": dict(self._aggiornamenti.stato) if self._aggiornamenti else None,
            "senza_profilo": self._senza_profilo,
            "demo": self._demo,
        }

    def segnala_senza_profilo(self, nome, exe, tema):
        """Un gioco senza profilo Stream Deck: avviso vicino all'orologio (una volta) e voce nel menu."""
        from temi import _trova_file
        f = _trova_file(exe)
        self._senza_profilo = {"nome": nome, "exe": exe, "file": f.name if f else None}
        if exe.lower() in self._avvisati or self._vassoio is None:
            return
        self._avvisati.add(exe.lower())
        self._vassoio.avviso(
            f"{nome}: nessun profilo Stream Deck",
            "Tasto destro sulla schermata → \"Crea profilo Stream Deck\" (oppure Impostazioni → Stream Deck).")

    def apri_streamdeck(self):
        """Voce del menu: apre le Impostazioni sulla scheda Stream Deck."""
        if self._impostazioni is not None:
            self._impostazioni._apri(scheda="streamdeck")
        return "ok"

    def installa_aggiornamento(self):
        if self._aggiornamenti is None:
            return "Aggiornamenti non disponibili"
        return self._aggiornamenti.installa(self.chiudi)

    # ---------- azioni
    def sposta_monitor(self, numero):
        import webview
        numero = int(numero)
        schermi = list(webview.screens)
        if not 1 <= numero <= len(schermi):
            return "Monitor non trovato"
        s = schermi[numero - 1]
        f = self._finestra
        try:
            if self._pieno:
                f.toggle_fullscreen()            # esco dallo schermo intero...
            f.move(s.x, s.y)                     # ...mi sposto sul monitor scelto...
            if self._pieno:
                f.toggle_fullscreen()            # ...e torno a schermo intero li'
        except Exception as e:  # noqa: BLE001
            print("Spostamento monitor non riuscito:", e)
        self._monitor_attuale = numero
        if not self._demo:
            scrivi_config("schermo", "numero_monitor", str(numero))
        print(f"Schermata spostata sul monitor {numero}")
        return "ok"

    def imposta_avvio(self, attivo):
        from avvio_automatico import esiste, sincronizza
        attivo = bool(attivo)
        scrivi_config("avvio", "automatico", "true" if attivo else "false")
        self._cfg.setdefault("avvio", {})["automatico"] = attivo
        sincronizza(self._cfg)
        return esiste()

    def apri_impostazioni(self):
        """Apre la finestra Impostazioni sul monitor grande."""
        if self._impostazioni is not None:
            self._impostazioni._apri()
        else:                                   # ripiego: il file con il Blocco note
            blocco_note = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "notepad.exe")
            subprocess.Popen([blocco_note, str(FILE_CONFIG)])
        return "ok"

    def _handle(self):
        """Il "numero" Windows della finestra della schermata."""
        try:
            return int(self._finestra.native.Handle.ToInt64())
        except Exception:  # noqa: BLE001
            import ctypes
            return ctypes.windll.user32.FindWindowW(None, "Cube Control") or None

    def fuori_dalla_barra(self, attivo):
        """
        "Ridotto a icona": la schermata RESTA sul monitor piccolo, ma sparisce il suo
        pulsante dalla barra delle applicazioni (resta l'icona vicino all'orologio).
        Si fa trasformando la finestra in "finestra strumento", che Windows non mette nella barra.
        """
        import ctypes
        u = ctypes.windll.user32
        h = self._handle()
        if not h:
            return False
        GWL_EXSTYLE, WS_EX_TOOLWINDOW, WS_EX_APPWINDOW = -20, 0x80, 0x40000
        u.GetWindowLongPtrW.restype = ctypes.c_ssize_t
        u.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
        u.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
        stile = u.GetWindowLongPtrW(h, GWL_EXSTYLE)
        nuovo = (stile | WS_EX_TOOLWINDOW) & ~WS_EX_APPWINDOW if attivo else (stile & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
        if nuovo != stile:
            # la barra si aggiorna solo se la finestra viene nascosta e rimostrata (un attimo)
            u.ShowWindow(h, 0)                   # SW_HIDE
            u.SetWindowLongPtrW(h, GWL_EXSTYLE, nuovo)
            u.ShowWindow(h, 4)                   # SW_SHOWNOACTIVATE
        self._fuori_barra = bool(attivo)
        print("Pulsante nella barra delle applicazioni:", "nascosto (icona vicino all'orologio)" if attivo else "visibile")
        return True

    def mostra(self):
        """Clic sull'icona vicino all'orologio: porta la schermata in primo piano."""
        import ctypes
        h = self._handle()
        if h:
            if ctypes.windll.user32.IsIconic(h):
                ctypes.windll.user32.ShowWindow(h, 9)          # SW_RESTORE
            ctypes.windll.user32.ShowWindow(h, 4)              # SW_SHOWNOACTIVATE
            ctypes.windll.user32.SetForegroundWindow(h)
        return "ok"

    def imposta_ridotto(self, attivo):
        """Spunta "Riduci a icona": si applica subito e resta salvata per i prossimi avvii."""
        attivo = bool(attivo)
        scrivi_config("avvio", "ridotto_a_icona", "true" if attivo else "false")
        self._cfg.setdefault("avvio", {})["ridotto_a_icona"] = attivo
        self.fuori_dalla_barra(attivo)
        return attivo

    def apri_temi(self):
        os.startfile(str(BASE / "temi"))
        return "ok"

    def chiudi(self):
        print("Chiusura di Cube Control")

        def chiudi_tutto():
            if self._vassoio is not None:
                self._vassoio.ferma()
            if self._impostazioni is not None:
                self._impostazioni._chiudi_finestra()
            self._finestra.destroy()
        # le finestre vanno chiuse fuori da questa chiamata, altrimenti la pagina resta in attesa
        threading.Timer(0.2, chiudi_tutto).start()
        return "ok"
