# Cube Control
Programma di lettura dei sensori in Windows.

Mostra i dati del PC (CPU, GPU, RAM, VRAM, temperature, FPS) su un monitor piccolo
da 5" (800x600), con una grafica in stile AIDA64 ma **senza AIDA64**. Quando parte un
gioco cambia da solo schermata, con un tema diverso per ogni gioco, e lavora in coppia
con lo **Stream Deck**.

**Versione attuale: 1.7.2** · [Scarica l'installatore](https://github.com/alteus83/cube-control/releases/latest) · [Novità](NOVITA.md)

## Cosa fa
- **Schermata desktop** in stile AIDA64: CPU e GPU (clock, tensione, temperature), grafici
  di utilizzo, temperatura e FPS, memorie RAM e VRAM. Colori "intelligenti": l'utilizzo alto
  non è un allarme, le temperature seguono soglie giuste per CPU e GPU.
- **Schermata gioco** automatica: riconosce il gioco da qualsiasi launcher (Steam, Epic, GOG,
  Xbox, RSI...) e mostra nome, tempo di gioco, FPS con minimo/media/massimo. Conta solo i giochi:
  i programmi normali (telemetrie, app NVIDIA, terminale...) vengono ignorati.
- **24 giochi con tema** (colori, sfondo, dati da mostrare), tra cui Star Citizen, Modern
  Warfare 4, Cyberpunk 2077, Baldur's Gate 3, GTA V, Red Dead Redemption 2, Battlefield 6,
  Apex Legends, Valorant, Counter-Strike 2, Minecraft, Forza Horizon 5, Flight Simulator,
  Helldivers 2, Diablo IV, The Witcher 3, No Man's Sky, Elden Ring, Fortnite. I temi si
  provano per 15 secondi dalle Impostazioni.
- **FPS** con PresentMon, senza bisogno di RTSS.
- **Stream Deck**: profilo principale per il desktop, abbinamenti gioco/profilo scelti da te da
  un menu a tendina (il gioco lo trova da solo tra quelli installati con Steam ed Epic), eliminazione e ripristino dei profili (con copia di sicurezza), consigli
  per evitare conflitti con il software Elgato.
- **Impostazioni** in una finestra con schede, e scheda **Controllo** che dice se è tutto pronto.
- **Installatore** guidato (anche il driver PawnIO per le temperature), **avvio con Windows**,
  **aggiornamenti automatici** da GitHub con un clic.
- Menu con il tasto destro sulla schermata; icona vicino all'orologio.

## Installazione
Scarica `CubeControl-Setup-X.Y.Z.exe` dalla pagina [Releases](https://github.com/alteus83/cube-control/releases)
e aprilo. Tutti i dettagli sono in [LEGGIMI.md](LEGGIMI.md).
