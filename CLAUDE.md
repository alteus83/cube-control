# Regole di lavoro (valgono sempre)

- Rispondi **solo in italiano**.
- L'utente **non è un programmatore** ma un appassionato: non dare mai nulla per
  scontato, spiega i passaggi uno alla volta.
- **Prima di ogni attività** consiglia il modello e la profondità di ragionamento.
  **Non far partire nessuna modifica o sviluppo** finché l'utente non ha confermato
  modello e profondità.
- Modelli: usa sempre **Sonnet a profondità media**, al massimo **Opus**.
- Usa **un solo agente**, mai più di uno senza chiederlo.
- A fine aggiornamento di un qualsiasi file, se serve, dai **i comandi da eseguire**
  (per esempio quale `.bat` lanciare).
- Non dire mai all'utente che è stanco: è lui che decide quando finire.

# Il progetto: Cube Control

Prima si chiamava "GameDeck Display" (rinominato il 27/11/2026). Cartella sul PC:
`C:\Gamedeck\cube-control`. Codice su GitHub: `alteus83/cube-control`, ramo `main`
(la vecchia copia in `alteus83/alteus83` è stata cancellata).

## Versioni
- Versione in `versione.py` (ora **1.7.2**), mostrata solo nel menu del tasto destro
  accanto al nome. Il nome "Cube Control" compare sulla schermata **solo nel menu**.
- **A ogni rilascio (richiesta dell'utente, sempre):** aggiorna su GitHub la descrizione e
  le aggiunte: `README.md` (versione attuale, elenco funzioni, giochi), `LEGGIMI.md` (uso),
  `NOVITA.md` (sezione `## X.Y.Z`, diventa il testo della Release), `GUIDA_STREAMDECK.md`
  se cambia lo Stream Deck, e le note qui sotto. Poi aumenta la versione e carica
  l'etichetta git `vX.Y.Z`. Controlla che ogni file sia davvero cambiato prima del commit.
  GitHub Actions (`.github/workflows/rilascio.yml`) crea exe + installatore Inno Setup
  (`installer/CubeControl.iss`) e li pubblica in Releases con il file `.sha256`.
  Ogni push su `main` crea l'installatore solo come prova (artifact, niente pubblicazione).
  Stato dei lavori: `https://api.github.com/repos/alteus83/cube-control/actions/runs`.
- Installazione per l'utente: `CubeControl-Setup-X.Y.Z.exe` (Program Files, PawnIO via
  winget, avvio con Windows con `CubeControl.exe --imposta-avvio si|no`).
- Aggiornamenti (`aggiornamenti.py`): controlla l'ultima Release ogni 6 ore, verifica lo
  SHA-256, avvia il Setup con `/SILENT ... /AGGIORNAMENTO` e si chiude; il Setup aspetta
  il mutex `Local\CubeControl`, mantiene `config.toml` e temi, e riapre il programma.

Sostituisce AIDA64 sul monitor piccolo da 5" (Windows lo vede come **800x600**,
collegato sotto il monitor principale). Mostra i dati del PC e cambia schermata
quando parte un gioco. Lo Stream Deck MK2 si gestisce con gli **Smart Profiles**
del software ufficiale Elgato, non con il codice.

## PC dell'utente
- Windows 11, Intel Core i7-14700F, scheda madre Gigabyte Z790 D, 2 banchi RAM
  DDR5 Lexar (~32 GB), NVIDIA RTX 5070 (12 GB).
- Temperatura VRM: la scheda madre ha 6 sensori senza nome; si usa
  `vrm_sensore = 5` in `config.toml` (ipotesi, da verificare con AIDA64).
- La RTX 5070 non fornisce l'"hot spot": si mostra la temperatura memoria GPU.

## File principali
| File | A cosa serve |
|---|---|
| `main.py` | Avvio, finestra a schermo intero sul monitor piccolo, ciclo di aggiornamento |
| `sensori.py` | Lettura sensori con LibreHardwareMonitorLib (driver PawnIO), più dati finti per la demo |
| `fps.py` | FPS con PresentMon (scaricato in `librerie/`), ripiego su RTSS |
| `rtss.py` | Lettura FPS dalla memoria condivisa di RTSS |
| `giochi.py` | Riconosce il gioco (programma che disegna fotogrammi) e il suo nome |
| `temi.py`, `temi/` | Temi per gioco: legge il file `.toml` del gioco, converte l'immagine di sfondo |
| `ui/` | Grafica: `index.html`, `stile.css`, `app.js` (vista desktop stile AIDA64 + vista gioco) |
| `config.toml` | Impostazioni modificabili con il Blocco note |
| `*.bat` | `installa`, `avvia`, `prova_demo`, `prova_fps`, `elenco_sensori` |

## Stato delle fasi
1. **Fatta**: schermata base stile AIDA64 con grafici, senza AIDA64.
2. **Fatta**: riconoscimento del gioco e schermata gioco automatica.
3. **Fatta (da verificare con `prova_demo.bat`)**: temi per gioco in `temi/<exe>.toml`
   (colori, immagine di sfondo, quali dati mostrare). Letti da `temi.py` a ogni avvio
   di un gioco; modello in `temi/_modello.toml`, esempio `temi/eldenring.toml`.
