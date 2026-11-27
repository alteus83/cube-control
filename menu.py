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
        self._nascosta = False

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
            "demo": self._demo,
        }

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

    def riduci_a_icona(self):
        """Nasconde la schermata: sparisce dalla barra delle applicazioni e resta l'icona vicino all'orologio."""
        self._finestra.hide()
        self._nascosta = True
        print("Schermata ridotta a icona (area di notifica)")
        return "ok"

    def mostra(self):
        """Fa ricomparire la schermata (clic sull'icona nell'area di notifica)."""
        self._finestra.show()
        self._nascosta = False
        return "ok"

    def imposta_ridotto(self, attivo):
        attivo = bool(attivo)
        scrivi_config("avvio", "ridotto_a_icona", "true" if attivo else "false")
        self._cfg.setdefault("avvio", {})["ridotto_a_icona"] = attivo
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
