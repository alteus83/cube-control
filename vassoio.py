"""
Icona di Cube Control nell'area di notifica (in basso a destra, vicino all'orologio).

Quando la schermata e' "ridotta a icona" sparisce dalla barra delle applicazioni e
resta solo questa icona:
  - clic sull'icona            -> la schermata ricompare
  - tasto destro sull'icona    -> Mostra schermata / Impostazioni... / Chiudi Cube Control
"""
from percorsi import BASE


class Vassoio:
    def __init__(self, api_menu):
        self._menu = api_menu
        self._icona = None

    def avvia(self):
        try:
            import pystray
            from PIL import Image
        except Exception as e:  # noqa: BLE001
            print("Icona nell'area di notifica non disponibile:", e)
            return
        immagine = Image.open(BASE / "ui" / "icona.png")
        voci = pystray.Menu(
            pystray.MenuItem("Mostra schermata", lambda: self._menu.mostra(), default=True),
            pystray.MenuItem("Impostazioni...", lambda: self._menu.apri_impostazioni()),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("Chiudi Cube Control", lambda: self._menu.chiudi()),
        )
        self._icona = pystray.Icon("CubeControl", immagine, "Cube Control", menu=voci)
        self._icona.run_detached()

    def avviso(self, titolo, testo):
        """Fumetto di Windows vicino all'orologio."""
        if self._icona is None:
            return
        try:
            self._icona.notify(testo, titolo)
        except Exception as e:  # noqa: BLE001
            print("Avviso non mostrato:", e)

    def ferma(self):
        if self._icona is not None:
            try:
                self._icona.stop()
            except Exception:  # noqa: BLE001
                pass
            self._icona = None
