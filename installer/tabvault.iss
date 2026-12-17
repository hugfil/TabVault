; Inno Setup: gera TabVault-Setup-<versão>.exe a partir de dist\TabVault
; Compilar:  iscc /DVersao=0.5.0 installer\tabvault.iss
;
; Instala só para o utilizador atual (não pede administrador), em
; %LOCALAPPDATA%\Programs\TabVault. Os dados ficam em Documentos\TabVault e
; NUNCA são apagados, nem ao desinstalar.

#ifndef Versao
  #define Versao "0.0.0"
#endif

[Setup]
AppId={{6B0C7E3A-6F1D-4C8E-9C61-7A1B2D3E4F50}
AppName=TabVault
AppVersion={#Versao}
AppVerName=TabVault {#Versao}
AppPublisher=TabVault
AppPublisherURL=https://github.com/hugfil/tablaturas
DefaultDirName={autopf}\TabVault
DefaultGroupName=TabVault
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=TabVault-Setup-{#Versao}
SetupIconFile=tabvault.ico
UninstallDisplayIcon={app}\TabVault.exe
UninstallDisplayName=TabVault
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=force
RestartApplications=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\Portuguese.isl"

[Tasks]
Name: "ambiente"; Description: "Criar atalho no ambiente de trabalho"; GroupDescription: "Atalhos:"
Name: "arranque"; Description: "Abrir o TabVault quando o Windows arranca (o telemóvel pode ligar-se logo)"; GroupDescription: "Arranque:"

[Files]
Source: "..\dist\TabVault\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; ficheiros de versões antigas do programa que já não existem são limpos pelo [InstallDelete]

[InstallDelete]
; só a pasta do PROGRAMA (nunca os dados nem o arquivo): evita restos de versões antigas
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{group}\TabVault"; Filename: "{app}\TabVault.exe"
Name: "{group}\Pasta dos meus dados (TabVault)"; Filename: "{userdocs}\TabVault"
Name: "{autodesktop}\TabVault"; Filename: "{app}\TabVault.exe"; Tasks: ambiente
Name: "{userstartup}\TabVault"; Filename: "{app}\TabVault.exe"; Parameters: "--sem-browser"; Tasks: arranque

[Run]
Filename: "{app}\TabVault.exe"; Description: "Abrir o TabVault agora"; Flags: nowait postinstall skipifsilent
; numa atualização automática (modo silencioso) volta a abrir sozinha
Filename: "{app}\TabVault.exe"; Flags: nowait; Check: WizardSilent

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C taskkill /IM TabVault.exe /F"; Flags: runhidden; RunOnceId: "FecharTabVault"

[Messages]
pt.FinishedLabel=O TabVault foi instalado. Os seus dados ficam em Documentos\TabVault e nunca são apagados, nem ao desinstalar.
