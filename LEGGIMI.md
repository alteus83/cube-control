# Cube Control

Programma che sostituisce AIDA64 sul monitor piccolo da 5" (800x600). La schermata
"desktop" è simile al pannello AIDA64: in alto CPU e GPU (clock, tensione, temperature),
sotto i grafici di utilizzo, temperatura, FPS e le memorie RAM e VRAM.

Quando parte un gioco la schermata cambia da sola: nome del gioco, tempo di gioco, FPS
grandi con minimo, media e massimo, CPU, GPU, RAM e VRAM, con il **tema** del gioco.
Il gioco si riconosce da solo, con qualsiasi launcher: è uno dei giochi con un tema, oppure un
programma che disegna fotogrammi a tutto schermo e in primo piano. Launcher (Steam, RSI Launcher,
Epic...) e programmi normali (telemetrie, app NVIDIA, terminale...) vengono ignorati.

---

## Installazione (la prima volta)

1. Apri la pagina **https://github.com/alteus83/cube-control/releases**.
2. Nell'ultima versione, scarica **`CubeControl-Setup-X.Y.Z.exe`** e aprilo.
3. Segui la procedura guidata. Ti chiede:
   - dove installarlo (va bene quello proposto);
   - **Avvia Cube Control insieme a Windows** (consigliato);
   - **Installa il driver PawnIO**, se manca: serve per leggere le temperature della CPU;
   - se creare un'icona sul desktop.
4. Alla fine lascia la spunta **Avvia Cube Control**.
5. Se è stato installato PawnIO, **riavvia il PC**.

Al primo avvio si apre da sola la finestra **Controllo**: ogni voce ha una ✓ se è a
posto, oppure una ✗ con scritto cosa fare.

Prima di usarlo chiudi AIDA64 (o almeno il suo SensorPanel), altrimenti i due programmi
si sovrappongono sul monitor piccolo.

## Aggiornamenti

Cube Control controlla da solo su GitHub se c'è una versione nuova (all'avvio e ogni
6 ore). Quando c'è, nel menu col tasto destro compare **⬆ Aggiorna alla versione X**:
un clic e si aggiorna da solo, si chiude e si riapre. **Impostazioni e temi restano.**
Le novità di ogni versione sono in `NOVITA.md`.

---

## Uso

**Menu col tasto destro** sulla schermata piccola:
- **Schermata:** automatica, solo desktop, anteprima gioco;
- **Sposta su:** sceglie il monitor;
- **Avvio automatico con Windows**;
- **Riduci a icona (niente barra):** la schermata resta sul monitor piccolo, ma sparisce il
  pulsante dalla barra delle applicazioni; resta l'icona di Cube Control **vicino
  all'orologio** (se non la vedi è sotto la freccina ^). Clic sull'icona = la schermata
  torna in primo piano; tasto destro = Mostra schermata / Impostazioni... / Chiudi;
- **Impostazioni...**, **Apri cartella temi**, **Chiudi Cube Control**.

**Impostazioni** (tasto destro → Impostazioni...): una finestra sul monitor grande con le
schede Controllo, Generale, Stream Deck, Giochi e FPS, Sensori e grafici, Temi. Cambia
quello che vuoi e premi **Salva**: quasi tutto vale subito, altrimenti compare
**Riavvia ora**. Tutto resta nel file `config.toml` ("Apri file avanzato").

**Colori delle barre e delle temperature**
- Le barre di **utilizzo** CPU e GPU non diventano mai gialle o rosse: un uso alto è
  normale (in gioco la GPU al 99% vuol dire che lavora al massimo, ed è giusto).
- **Temperature:** gialle oltre la soglia "calda", rosse oltre la "critica". Valori
  preimpostati: CPU 80° / 92°, GPU 78° / 87° (si cambiano in Sensori e grafici). La barra
  "CPU Temp" va da 20 a 100 gradi.
- **RAM:** gialla dall'85%, rossa dal 95% (il PC inizia a rallentare).
- **VRAM:** gialla dal 90%, rossa dal 98% (i giochi la riempiono apposta).

## Temi per ogni gioco

Ogni gioco può avere il suo tema nella cartella `temi`: colori, immagine di sfondo e
quali dati mostrare.
- In **Impostazioni → Temi** un clic su un tema lo **prova per 15 secondi** sulla
  schermata piccola; **Modifica** apre il suo file con il Blocco note.
