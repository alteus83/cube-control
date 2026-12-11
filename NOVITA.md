# Novità di Cube Control

La versione in uso si legge nel menu (tasto destro sulla schermata).

## 1.7.2 - 11/12/2026
- **Solo i giochi veri:** un programma sconosciuto conta come gioco solo se è in primo piano e
  occupa tutto lo schermo; i 24 giochi con tema sono sempre riconosciuti. Telemetria SC sull'altro
  monitor, Windows Terminal, NVIDIA App e Broadcast, Fotocamera, iCUE e simili non vengono più
  presi per giochi (e non fanno più "saltare" la schermata durante Star Citizen).
- Nuova voce nel menu col tasto destro: **🚫 Non è un gioco**. Se capita lo stesso un errore, un clic
  e quel programma va tra quelli da ignorare; si torna subito al desktop.

## 1.7.1 - 28/11/2026
- **Abbinamenti più facili:** Cube Control trova da solo il file del gioco tra quelli installati
  con **Steam** (tutte le librerie, anche su altri dischi) ed **Epic**. Se proprio deve chiederlo,
  accetta anche i **collegamenti del desktop** (quelli di Steam ed Epic e i .lnk).
- Percorsi dei giochi scritti con le maiuscole giuste.
- Il profilo principale con abbinamento "*" (impostato dal software Elgato) non viene più modificato.
- Fortnite: abbinato al gioco vero (FortniteClient-Win64-Shipping), non al launcher; MW4: aggiunto sp26-cod.exe.

## 1.7.0 - 28/11/2026
- **Profilo principale (desktop)** in Impostazioni → Stream Deck: scegli il profilo che usi sul
  desktop (per esempio "Windows") e premi **Imposta come principale**. Cube Control gli toglie
  ogni abbinamento a programmi (come quello sbagliato a Discord), controlla che Elgato lo usi
  davvero come preferito e impedisce di abbinarlo per sbaglio a un gioco.
- Nuova sezione **Per evitare conflitti con il software Elgato**, nella scheda Stream Deck e in
  `GUIDA_STREAMDECK.md` (guida riscritta).
- La scheda **Controllo** verifica anche il profilo principale.
- Tolto **Crea profilo** (e il relativo avviso): i profili si scaricano già fatti e si abbinano
  dal menu a tendina.

## 1.6.0 - 28/11/2026
- **Abbinamenti scelti da te:** in Impostazioni → Stream Deck, per ogni gioco un menu a tendina con tutti i profili; premi **Salva abbinamenti** e Cube Control li applica (il software Stream Deck si chiude e si riapre da solo un attimo). Se Cube Control non sa ancora dov'è il gioco, ti fa scegliere il file .exe.
- I profili creati da Cube Control arrivano **senza abbinamento**: li abbini tu.
- Elenco di **tutti i profili** del software Stream Deck, con **Togli abbinamento** ed **Elimina**.
- **Copia di sicurezza** prima di ogni modifica; i profili eliminati si **ripristinano** con un clic.

## 1.5.1 - 28/11/2026
- Alla chiusura si chiude **tutto**: PresentMon, la lettura dei sensori, l'icona vicino all'orologio e la finestra Impostazioni. Prima PresentMon (e a volte CubeControl.exe) restavano aperti.
- PresentMon è legato a Cube Control: anche se Cube Control viene chiuso a forza (Gestione attività, aggiornamento), Windows chiude PresentMon insieme a lui.
- Chiudendo la schermata (X, Alt+F4 o menu) si chiudono anche le Impostazioni, se aperte.

## 1.5.0 - 28/11/2026
- **15 giochi nuovi** con il loro tema: Cyberpunk 2077, Baldur's Gate 3, GTA V, Red Dead Redemption 2, Battlefield 6, Apex Legends, Valorant, Counter-Strike 2, Minecraft, Forza Horizon 5, Flight Simulator, Helldivers 2, Diablo IV, The Witcher 3, No Man's Sky.
- **Profili Stream Deck creati da Cube Control**: in Impostazioni → Stream Deck, "Crea profilo" prepara un profilo con i tasti utili del gioco (icone con il colore del gioco) e lo manda al software Elgato da importare. Se Cube Control ha già visto il gioco, il profilo arriva già abbinato.
- La terza fila di ogni profilo è uguale per tutti: Menu, Screenshot, Ultima clip, Registra, Overlay NVIDIA.
- Quando giochi a qualcosa senza profilo Stream Deck arriva un avviso vicino all'orologio e nel menu col tasto destro compare "Crea profilo Stream Deck per ...".
- I tasti dei profili si cambiano nel file del tema, sezione `[streamdeck]`.

