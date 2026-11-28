"""
Finestra "Impostazioni" (si apre dal menu del tasto destro, sul monitor grande).

La pagina e' ui/impostazioni.html; chiama questi metodi con window.pywebview.api.<nome>(...).
Le impostazioni restano in config.toml: il pannello cambia solo le righe modificate,
cosi' i commenti del file restano (e il file si puo' ancora aprire con il Blocco note).
"""
import json
import os
import subprocess
import sys
import threading
import tomllib
from pathlib import Path

from menu import FILE_CONFIG, scrivi_config
from percorsi import BASE

# (sezione, chiave, tipo, predefinito, serve_riavvio)
CAMPI = [
    ("schermo", "numero_monitor", "int", 0, False),
    ("schermo", "sempre_in_primo_piano", "bool", False, False),
    ("avvio", "automatico", "bool", False, False),
    ("avvio", "ridotto_a_icona", "bool", False, False),
    ("streamdeck", "coppia", "bool", False, False),
    ("aggiornamenti", "controlla", "bool", True, False),
    ("aggiornamento", "secondi", "float", 1.0, False),
    ("giochi", "secondi_per_entrare", "int", 3, True),
    ("giochi", "secondi_per_uscire", "int", 8, True),
    ("fps", "metodo", "str", "auto", True),
    ("fps", "programma", "str", "", True),
    ("fps", "ignora", "lista", [], True),
    ("sensori", "vrm_sensore", "int", 5, True),
    ("soglie", "cpu_calda", "int", 80, False),
    ("soglie", "cpu_critica", "int", 92, False),
    ("soglie", "gpu_calda", "int", 78, False),
    ("soglie", "gpu_critica", "int", 87, False),
    ("grafici", "secondi_storico", "int", 120, False),
    ("grafici", "fps_massimo", "int", 200, False),
]


