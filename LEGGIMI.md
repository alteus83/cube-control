# Cube Control

Programma che sostituisce AIDA64 sul monitor da 5" (800x600). La grafica è simile
al pannello AIDA64: in alto CPU e GPU (clock, tensione, temperature), sotto i
grafici di utilizzo, temperatura, FPS e le memorie RAM e VRAM. Nelle prossime fasi
cambierà grafica in base al gioco avviato.

**Stato attuale: Fase 3** (temi per gioco, vedi sotto). Fase 2: La schermata passa da sola da "desktop" (quella in stile
AIDA64) a "gioco" quando avvii un gioco, e torna al desktop quando lo chiudi. In
modalità gioco mostra il nome del gioco, da quanto tempo stai giocando, gli FPS
grandi con minimo, media e massimo, e i dati di CPU, GPU, RAM e VRAM. Ogni gioco
ha un colore diverso (sempre lo stesso per lo stesso gioco).

**Come riconosce il gioco:** è il programma che sta disegnando fotogrammi, quindi
funziona con qualsiasi launcher (Steam, Epic, GOG, Xbox...) senza elencare i giochi.
Desktop, browser e launcher vengono ignorati. Il nome è letto dal file del gioco;
se non ti piace, scrivilo a mano in `config.toml` alla voce `[nomi_giochi]`.

**Gli FPS si leggono con PresentMon** (programma gratuito di Intel che
`installa.bat` scarica da solo): non serve RTSS. Il programma riconosce anche il
nome del gioco in esecuzione, che compare accanto a "FPS". Se PresentMon non c'è,
si usa RTSS (se acceso).

## Versione eseguibile (CubeControl.exe)

1. Fai doppio clic su `crea_exe.bat` e aspetta "Fatto!" (qualche minuto).
2. Il programma pronto è nella cartella `dist\CubeControl`. Puoi spostare **tutta la
   cartella** dove vuoi (per esempio `C:\Programmi\CubeControl`).
3. Avvialo con **`CubeControl.exe`**: chiede i permessi di amministratore e parte senza
   finestra nera. I messaggi vanno in `log.txt`, nella stessa cartella.
4. `config.toml` e la cartella `temi` sono accanto all'exe: modificali lì.
   Rifacendo `crea_exe.bat`, le tue modifiche in `dist\CubeControl` non vengono cancellate.

**Avvio automatico con Windows:** in `config.toml` (quello accanto all'exe) metti
`automatico = true` sotto `[avvio]`, poi avvia una volta `CubeControl.exe`. Da quel momento
parte da solo all'accensione, senza chiedere i permessi. Per toglierlo metti `false`
e avvia di nuovo una volta il programma. Se sposti la cartella, avvialo una volta a mano
per aggiornare il percorso.

**Menu col tasto destro:** fai clic con il tasto destro sulla schermata piccola.
Puoi scegliere la schermata (automatica, solo desktop, anteprima gioco), spostarla su
un altro monitor, attivare o togliere l'avvio automatico, farlo partire ridotto a icona,
**ridurlo a icona** subito, aprire le **Impostazioni** o la cartella dei temi, e
**chiudere Cube Control**. Ridotto a icona, Cube Control sparisce anche dalla barra
delle applicazioni e resta solo la sua icona **vicino all'orologio** (se non la vedi,
guarda tra le icone nascoste sotto la freccina ^): un clic la fa ricomparire, il tasto
destro apre Mostra schermata / Impostazioni... / Chiudi. Monitor, avvio automatico e
avvio ridotto vengono salvati in `config.toml`; la scelta della schermata vale finché non
chiudi il programma.

**Impostazioni:** dal menu col tasto destro scegli **Impostazioni...**: si apre una
finestra sul monitor grande, con le schede Generale, Stream Deck, Giochi e FPS, Sensori e
grafici, Temi. Cambia quello che vuoi e premi **Salva**. Quasi tutto vale subito; se serve
riavviare compare il pulsante **Riavvia ora**. Le impostazioni restano nel file
`config.toml` ("Apri file avanzato" lo apre con il Blocco note).
Nella scheda **Temi**, un clic su un tema lo **prova per 15 secondi** sulla schermata
piccola, poi torna da sola a quella vera; **Modifica** apre il file del tema.

**Stream Deck in coppia:** nella scheda Stream Deck delle impostazioni, la spunta
"Lavora in coppia con lo Stream Deck" fa avviare il software Elgato se non è aperto e
mostra quale profilo ha ogni gioco. I profili cambiano da soli con gli Smart Profiles
di Elgato (vedi `GUIDA_STREAMDECK.md`).

## Temi per ogni gioco (Fase 3)

Ogni gioco può avere il suo tema: colori, immagine di sfondo e quali dati mostrare.

1. Apri la cartella `temi`. Dentro trovi `_modello.toml` (spiega tutte le opzioni) e
   `eldenring.toml` (un esempio già pronto).