## 1.4.2 - 28/11/2026
- L'installatore chiude ogni Cube Control aperto (anche copie vecchie in altre cartelle) prima di installare: prima la copia vecchia restava aperta e quella nuova si chiudeva subito, come se crashasse.
- Se apri Cube Control quando è già aperto compare un messaggio, invece di chiudersi senza dire niente.
- Il log non viene più cancellato da una seconda copia che parte.
- Claude, VS Code, Teams, WhatsApp, Telegram e simili non vengono più scambiati per giochi.

## 1.4.1 - 28/11/2026
- Installatore: alla fine dell'installazione Cube Control si apre correttamente (prima compariva l'errore 740 "necessaria l'esecuzione con privilegi elevati").
  Vale anche per la riapertura automatica dopo un aggiornamento.

## 1.4.0 - 28/11/2026
- **Riduci a icona** corretto: la schermata resta sul monitor piccolo, sparisce solo il pulsante dalla barra delle applicazioni (resta l'icona vicino all'orologio).
- Il launcher di Star Citizen e altri launcher non vengono più scambiati per giochi.
- **Aggiornamento automatico** da GitHub: avviso nel menu e un clic per aggiornare (impostazioni e temi restano).
- **Installatore** CubeControl-Setup con procedura guidata (driver PawnIO, avvio con Windows, icona).
- Nuova scheda **Controllo** nelle Impostazioni, aperta da sola al primo avvio.
- **Barre più intelligenti:** l'utilizzo di CPU e GPU non diventa più rosso (in gioco la
  GPU al 99% è normale); la barra della temperatura va da 20 a 100° e segue le soglie;
  RAM gialla dall'85% e rossa dal 95%, VRAM gialla dal 90% e rossa dal 98%.
- Soglie di temperatura più giuste: CPU calda 80° / critica 92°, GPU calda 78° / critica 87°.

## 1.3.0 - 27/11/2026
- **Riduci a icona** ora nasconde Cube Control anche dalla barra delle applicazioni: resta
  solo l'icona vicino all'orologio. Clic sull'icona = la schermata ricompare; tasto destro
  sull'icona = Mostra schermata, Impostazioni..., Chiudi Cube Control.
- Vale anche per "Avvia ridotto a icona".
- Impostazioni → Temi: **clic su un tema = prova di 15 secondi** sulla schermata piccola,
  con il conto alla rovescia; poi torna da sola alla schermata vera. Il pulsante
  **Modifica** apre il file del tema.

## 1.2.0 - 27/11/2026
- Nuova finestra **Impostazioni** (tasto destro → Impostazioni...), sul monitor grande:
  schede Generale, Stream Deck, Giochi e FPS, Sensori e grafici, Temi. Pulsante Salva,
  e "Riavvia ora" quando una modifica ha bisogno del riavvio.
- **Lavoro in coppia con lo Stream Deck**: avvia il software Elgato se non è aperto,
  mostra quali giochi hanno un profilo e quali profili non sono abbinati, e in `log.txt`
  scrive il profilo del gioco riconosciuto.
- La velocità di aggiornamento dei dati si cambia senza riavviare.

## 1.1.0 - 27/11/2026
- Menu: nuova voce **Riduci a icona** (si riapre dalla barra delle applicazioni).
- Menu: nuova opzione **Avvia ridotto a icona** (salvata in `config.toml`, `[avvio] ridotto_a_icona`).
- "Apri impostazioni" apre sempre il Blocco note: Windows non chiede più con quale app aprire.

## 1.0.0 - 27/11/2026
Prima versione con il nome Cube Control (prima "GameDeck Display").
- Schermata desktop in stile AIDA64, con caratteri più grandi.
- Riconoscimento automatico del gioco e schermata gioco.
- Temi per ogni gioco nella cartella `temi` (colori, immagine di sfondo, dati da mostrare).
- Temi pronti per Crimson Desert, Star Citizen, Space Engineers 2, Fortnite,
  Vintage Story, Modern Warfare 4, RimWorld, Hytale.
- Eseguibile `CubeControl.exe` con icona, senza finestra nera.
- Menu con il tasto destro: schermata, monitor, avvio automatico, impostazioni, chiusura.
- Avvio automatico con Windows.
