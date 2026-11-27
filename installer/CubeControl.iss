; ================================================================
;  Cube Control - installatore (Inno Setup 6)
;  Lo crea GitHub da solo a ogni nuova versione (vedi .github/workflows/rilascio.yml):
;    iscc /DVersione=1.4.0 installer\CubeControl.iss
;  Prima va creata la cartella dist\CubeControl con strumenti\crea_exe.py.
;
;  Aggiornamento automatico: Cube Control lo avvia con
;    /SILENT /SUPPRESSMSGBOXES /NORESTART /SP- /AGGIORNAMENTO
;  e si chiude; l'installatore aspetta che sia chiuso, sostituisce i file
;  (impostazioni e temi restano) e lo riapre.
; ================================================================
#ifndef Versione
  #define Versione "0.0.0"
#endif

[Setup]
AppId={{6F1C2B9E-3D7A-4C55-9E2B-CC0B7E1A4D21}
AppName=Cube Control
AppVersion={#Versione}
AppVerName=Cube Control {#Versione}
AppPublisher=alteus83
AppPublisherURL=https://github.com/alteus83/cube-control
AppSupportURL=https://github.com/alteus83/cube-control
AppUpdatesURL=https://github.com/alteus83/cube-control/releases
VersionInfoVersion={#Versione}
DefaultDirName={autopf}\Cube Control
DisableProgramGroupPage=yes
PrivilegesRequired=admin
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\dist
OutputBaseFilename=CubeControl-Setup-{#Versione}
SetupIconFile=..\icona.ico
UninstallDisplayIcon={app}\CubeControl.exe
UninstallDisplayName=Cube Control
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
UsePreviousAppDir=yes
UsePreviousTasks=yes

[Languages]
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"

[Messages]
it.WelcomeLabel2=Questa procedura installa [name/ver] sul tuo PC.%n%nCube Control mostra i dati del PC (temperature, utilizzo, FPS) sul monitor piccolo da 5" e cambia schermata da solo quando parte un gioco.%n%nNei prossimi passi scegli dove installarlo e cosa attivare. Ci vuole meno di un minuto.
it.FinishedLabel=Cube Control è installato.%n%nAl primo avvio si apre la finestra "Controllo", che ti dice se è tutto pronto e cosa fare dove serve.%n%nSe hai appena installato il driver PawnIO, riavvia il PC per leggere le temperature.%n%nPer le impostazioni: tasto destro sulla schermata piccola → Impostazioni...

[Tasks]
Name: "avvio"; Description: "Avvia Cube Control insieme a Windows (consigliato)"
Name: "pawnio"; Description: "Installa il driver PawnIO, necessario per leggere le temperature della CPU (consigliato)"; Check: not PawnIOInstallato
Name: "desktop"; Description: "Crea un'icona sul desktop"; Flags: unchecked

[Files]
Source: "..\dist\CubeControl\CubeControl.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\CubeControl\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\dist\CubeControl\ui\*"; DestDir: "{app}\ui"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\dist\CubeControl\librerie\*"; DestDir: "{app}\librerie"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\dist\CubeControl\*.md"; DestDir: "{app}"; Flags: ignoreversion
; impostazioni e temi: si copiano solo se mancano, cosi' le tue modifiche restano
Source: "..\dist\CubeControl\config.toml"; DestDir: "{app}"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "..\dist\CubeControl\temi\*"; DestDir: "{app}\temi"; Excludes: "_modello.toml"; Flags: onlyifdoesntexist uninsneveruninstall
Source: "..\dist\CubeControl\temi\_modello.toml"; DestDir: "{app}\temi"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Cube Control"; Filename: "{app}\CubeControl.exe"
Name: "{autodesktop}\Cube Control"; Filename: "{app}\CubeControl.exe"; Tasks: desktop

[Run]
Filename: "winget.exe"; Parameters: "install --id namazso.PawnIO -e --silent --accept-package-agreements --accept-source-agreements"; StatusMsg: "Installo il driver PawnIO..."; Flags: runhidden waituntilterminated; Tasks: pawnio; Check: not IsAggiornamento
Filename: "{app}\CubeControl.exe"; Parameters: "--imposta-avvio si"; StatusMsg: "Attivo l'avvio con Windows..."; Flags: runhidden waituntilterminated; Tasks: avvio; Check: not IsAggiornamento
Filename: "{app}\CubeControl.exe"; Parameters: "--imposta-avvio no"; Flags: runhidden waituntilterminated; Tasks: not avvio; Check: not IsAggiornamento
; prima installazione: casella "Avvia Cube Control" nell'ultima pagina
; runascurrentuser: Cube Control chiede l'amministratore, quindi va avviato con i permessi dell'installatore
; (senza, Windows da' l'errore 740)
Filename: "{app}\CubeControl.exe"; Description: "Avvia Cube Control"; Flags: postinstall nowait skipifsilent runascurrentuser
; aggiornamento automatico (silenzioso): lo riapro da solo
Filename: "{app}\CubeControl.exe"; Flags: nowait runascurrentuser; Check: IsAggiornamento

[UninstallRun]
Filename: "taskkill.exe"; Parameters: "/F /IM CubeControl.exe"; Flags: runhidden; RunOnceId: "ChiudiCubeControl"
Filename: "{app}\CubeControl.exe"; Parameters: "--imposta-avvio no"; Flags: runhidden waituntilterminated; RunOnceId: "TogliAvvio"

[UninstallDelete]
Type: files; Name: "{app}\log.txt"
Type: files; Name: "{app}\elenco_sensori.txt"

[Code]
function PawnIOInstallato: Boolean;
begin
  Result := RegKeyExists(HKLM, 'SYSTEM\CurrentControlSet\Services\PawnIO');
end;

function IsAggiornamento: Boolean;
begin
  Result := Pos('/AGGIORNAMENTO', UpperCase(GetCmdTail)) > 0;
end;

{ prima di installare chiudo ogni Cube Control aperto, anche copie vecchie in altre
  cartelle: altrimenti quella vecchia resta in esecuzione e la nuova non parte }
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Codice: Integer;
begin
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /IM CubeControl.exe', '', SW_HIDE, ewWaitUntilTerminated, Codice);
  Sleep(800);
  Result := '';
end;

function InitializeSetup: Boolean;
var
  i: Integer;
begin
  { durante l'aggiornamento automatico aspetto (max 20 s) che Cube Control si chiuda }
  if IsAggiornamento then
  begin
    i := 0;
    while CheckForMutexes('Local\CubeControl') and (i < 40) do
    begin
      Sleep(500);
      i := i + 1;
    end;
  end;
  Result := True;
end;
