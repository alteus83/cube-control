# Stream Deck: profili che cambiano con il gioco

Il software Elgato cambia profilo da solo con gli **Smart Profiles**: quando un gioco
abbinato è in primo piano usa il suo profilo; quando torni al desktop o a un programma
normale usa il **profilo principale**. Cube Control ti aiuta a organizzare tutto da
**Impostazioni → Stream Deck** (tasto destro sulla schermata piccola → Impostazioni...).

## 1. Il profilo principale (desktop)
È quello che "fa da padrone" quando non stai giocando (per te: **Windows**).
- Sceglilo nel riquadro **Profilo principale (desktop)** e premi **Imposta come principale**.
- Cube Control gli toglie ogni abbinamento a programmi (prima era abbinato per errore a
  Discord): un profilo abbinato a un'app cambierebbe ogni volta che quell'app va in primo piano.
- Il principale non si può abbinare a un gioco.
- Se la scritta dice "Ultimo passo", selezionalo una volta nel software Stream Deck: da lì
  in poi Elgato torna sempre a lui quando chiudi un gioco.

## 2. Profili dei giochi
1. Scarica un profilo fatto bene, meglio dal **Marketplace Elgato** (dentro il software
   Stream Deck o marketplace.elgato.com). Prendi la versione per **Stream Deck MK.2 (15 tasti)**.
2. **Doppio clic** sul file `.streamDeckProfile`: il software Stream Deck lo importa.
3. In Cube Control, accanto al gioco, scegli il profilo dal menu a tendina e premi
   **Salva abbinamenti**. Il file del gioco Cube Control lo trova da solo tra quelli installati con
   Steam ed Epic; se non ci riesce te lo fa scegliere (va bene anche il collegamento sul desktop).

Il software Stream Deck si chiude e si riapre da solo per un attimo: è normale.
Prima di ogni modifica Cube Control fa una **copia di sicurezza** del profilo (cartella
`copie_streamdeck` nella cartella di Cube Control).

## 3. Eliminare profili
Nell'elenco **Profili nel software Stream Deck**: **Togli abbinamento** o **Elimina**.
I profili eliminati finiscono in **Profili eliminati** e si ripristinano con un clic.
Il profilo predefinito di Elgato non si può cancellare.

## Per evitare conflitti con il software Elgato
- **Un solo profilo per gioco.** Se due profili sono abbinati allo stesso `.exe`, Elgato ne
  usa uno a caso. Cube Control toglie da solo i doppioni quando salvi.
- **Il profilo principale senza abbinamenti** (vedi sopra).
- **Abbina il gioco, non il launcher.** Star Citizen = `StarCitizen.exe`, non `RSI Launcher.exe`;
  per Steam il `.exe` del gioco, non Steam.
- **Togli i cambi di profilo automatici fatti a mano** nel software Elgato: azioni
  "Cambia profilo" su tasti o timer, plugin che cambiano profilo da soli, multi-azioni con
  cambi di profilo. Fanno a gara con gli Smart Profiles e il profilo "salta".
- **Non modificare i profili nel software Elgato mentre Cube Control salva**: per un attimo
  lo chiude e lo riapre. Aspetta che sia riaperto.
- **Scorciatoie NVIDIA:** Alt+F1 (screenshot), Alt+F9 (registra), Alt+F10 (ultima clip),
  Alt+Z (overlay) sono della NVIDIA App. Se un profilo o un plugin (per esempio "ShadowPlay")
  le usa per altro, scegline di diverse.
- **Se sposti o reinstalli un gioco** (altra cartella o libreria Steam) l'abbinamento punta
  al vecchio percorso: risalvalo in Cube Control.
- **Profili scaricati:** controlla che i tasti del profilo siano quelli che usi nel gioco;
  se nel gioco li hai cambiati, adattali nel software Elgato.
- Un profilo può anche aprire siti o programmi: scaricali dal Marketplace o da autori conosciuti.
