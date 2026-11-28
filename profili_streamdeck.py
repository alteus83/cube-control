"""
Crea profili Stream Deck (file .streamDeckProfile) per i giochi che hanno un tema.

- I tasti del profilo si scrivono nel file del tema, sezione [streamdeck]:
      tasti = [["MAPPA", "M"], ["INVENTARIO", "I"], ["SALVA", "F5"], ...]
  (al massimo 10: riempiono le prime due file dello Stream Deck MK.2, 5 tasti per fila)
- La terza fila e' uguale per tutti i giochi: Menu, Screenshot, Ultima clip, Registra,
  Overlay NVIDIA (scorciatoie predefinite della NVIDIA App).
- Ogni tasto ha un'immagine con il colore del gioco, il nome e la scorciatoia.
- Se si conosce il percorso del .exe del gioco, il profilo e' gia' abbinato al gioco.

Il file si apre con il software Elgato, che lo importa (doppio clic). Cube Control non
scrive mai direttamente nelle cartelle di Elgato.
"""
import io
import json
import os
import re
import uuid
import zipfile
from pathlib import Path

MODELLO = "20GBA9901"            # Stream Deck MK.2 (come i profili gia' presenti sul PC)
COLONNE, RIGHE = 5, 3

# nome del tasto -> (codice Windows "VK", codice di scansione, codice Qt)
_SPECIALI = {
    "ESC": (0x1B, 1, 0x01000000), "TAB": (0x09, 15, 0x01000001), "BACKSPACE": (0x08, 14, 0x01000003),
    "INVIO": (0x0D, 28, 0x01000004), "ENTER": (0x0D, 28, 0x01000004), "SPAZIO": (0x20, 57, 0x20),
    "INS": (0x2D, 0x52, 0x01000006), "CANC": (0x2E, 0x53, 0x01000007), "PAUSA": (0x13, 0x45, 0x01000008),
    "STAMP": (0x2C, 0x37, 0x01000009), "HOME": (0x24, 0x47, 0x01000010), "FINE": (0x23, 0x4F, 0x01000011),
    "SINISTRA": (0x25, 0x4B, 0x01000012), "SU": (0x26, 0x48, 0x01000013), "DESTRA": (0x27, 0x4D, 0x01000014),
    "GIU": (0x28, 0x50, 0x01000015), "PAGSU": (0x21, 0x49, 0x01000016), "PAGGIU": (0x22, 0x51, 0x01000017),
    "BLOCMAIUSC": (0x14, 58, 0x01000024),
    ".": (0xBE, 52, 0x2E), ",": (0xBC, 51, 0x2C), "/": (0xBF, 53, 0x2F), "-": (0xBD, 12, 0x2D),
}
_SCAN_LETTERE = dict(zip("QWERTYUIOP", range(16, 26)))
_SCAN_LETTERE.update(zip("ASDFGHJKL", range(30, 39)))
_SCAN_LETTERE.update(zip("ZXCVBNM", range(44, 51)))
_SCAN_CIFRE = {**{str(n): n + 1 for n in range(1, 10)}, "0": 11}
_SCAN_F = {1: 59, 2: 60, 3: 61, 4: 62, 5: 63, 6: 64, 7: 65, 8: 66, 9: 67, 10: 68, 11: 87, 12: 88}
_MODIFICATORI = {"MAIUSC": 1, "SHIFT": 1, "CTRL": 2, "ALT": 4}

# terza fila, uguale per tutti
FILA_COMUNE = [["MENU", "Esc"], ["SCREENSHOT", "Alt+F1"], ["ULTIMA CLIP", "Alt+F10"],
               ["REGISTRA", "Alt+F9"], ["OVERLAY", "Alt+Z"]]


def _tasto(nome):
    """'M' / 'F5' / 'Spazio' -> (vk, scan, qt). Errore se sconosciuto."""
    n = nome.strip().upper()
    if n in _SPECIALI:
        return _SPECIALI[n]
    if len(n) == 1 and n in _SCAN_LETTERE:
        return ord(n), _SCAN_LETTERE[n], ord(n)
    if n in _SCAN_CIFRE:
        return ord(n), _SCAN_CIFRE[n], ord(n)
    m = re.fullmatch(r"F(\d{1,2})", n)
    if m and 1 <= int(m.group(1)) <= 12:
        f = int(m.group(1))
        return 0x6F + f, _SCAN_F[f], 0x01000030 + f - 1
    raise ValueError(f'tasto "{nome}" non riconosciuto')


def scorciatoia(testo):
    """'Ctrl+Alt+F5' -> dizionario "Hotkey" nel formato di Elgato."""
    parti = [p for p in re.split(r"\s*\+\s*", testo.strip()) if p]
    mod = 0
    for p in parti[:-1]:
        if p.upper() not in _MODIFICATORI:
            raise ValueError(f'modificatore "{p}" non riconosciuto (usa Ctrl, Alt, Maiusc)')
        mod |= _MODIFICATORI[p.upper()]
    vk, scan, qt = _tasto(parti[-1])
    return {"KeyCmd": False, "KeyCtrl": bool(mod & 2), "KeyModifiers": mod, "KeyOption": bool(mod & 4),
            "KeyShift": bool(mod & 1), "NativeCode": scan, "QTKeyCode": qt, "VKeyCode": vk}