- Per un gioco nuovo: copia `_modello.toml` (spiega tutte le opzioni) e rinomina la copia
  con il nome del file del gioco **senza `.exe`** (per `eldenring.exe` → `eldenring.toml`).
  Il nome del file lo trovi in `log.txt`, alla riga "Gioco riconosciuto: ... - nomefile.exe".
- Per l'immagine di sfondo copia la foto (.jpg, .png o .webp, meglio 800x600) nella
  cartella `temi` e scrivi il suo nome alla voce `immagine`.
- Il tema si rilegge ogni volta che parte il gioco: non serve riavviare Cube Control.

## Stream Deck

I profili dello Stream Deck cambiano da soli con gli **Smart Profiles** del software
Elgato: con un gioco abbinato in primo piano si usa il suo profilo, altrimenti il **profilo
principale**. Tutto si organizza in **Impostazioni → Stream Deck**; la guida completa, con i
consigli per evitare conflitti, è `GUIDA_STREAMDECK.md`. Con la spunta **Lavora in coppia**
Cube Control avvia anche il software Stream Deck se non è aperto.

**Profilo principale (desktop):** scegli il profilo che usi sul desktop (per esempio
"Windows") e premi **Imposta come principale**: Cube Control gli toglie ogni abbinamento a
programmi, così Elgato lo usa sempre quando non stai giocando.

**Profili dei giochi:** scaricali (meglio dal Marketplace Elgato, versione MK.2 da 15 tasti)
e importali con un doppio clic nel software Stream Deck.

**Abbinamenti:** per ogni gioco scegli dal menu a tendina quale profilo usare e premi **Salva
abbinamenti** (il software Stream Deck si chiude e si riapre da solo un attimo). Il file del gioco
Cube Control lo trova da solo tra quelli installati con Steam ed Epic; se non ci riesce te lo fa
scegliere, e puoi indicare anche il collegamento del gioco sul desktop. Sotto trovi tutti i profili
con **Togli abbinamento** ed **Elimina**: prima di ogni modifica Cube Control fa una copia di
sicurezza, e i profili eliminati si ripristinano con un clic.

---

## Se qualcosa non va

Apri **Impostazioni → Controllo**: dice cosa non funziona e cosa fare. I messaggi del
programma sono anche nel file `log.txt`, nella cartella di Cube Control.

- **La schermata compare sul monitor sbagliato:** tasto destro → Sposta su.
- **Temperature non disponibili:** in Controllo installa PawnIO, poi riavvia il PC.
- **La temperatura "Vrm" non coincide con AIDA64:** la scheda madre ha 6 sensori senza
  nome: in Sensori e grafici prova un altro numero da 1 a 6.
- **Gli FPS mostrano "--":** in Controllo guarda la voce PresentMon.
- **Il nome del gioco è strano:** in `config.toml`, sotto `[nomi_giochi]`, aggiungi una
  riga come `"eldenring.exe" = "Elden Ring"` (o scrivi `nome = "..."` nel tema).
- **La schermata gioco parte con un programma che non è un gioco:** tasto destro sulla schermata
  → **🚫 Non è un gioco**. Il programma viene ignorato da lì in poi (lo trovi in Impostazioni →
  Giochi e FPS → Programmi da ignorare, dove puoi anche toglierlo).

---

## Per chi sviluppa (versione Python)

Questa cartella contiene anche il codice. Per lavorarci serve Python 3.12:
`installa.bat` prepara tutto; `avvia.bat` / `avvia_con_finestra.bat` / `ferma.bat`
avviano e fermano la versione Python; `prova_demo.bat` usa dati finti; `prova_fps.bat` ed
`elenco_sensori.bat` servono per i controlli; `crea_exe.bat` crea `dist\CubeControl`.

**Pubblicare una versione:** aumenta `VERSIONE` in `versione.py`, scrivi le novità in
`NOVITA.md`, poi carica su GitHub l'etichetta `vX.Y.Z`: GitHub crea l'installatore e lo
pubblica nella pagina Releases (file `.github/workflows/rilascio.yml`), e i programmi già
installati lo propongono come aggiornamento.