def _pawnio_installato():
    """Il driver PawnIO e' installato se Windows lo conosce come servizio."""
    if sys.platform != "win32":
        return True
    import winreg
    try:
        winreg.CloseKey(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\PawnIO"))
        return True
    except OSError:
        return False


def _in_toml(tipo, valore):
    if tipo == "bool":
        return "true" if valore else "false"
    if tipo == "int":
        return str(int(valore))
    if tipo == "float":
        v = float(valore)
        return str(int(v)) if v.is_integer() else str(v)
    if tipo == "lista":
        return json.dumps([str(x) for x in valore], ensure_ascii=False)
    return json.dumps(str(valore), ensure_ascii=False)


def _converti(tipo, valore):
    if tipo == "bool":
        return bool(valore)
    if tipo == "int":
        return int(float(valore))
    if tipo == "float":
        return float(valore)
    if tipo == "lista":
        if isinstance(valore, str):
            valore = valore.splitlines()
        return [x.strip() for x in valore if str(x).strip()]
    return str(valore).strip()


class ApiImpostazioni:
    def __init__(self, cfg, api_menu, demo=False):
        self._cfg = cfg                 # lo stesso dizionario usato dal resto del programma
        self._menu = api_menu
        self._demo = demo
        self._finestra = None
        self._scheda_iniziale = None

    # ---------- finestra
    def _apri(self, scheda=None):
        """Apre la finestra sul monitor piu' grande (o la riporta davanti se e' gia' aperta)."""
        import webview
        self._scheda_iniziale = scheda
        if self._finestra is not None:
            try:
                self._finestra.restore()
                self._finestra.show()
                if scheda:
                    self._finestra.evaluate_js(f"apriScheda({json.dumps(scheda)})")
                return
            except Exception:  # noqa: BLE001 - era stata chiusa
                self._finestra = None
        schermi = list(webview.screens)
        grande = max(schermi, key=lambda s: s.width * s.height) if schermi else None
        w, h = 820, 680
        opzioni = {}
        if grande is not None:
            opzioni = {"x": grande.x + max(0, (grande.width - w) // 2),
                       "y": grande.y + max(0, (grande.height - h) // 2)}
        self._finestra = webview.create_window(
            "Cube Control - Impostazioni", str(BASE / "ui" / "impostazioni.html"),
            js_api=self, width=w, height=h, min_size=(700, 560), background_color="#0a1028", **opzioni)
        self._finestra.events.closed += self._chiusa

    def _chiusa(self):
        self._finestra = None

    def _chiudi_finestra(self):
        if self._finestra is not None:
            f, self._finestra = self._finestra, None
            try:
                f.destroy()
            except Exception:  # noqa: BLE001
                pass

    # ---------- letture
    def carica(self):
        import webview
        from avvio_automatico import esiste
        from temi import elenco_temi
        from versione import NOME, VERSIONE
        import streamdeck
        try:
            with open(FILE_CONFIG, "rb") as f:
                file_cfg = tomllib.load(f)
        except Exception as e:  # noqa: BLE001
            return {"errore": f"config.toml non si legge: {e}"}
        valori = {}
        for sez, chiave, tipo, predef, _ in CAMPI:
            valori[f"{sez}.{chiave}"] = file_cfg.get(sez, {}).get(chiave, predef)
        valori["avvio.automatico"] = esiste() if sys.platform == "win32" else valori["avvio.automatico"]
        return {
            "nome": NOME, "versione": VERSIONE,
            "valori": valori,
            "monitor": [{"n": i, "testo": f"Monitor {i} - {s.width}x{s.height}"}
                        for i, s in enumerate(webview.screens, 1)],
            "temi": elenco_temi(),
            "streamdeck": self.stato_streamdeck(),
            "scheda": self._scheda_iniziale,
        }

    def controllo(self):
        """Elenco dei controlli per la scheda "Controllo": [{nome, ok, testo, azione}]."""
        import ctypes
        import webview
        import streamdeck
        from fps import trova_presentmon
        voci = []
        admin = bool(ctypes.windll.shell32.IsUserAnAdmin()) if sys.platform == "win32" else True
        voci.append({"nome": "Permessi di amministratore", "ok": admin,
                     "testo": "Cube Control e' avviato come amministratore" if admin
                     else "Serve per le temperature: avvia CubeControl.exe (chiede i permessi da solo)"})
        pawnio = _pawnio_installato()
        voci.append({"nome": "Driver PawnIO (temperature)", "ok": pawnio,
                     "testo": "Installato" if pawnio else "Non installato: senza non si leggono le temperature della CPU",
                     "azione": None if pawnio else "pawnio"})
        sensori = self._menu._sensori_ok
        voci.append({"nome": "Lettura delle temperature", "ok": sensori is not False,
                     "testo": "In attesa dei primi dati..." if sensori is None else
                     ("Funziona" if sensori else "Non funziona: controlla PawnIO e i permessi, poi riavvia il PC")})
        pm = trova_presentmon()
        voci.append({"nome": "PresentMon (FPS)", "ok": pm is not None,
                     "testo": "Trovato" if pm else "Manca: gli FPS si leggeranno solo con RTSS acceso"})
        piccolo = any((s.width, s.height) == (800, 600) for s in webview.screens)
        voci.append({"nome": "Monitor piccolo 800x600", "ok": piccolo,
                     "testo": "Trovato" if piccolo else "Non trovato: scegli il monitor giusto in Generale"})
        sd_inst = streamdeck.percorso_exe() is not None
        if sd_inst:
            prof = [p for p in streamdeck.profili() if p["nome"] != "Default Profile"]
            pid = self._principale(prof)
            p = next((x for x in prof if x["id"] == pid), None)
            if p is None:
                ok, testo = False, "Nessun profilo principale: sceglilo in Impostazioni → Stream Deck"
            elif p["exe"]:
                ok, testo = False, f'"{p["nome"]}" è abbinato a {p["exe"]}: toglilo con "Imposta come principale" (scheda Stream Deck)'
            elif pid not in streamdeck.preferiti_elgato():
                ok, testo = False, f'Selezionalo una volta nel software Stream Deck: ora Elgato preferisce un altro profilo'
            else:
                ok, testo = True, f'"{p["nome"]}", senza abbinamenti: è quello del desktop'
            voci.append({"nome": "Profilo Stream Deck principale", "ok": ok, "testo": testo, "facoltativo": True})
        voci.append({"nome": "Software Stream Deck", "ok": sd_inst,
                     "testo": ("Installato" + (", aperto" if streamdeck.in_esecuzione() else ", chiuso")) if sd_inst
                     else "Non installato (serve solo se usi lo Stream Deck)", "facoltativo": True})
        return voci

    def installa_pawnio(self):
        """Installa il driver PawnIO con winget (il gestore di programmi di Windows)."""
        try:
            r = subprocess.run(["winget", "install", "--id", "namazso.PawnIO", "-e", "--silent",
                                "--accept-package-agreements", "--accept-source-agreements"],
                               capture_output=True, text=True, timeout=600, creationflags=0x08000000)
        except FileNotFoundError:
            return "winget non trovato: scarica PawnIO dal sito https://pawnio.eu e installalo"
        except subprocess.TimeoutExpired:
            return "L'installazione ci mette troppo: riprova piu' tardi"
        if _pawnio_installato():
            return "PawnIO installato. Riavvia il PC per leggere le temperature."
        return "Installazione non riuscita: scarica PawnIO dal sito https://pawnio.eu"

    # ---------- aggiornamenti
    def stato_aggiornamenti(self):
        agg = self._menu._aggiornamenti
        return dict(agg.stato) if agg else None

    def controlla_aggiornamenti(self):
        agg = self._menu._aggiornamenti
        return agg.controlla() if agg else None

    def installa_aggiornamento(self):
        return self._menu.installa_aggiornamento()

    def _principale(self, profili=None):
        """Il profilo principale (desktop): quello scelto in Cube Control, altrimenti il preferito di Elgato."""
        import streamdeck
        profili = profili if profili is not None else [p for p in streamdeck.profili() if p["nome"] != "Default Profile"]
        ids = {p["id"] for p in profili}
        scelto = str(self._cfg.get("streamdeck", {}).get("principale", "") or "")
        if scelto in ids:
            return scelto
        preferiti = streamdeck.preferiti_elgato() & ids
        return next(iter(preferiti), None)

    def stato_streamdeck(self):
        import streamdeck
        ab = streamdeck.abbinamenti()
        principale = self._principale(ab["profili"])
        p = next((x for x in ab["profili"] if x["id"] == principale), None)
        return {
            "installato": streamdeck.percorso_exe() is not None,
            "aperto": streamdeck.in_esecuzione(),
            "abbinamenti": ab,
            "eliminati": streamdeck.profili_eliminati(),
            "principale": {"id": principale, "nome": p["nome"] if p else None, "abbinato_a": p["exe"] if p else None,
                           "preferito_elgato": bool(p and p["id"] in streamdeck.preferiti_elgato())},
        }

    def imposta_principale(self, profilo_id):
        """Rende un profilo il principale del desktop: niente abbinamenti a programmi."""
        import streamdeck
        p = next((x for x in streamdeck.profili() if x["id"] == profilo_id), None)
        if not p:
            return {"ok": False, "messaggio": "Profilo non trovato"}
        try:
            cambiato = streamdeck.imposta_principale(profilo_id)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "messaggio": f"Modifica non riuscita: {e}"}
        scrivi_config("streamdeck", "principale", json.dumps(profilo_id))
        self._cfg.setdefault("streamdeck", {})["principale"] = profilo_id
        testo = f'"{p["nome"]}" è il profilo principale del desktop'
        if cambiato:
            testo += f" (tolto l'abbinamento a {p['exe']})"
        if profilo_id not in streamdeck.preferiti_elgato():
            testo += (". Ultimo passo: nel software Stream Deck selezionalo una volta dall'elenco dei profili, "
                      "così Elgato torna sempre a lui quando chiudi un gioco.")
        print("Stream Deck:", testo)
        return {"ok": True, "messaggio": testo}

    def _scegli_exe(self, gioco, suggeriti):
        """Finestra per scegliere il file .exe del gioco (quando Cube Control non l'ha ancora visto)."""
        import webview
        tipo = getattr(getattr(webview, "FileDialog", None), "OPEN", None) or webview.OPEN_DIALOG
        scelta = self._finestra.create_file_dialog(
            tipo, allow_multiple=False,
            file_types=("Giochi e collegamenti del desktop (*.exe;*.lnk;*.url)", "Tutti i file (*.*)"))
        if not scelta:
            return None
        scelta = scelta[0] if isinstance(scelta, (list, tuple)) else scelta
        # anche i collegamenti del desktop (Steam, Epic, .lnk): risalgo al vero .exe del gioco
        from installati import da_collegamento
        return da_collegamento(scelta, suggeriti) or ""

    def applica_abbinamenti(self, scelte):
        """scelte = [{"file": tema, "profilo_id": id o null}] -> modifica i profili Elgato (con copia di sicurezza)."""
        import tomllib
        import streamdeck
        profili = {p["id"]: p for p in streamdeck.profili()}
        da_fare = []
        for s in scelte:
            tema = BASE / "temi" / str(s["file"])
            try:
                dati = tomllib.loads(tema.read_text(encoding="utf-8"))
            except Exception:  # noqa: BLE001
                continue
            altri = dati.get("exe", [])
            exe = [str(x).lower() for x in ([altri] if isinstance(altri, str) else altri)] + [tema.stem.lower() + ".exe"]
            nome = str(dati.get("nome") or tema.stem)
            pid = s.get("profilo_id") or None
            if pid and pid == self._principale():
                return {"ok": False, "messaggio": f"Il profilo principale del desktop non si abbina a un gioco ({nome}): "
                        "scegline un altro, oppure cambia prima il profilo principale"}
            percorso = None
            if pid:
                attuale = profili.get(pid, {}).get("percorso_app") or ""
                if Path(attuale).name.lower() in exe:
                    percorso = attuale                   # il profilo e' gia' abbinato a questo gioco
                if not percorso:
                    percorso = streamdeck.percorso_visto(exe)
                if not percorso:                     # cerco tra i giochi installati con Steam ed Epic
                    from installati import trova_exe
                    percorso = trova_exe(exe, nome)
                if not percorso:
                    percorso = self._scegli_exe(nome, exe)
                    if percorso == "":
                        return {"ok": False, "messaggio": f"Non riesco a trovare il gioco {nome} da quel file: "
                                "scegli il .exe nella cartella del gioco (per Steam: ...\\steamapps\\common\\...)"}
                if not percorso:
                    return {"ok": False, "messaggio": f"Abbinamento di {nome} annullato: non hai scelto il file del gioco"}
                streamdeck.ricorda_gioco(Path(percorso).name, percorso)
                exe.append(Path(percorso).name.lower())
            da_fare.append({"exe_gioco": exe, "profilo": pid, "percorso": percorso})
        if not da_fare:
            return {"ok": True, "messaggio": "Nessun cambiamento"}
        try:
            cambiati = streamdeck.applica_abbinamenti(da_fare)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "messaggio": f"Modifica non riuscita: {e}"}
        print("Profili Stream Deck modificati:", ", ".join(cambiati) or "nessuno")
        return {"ok": True, "messaggio": "Abbinamenti salvati" + (f" ({', '.join(cambiati)})" if cambiati else "")
                + ". Il software Stream Deck e' stato riaperto."}

    def togli_abbinamento(self, profilo_id):
        """Toglie l'abbinamento di un profilo (per esempio "Windows" abbinato per errore a Discord)."""
        import streamdeck
        p = next((x for x in streamdeck.profili() if x["id"] == profilo_id), None)
        if not p or not p["exe"]:
            return {"ok": False, "messaggio": "Il profilo non è abbinato a nessun programma"}
        try:
            streamdeck.applica_abbinamenti([{"exe_gioco": [p["exe"]], "profilo": None, "percorso": None}])
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "messaggio": f"Modifica non riuscita: {e}"}
        return {"ok": True, "messaggio": f'Tolto l\'abbinamento di "{p["nome"]}" a {p["exe"]}'}

    def elimina_profilo(self, profilo_id):
        import streamdeck
        try:
            cartella = streamdeck.elimina_profilo(profilo_id)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "messaggio": f"Profilo non eliminato: {e}"}
        print("Profilo Stream Deck eliminato, copia in:", cartella)
        return {"ok": True, "messaggio": "Profilo eliminato. Se ti serve ancora, lo ritrovi in \"Profili eliminati\"."}

    def ripristina_profilo(self, id_copia):
        import streamdeck
        try:
            streamdeck.ripristina_profilo(id_copia)
        except Exception as e:  # noqa: BLE001
            return {"ok": False, "messaggio": f"Profilo non ripristinato: {e}"}
        return {"ok": True, "messaggio": "Profilo ripristinato nel software Stream Deck"}


    def salva(self, nuovi):
        """nuovi = {"sezione.chiave": valore}. Restituisce cosa e' cambiato e se serve riavviare."""
        cambiati, riavvio = [], False
        for sez, chiave, tipo, predef, serve_riavvio in CAMPI:
            k = f"{sez}.{chiave}"
            if k not in nuovi:
                continue
            try:
                valore = _converti(tipo, nuovi[k])
            except (TypeError, ValueError):
                return {"ok": False, "messaggio": f"Valore non valido per {k}"}
            attuale = self._cfg.get(sez, {}).get(chiave, predef)
            if k == "avvio.automatico" and sys.platform == "win32":
                from avvio_automatico import esiste
                attuale = esiste()               # conta cosa c'e' davvero in Windows
            if attuale == valore:
                continue
            scrivi_config(sez, chiave, _in_toml(tipo, valore))
            self._cfg.setdefault(sez, {})[chiave] = valore
            cambiati.append(k)
            riavvio = riavvio or serve_riavvio
        self._applica(cambiati)
        return {"ok": True, "cambiati": cambiati, "riavvio": riavvio}

    def _applica(self, cambiati):
        """Applica subito quello che si puo' applicare senza riavviare."""
        fin = self._menu._finestra
        if "schermo.numero_monitor" in cambiati and self._cfg["schermo"]["numero_monitor"] > 0:
            self._menu.sposta_monitor(self._cfg["schermo"]["numero_monitor"])
        if "avvio.ridotto_a_icona" in cambiati:
            self._menu.fuori_dalla_barra(bool(self._cfg["avvio"]["ridotto_a_icona"]))
        if "schermo.sempre_in_primo_piano" in cambiati and fin is not None:
            fin.on_top = bool(self._cfg["schermo"]["sempre_in_primo_piano"])
        if "avvio.automatico" in cambiati:
            from avvio_automatico import sincronizza
            sincronizza(self._cfg)
        if "streamdeck.coppia" in cambiati and self._cfg["streamdeck"]["coppia"]:
            import streamdeck
            print(streamdeck.avvia_se_serve())
        if any(k.startswith(("soglie.", "grafici.")) for k in cambiati) and fin is not None:
            imp = {"soglie": self._cfg.get("soglie", {}), "grafici": self._cfg.get("grafici", {})}
            fin.evaluate_js(f"impostazioni({json.dumps(imp)})")

    # ---------- azioni
    def avvia_streamdeck(self):
        import streamdeck
        return streamdeck.avvia_se_serve()

    def apri_temi(self):
        os.startfile(str(BASE / "temi"))
        return "ok"

    def prova_tema(self, nome_file, secondi=15):
        """Mostra il tema sulla schermata piccola per qualche secondo, poi torna a quello vero."""
        from temi import carica_tema_dal_nome
        tema, avvisi = carica_tema_dal_nome(nome_file)
        if tema is None:
            return "; ".join(avvisi) or "tema non valido"
        fin = self._menu._finestra
        if fin is None:
            return "schermata non disponibile"
        nome = tema["nome"] or nome_file.removesuffix(".toml")
        fin.evaluate_js(f"provaTema({json.dumps(tema)}, {json.dumps(nome)}, {int(secondi)})")
        print(f"Prova del tema {nome_file} per {secondi} secondi")
        return "ok"

    def apri_tema(self, nome_file):
        f = (BASE / "temi" / str(nome_file)).resolve()
        if f.parent != (BASE / "temi").resolve() or not f.is_file():
            return "non trovato"
        blocco_note = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "notepad.exe")
        subprocess.Popen([blocco_note, str(f)])
        return "ok"

    def apri_file(self):
        blocco_note = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "notepad.exe")
        subprocess.Popen([blocco_note, str(FILE_CONFIG)])
        return "ok"

    def chiudi(self):
        threading.Timer(0.1, self._chiudi_finestra).start()
        return "ok"

    def riavvia(self):
        """Avvia una nuova copia di Cube Control e chiude questa."""
        if getattr(sys, "frozen", False):
            comando = [sys.executable, "--riavvio"]
        else:
            py = sys.executable
            pythonw = os.path.join(os.path.dirname(py), "pythonw.exe")
            comando = [pythonw if os.path.isfile(pythonw) else py, str(BASE / "main.py"), "--riavvio"]
        if self._demo:
            comando.append("--demo")
        print("Riavvio di Cube Control...")
        subprocess.Popen(comando, cwd=str(BASE))
        self._menu.chiudi()
        return "ok"
