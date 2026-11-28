# Stream Deck: profili che cambiano con il gioco

Lo Stream Deck cambia profilo da solo quando si apre un programma abbinato.
Si fa dal software Elgato, non da Cube Control. **Si abbina solo dove esiste
già un profilo**: i giochi senza profilo non si toccano.

**Controllo veloce:** in Cube Control, tasto destro → **Impostazioni...** → scheda
**Stream Deck**: vedi quali giochi hanno un profilo e quali profili non sono ancora
abbinati (pallino arancione). Con la spunta "Lavora in coppia" Cube Control avvia anche
il software Stream Deck se non è aperto.

**Profili pronti:** per i giochi senza profilo, nella stessa scheda c'è **Crea profilo**: il
profilo arriva al software Stream Deck da importare (già abbinato se Cube Control ha già visto
il gioco; altrimenti abbinalo come spiegato qui sotto).

## Situazione trovata sul tuo PC
| Profilo | Abbinato a | Cosa fare |
|---|---|---|
| Star Citizen | `StarCitizen.exe` | Niente, è già a posto |
| MW4 - Steam / Tactical Green | niente | Abbinalo al gioco (vedi sotto) |
| Windows | `Discord.exe` | Togli l'abbinamento: deve essere il profilo "di base" |
| Cube-Set-Social, Default Profile | niente | Niente |

## Come abbinare un profilo a un gioco
1. Apri il software **Stream Deck** e scegli il profilo (menu a tendina in alto a sinistra).
2. Apri le impostazioni del profilo (icona a ingranaggio o "..." accanto al suo nome).
3. Cerca la voce per abbinare un'applicazione ("Associa app" / "Application").
4. Scegli il file `.exe` del gioco.
   - **MW4**: di solito `cod.exe` dentro la cartella del gioco in Steam
     (per esempio `C:\Program Files (x86)\Steam\steamapps\common\...`).
     Per esserne sicuro, avvia il gioco con `avvia_con_finestra.bat`: la finestra nera
     scrive "Gioco riconosciuto: ... - nomefile.exe".
5. Avvia il gioco: lo Stream Deck deve cambiare profilo da solo.

## Profilo "Windows" (quello di base)
Se l'abbinamento a Discord è un errore, toglilo dalle impostazioni del profilo
"Windows". Un profilo senza abbinamento resta attivo quando nessun'altra app
abbinata è aperta.

## Nuovi giochi
Se un giorno crei un profilo per un altro gioco, abbinalo allo stesso modo.
Il tema grafico dello schermo piccolo è indipendente (cartella `temi`).