4. Quasi fatta: `crea_exe.bat` (PyInstaller, `strumenti/crea_exe.py`) crea
   `dist/CubeControl/CubeControl.exe` (cartella, senza console, chiede l'amministratore);
   accanto all'exe: `config.toml`, `temi`, `ui`, `librerie`, `log.txt`. Percorsi in
   `percorsi.py`. Avvio automatico: `[avvio] automatico` in `config.toml`, gestito da
   `avvio_automatico.py` con un'attività "Cube Control" dell'Utilità di pianificazione
   (all'accesso, privilegi massimi, 15 s di ritardo). Un solo programma aperto alla volta (mutex).
   `avvia.bat` (pythonw, senza finestra) e `ferma.bat` restano per la versione Python.
   Icona: `icona.ico` disegnata da `strumenti/crea_icona.py` (sensore con onde, bianco su blu).
   Menu col tasto destro (`menu.py` = js_api di pywebview, menu in `ui/`): schermata
   automatica/solo desktop/anteprima gioco (non salvata), sposta su monitor (salva
   `numero_monitor`), avvio automatico (salva `[avvio] automatico`), avvia ridotto a icona
   (salva `[avvio] ridotto_a_icona`), riduci a icona, Impostazioni..., apri temi, chiudi.
   `menu.scrivi_config` cambia una riga di config.toml tenendo i commenti.
   Riduci a icona = la schermata RESTA visibile, sparisce solo il pulsante dalla barra
   (stile WS_EX_TOOLWINDOW, `menu.fuori_dalla_barra`), + icona nell'area di notifica
   (`vassoio.py`, pystray): clic = primo piano, tasto destro = Mostra/Impostazioni/Chiudi.
   Barre (`coloreBarra` in app.js, `data-tipo-barra`): utilizzo mai giallo/rosso;
   temperatura 20-100 °C con le soglie (CPU 80/92, GPU 78/87); RAM 85/95 %; VRAM 90/98 %.
   Scheda Controllo nelle Impostazioni (si apre da sola al primo avvio, `benvenuto_visto`).
   Prova temi: Impostazioni → Temi, clic = `provaTema()` in app.js per 15 s (etichetta con
   conto alla rovescia), poi torna al tema/schermata veri (`temaReale`).
   Finestra Impostazioni (`impostazioni.py` + `ui/impostazioni.*`): seconda finestra pywebview
   sul monitor più grande, schede Generale/Stream Deck/Giochi e FPS/Sensori e grafici/Temi.
   `CAMPI` elenca le chiavi gestite; salva solo i cambiati, applica subito quello che può,
   altrimenti propone "Riavvia ora" (nuovo processo con `--riavvio`, che aspetta il mutex).
   Stream Deck (`streamdeck.py`, `[streamdeck] coppia`): avvia StreamDeck.exe tramite
   explorer.exe (permessi normali), legge i profili ProfilesV3 in sola lettura, mostra gli
   abbinamenti gioco/profilo e scrive in log il profilo del gioco riconosciuto (le modifiche
   ai profili sono al punto 5, dalla 1.6.0).
   Fatto anche l'aggiornamento automatico da GitHub (vedi "Versioni").
   Crea profilo TOLTO nella 1.7.0 (l'utente scarica profili migliori da Internet): niente
   profili_streamdeck.py ne' [streamdeck] tasti nei temi. Profilo principale (desktop):
   [streamdeck] principale in config.toml, altrimenti il preferito di Elgato letto dal registro
   (HKCU\Software\Elgato Systems GmbH\StreamDeck\Devices: QVariant Qt, byte salvati come
   UTF-16LE con dentro testi UTF-16BE, chiave ESDProfilesPreferred; SOLA LETTURA).
   imposta_principale toglie AppIdentifier solo se e' un .exe ("*" di Elgato resta); il principale
   non si abbina ai giochi. Percorso del gioco per gli abbinamenti: profilo attuale ->
   giochi_visti.json -> installati.py (librerie Steam da libraryfolders.vdf + appmanifest, Epic da
   ProgramData\Epic\...\Manifests) -> finestra di scelta che accetta .exe/.lnk/.url (steam://, Epic).
   Temi: 24 giochi (15 aggiunti il 28/11/2026).
   Riconoscimento (fps.e_un_gioco, dalla 1.7.2): un programma nuovo e' un gioco solo se ha un tema
   o se e' in primo piano a tutto schermo (finestra = rettangolo del monitor); il gioco gia' scelto
   resta anche senza primo piano. Voce menu "Non e' un gioco" (menu.non_e_un_gioco): aggiunge
   l'exe a [fps] ignora, vale subito, azzera il riconoscimento.
   Chiusura: main.chiudi_tutto (chiude Impostazioni, icona, sensori, PresentMon con
   --terminate_existing_session, poi os._exit); PresentMon in un Job Windows con
   KILL_ON_JOB_CLOSE (fps._lega_a_cube_control): muore anche se Cube Control e' ucciso.
5. Fatta: `GUIDA_STREAMDECK.md`. Si abbina solo dove esiste un profilo. Profili letti
   da `%APPDATA%\Elgato\StreamDeck\ProfilesV3`: Star Citizen (abbinato), MW4 (da abbinare),
   Windows (abbinato per errore a Discord.exe).
   Dalla 1.6.0 (decisione dell'utente) Cube Control MODIFICA i profili Elgato: abbina/toglie
   (AppIdentifier nel manifest.json di ProfilesV3), elimina, ripristina. Sempre con il software
   Stream Deck chiuso (streamdeck._con_elgato_chiuso, poi riaperto) e copia di sicurezza in
   copie_streamdeck/ (eliminati = spostati li'). I profili creati arrivano SENZA abbinamento.
   Il "Default Profile" non si cancella.

## Decisioni già prese dall'utente
- Niente AIDA64, niente RTSS obbligatorio, **niente comandi touch**.
- Grafica della vista desktop **simile al pannello AIDA64** dell'utente.
- Giochi avviati da più launcher: il riconoscimento deve essere automatico.

## Come provare
- Grafica con dati finti: `prova_demo.bat` (8 secondi desktop, poi vista gioco).
- Programma vero: `avvia.bat` (chiede i permessi di amministratore).
- FPS: `prova_fps.bat` con un gioco aperto.