_VUOTO = {"KeyCmd": False, "KeyCtrl": False, "KeyModifiers": 0, "KeyOption": False, "KeyShift": False,
          "NativeCode": 146, "QTKeyCode": 33554431, "VKeyCode": -1}


def _font(dimensione):
    from PIL import ImageFont
    cartella = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
    for nome in ("segoeuib.ttf", "arialbd.ttf", "seguisb.ttf"):
        if (cartella / nome).is_file():
            return ImageFont.truetype(str(cartella / nome), dimensione)
    return ImageFont.load_default()


def _icona(testo, sotto, colore, comune=False):
    """Immagine 144x144 del tasto: fondo scuro con il colore del gioco, nome grande, tasto piccolo."""
    from PIL import Image, ImageDraw
    c = tuple(int(colore[i:i + 2], 16) for i in (1, 3, 5))
    img = Image.new("RGB", (144, 144), (10, 12, 22))
    d = ImageDraw.Draw(img)
    for y in range(144):                                         # sfumatura dal colore del gioco al nero
        t = y / 143
        k = 0.55 * (1 - t) + 0.12 * t if not comune else 0.22 * (1 - t) + 0.06 * t
        d.line([(0, y), (143, y)], fill=tuple(int(v * k + 10 * (1 - k)) for v in c))
    d.rounded_rectangle([3, 3, 140, 140], radius=18, outline=c, width=4)
    parole = testo.split()
    righe, riga = [], ""
    for p in parole:                                             # al massimo ~10 caratteri per riga
        prova = (riga + " " + p).strip()
        if len(prova) <= 10 or not riga:
            riga = prova
        else:
            righe.append(riga)
            riga = p
    righe.append(riga)
    for dim in (30, 27, 24, 21, 19, 17, 15):            # la piu' grande che entra nel tasto
        f = _font(dim)
        if max(d.textbbox((0, 0), r, font=f)[2] for r in righe) <= 124:
            break
    alt = sum(d.textbbox((0, 0), r, font=f)[3] + 4 for r in righe)
    y = 62 - alt // 2
    for r in righe:
        b = d.textbbox((0, 0), r, font=f)
        d.text(((144 - (b[2] - b[0])) / 2, y), r, font=f, fill=(255, 255, 255))
        y += b[3] + 4
    fp = _font(19)
    b = d.textbbox((0, 0), sotto, font=fp)
    d.text(((144 - (b[2] - b[0])) / 2, 112), sotto, font=fp, fill=c if not comune else (200, 205, 220))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def crea_profilo(nome_gioco, tasti, colore="#2db4ff", percorso_exe=None):
    """Restituisce i byte del file .streamDeckProfile."""
    tasti = [t for t in (tasti or []) if isinstance(t, (list, tuple)) and len(t) == 2][:10]
    colore = colore if isinstance(colore, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", colore) else "#2db4ff"
    cartella = f"{str(uuid.uuid4()).upper()}.sdProfile"
    azioni, immagini = {}, {}
    posti = [(c, r) for r in range(2) for c in range(COLONNE)]
    elenco = list(zip(posti, tasti)) + [((c, 2), t) for c, t in enumerate(FILA_COMUNE)]
    for (col, riga), (titolo, comb) in elenco:
        hotkey = scorciatoia(comb)
        pos = f"{col},{riga}"
        azioni[pos] = {
            "Name": "Hotkey", "UUID": "com.elgato.streamdeck.system.hotkey",
            "Settings": {"Coalesce": True, "Hotkeys": [hotkey, dict(_VUOTO), dict(_VUOTO), dict(_VUOTO)]},
            "State": 0,
            "States": [{"FFamily": "Arial", "FSize": "12", "FStyle": "Bold", "FUnderline": "off",
                        "Image": "state0.png", "Title": str(titolo).upper(), "TitleAlignment": "bottom",
                        "TitleColor": "#ffffff", "TitleShow": "hide"}],
        }
        immagini[pos] = _icona(str(titolo).upper(), comb, colore, comune=riga == 2)
    manifest = {"Actions": azioni, "DeviceModel": MODELLO, "DeviceUUID": "",
                "Name": f"{nome_gioco} (Cube Control)", "Version": "1.0"}
    if percorso_exe:
        manifest["AppIdentifier"] = str(percorso_exe)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{cartella}/manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        for pos, png in immagini.items():
            z.writestr(f"{cartella}/{pos}/CustomImages/state0.png", png)
    return buf.getvalue()


def controlla_tasti(tasti):
    """Elenco di errori nei tasti scritti nel tema (vuoto se va tutto bene)."""
    errori = []
    for t in tasti or []:
        try:
            scorciatoia(t[1])
        except Exception as e:  # noqa: BLE001
            errori.append(f"{t}: {e}")
    return errori