2. Copia `_modello.toml` e rinomina la copia con il nome del file del gioco **senza
   `.exe`**: per `eldenring.exe` si chiama `eldenring.toml`. Il nome del file del gioco
   lo vedi nella finestra nera: "Gioco riconosciuto: ... - nomefile.exe".
3. Modificalo con il Blocco note (togli il `#` davanti alle righe che vuoi usare).
4. Per l'immagine di sfondo, copia la foto (.jpg, .png o .webp, meglio 800x600) nella
   cartella `temi` e scrivi il suo nome alla voce `immagine`.
5. Chiudi e riapri il gioco: il tema si rilegge da solo, non serve riavviare Cube Control.

I giochi senza tema usano i colori automatici. Se scrivi qualcosa di sbagliato, la
finestra nera lo segnala con "ATTENZIONE tema".

---

## Installazione (una volta sola)

### 1. Scarica il programma
Scarica la cartella `cube-control` da GitHub e mettila dove vuoi, ad esempio
`C:\CubeControl\cube-control`.

### 2. Installa Python 3.12 e il driver PawnIO
Apri **PowerShell** (tasto Start, scrivi `PowerShell`, Invio) ed esegui questi
due comandi, uno alla volta:

```powershell
winget install Python.Python.3.12
```

```powershell
winget install namazso.PawnIO
```

PawnIO è un piccolo driver gratuito che serve a leggere la temperatura della CPU.
Se il secondo comando non funziona, scaricalo dal sito ufficiale https://pawnio.eu.

Quando hai finito, **riavvia il PC**.

### 3. Installa il programma
Nella cartella `cube-control` fai doppio clic su **`installa.bat`**.
Aspetta che compaia la scritta "Installazione completata!".

---

## Uso

| File | A cosa serve |
|---|---|
| `prova_demo.bat` | Prova la grafica con **dati finti**: 8 secondi di desktop, poi la schermata gioco |
| `avvia.bat` | Avvia il programma vero **senza finestra nera** (chiede i permessi di amministratore). I messaggi vanno in `log.txt` |
| `ferma.bat` | Ferma il programma avviato con `avvia.bat` |
| `avvia_con_finestra.bat` | Come `avvia.bat` ma con la finestra nera visibile: serve per capire i problemi (monitor, giochi, temi) |
| `elenco_sensori.bat` | Crea `elenco_sensori.txt` con tutti i sensori del tuo PC |
| `prova_fps.bat` | Per 30 secondi mostra quali programmi disegnano e a quanti FPS: serve a controllare gli FPS |

- **Prima di avviare**, chiudi AIDA64 o almeno il suo SensorPanel, altrimenti i
  due programmi si sovrappongono sul monitor piccolo.
- **Per chiudere** il programma, lancia `ferma.bat` (se hai usato `avvia_con_finestra.bat`,
  chiudi la finestra nera).
- Dove nel testo sotto si parla di "finestra nera", usa `avvia_con_finestra.bat` oppure
  apri `log.txt` con il Blocco note: contiene gli stessi messaggi.

## Impostazioni
Apri **`config.toml`** con il Blocco note. Ogni voce è spiegata dentro il file.
Dopo una modifica, chiudi e riapri il programma.

## Se qualcosa non va
- **La schermata compare sul monitor sbagliato:** guarda la finestra nera, che
  elenca i monitor trovati (1, 2, 3...). Scrivi il numero giusto in
  `config.toml` alla voce `numero_monitor`.
- **Compare il riquadro rosso "Temperature non disponibili":** controlla di aver
  installato PawnIO, di aver riavviato il PC e di aver usato `avvia.bat`.
- **La temperatura "Vrm" non coincide con AIDA64:** la tua scheda madre ha 6
  sensori senza nome. In `config.toml` cambia `vrm_sensore` con un numero da 1 a 6
  finché il valore coincide con quello di AIDA64.
- **Gli FPS mostrano "--":** PresentMon non è partito. Esegui di nuovo
  `installa.bat` (scarica PresentMon) e avvia con `avvia.bat`. Con `prova_fps.bat`
  vedi il messaggio di errore.
- **Il nome del gioco è sbagliato o strano:** in `config.toml`, sotto `[nomi_giochi]`,
  aggiungi una riga come `"eldenring.exe" = "Elden Ring"`.
- **La schermata gioco compare quando non dovrebbe (o non compare):** guarda la
  finestra nera: scrive "Gioco riconosciuto: ..." con il nome del file. Se è un
  programma che non è un gioco, aggiungilo a `ignora` in `config.toml`.
- **Gli FPS sono quelli del programma sbagliato o il nome del gioco è errato:**
  esegui `prova_fps.bat` mentre il gioco è aperto: elenca tutti i programmi visti.
  Poi in `config.toml` scrivi il nome del gioco alla voce `programma`, oppure
  aggiungi i programmi da escludere alla voce `ignora`.
- **Un valore mostra "--":** esegui `elenco_sensori.bat` e manda a Claude il file
  `elenco_sensori.txt`, così si adattano i nomi dei sensori al tuo hardware.
