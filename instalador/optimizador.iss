; Instalador de Optimizador RAID (Inno Setup 6). Lo compila GitHub Actions: .github/workflows/instalador.yml
; Instala para el usuario actual (sin permisos de administrador) en %LOCALAPPDATA%\OptimizadorRAID, con su
; propio Python dentro: quien lo instala no necesita instalar nada más.
#ifndef Version
  #define Version "0.0.0"
#endif

[Setup]
AppId={{6B4E2C1A-9F3D-4B7E-A2C5-0D8E1F3A7B90}
AppName=Optimizador RAID
AppVersion={#Version}
AppPublisher=Sisapo
AppPublisherURL=https://github.com/Sisapo/optimizador-raid
AppSupportURL=https://github.com/Sisapo/optimizador-raid/issues
DefaultDirName={localappdata}\OptimizadorRAID
DefaultGroupName=Optimizador RAID
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
OutputDir=..\salida
OutputBaseFilename=OptimizadorRAID-Setup
SetupIconFile=icono.ico
UninstallDisplayIcon={app}\instalador\icono.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "escritorio"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Todo lo preparado por el workflow en ..\paquete (app + python). Tus datos (cuentas, datos, informes) no están
; en el instalador: reinstalar o actualizar nunca los borra.
Source: "..\paquete\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Dirs]
Name: "{app}\importar"
Name: "{app}\informes"

[Icons]
Name: "{group}\Optimizador RAID"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m raidopt.escritorio"; WorkingDir: "{app}"; IconFilename: "{app}\instalador\icono.ico"
Name: "{group}\Carpeta de la app"; Filename: "{app}"
Name: "{group}\Desinstalar Optimizador RAID"; Filename: "{uninstallexe}"
Name: "{userdesktop}\Optimizador RAID"; Filename: "{app}\python\pythonw.exe"; Parameters: "-m raidopt.escritorio"; WorkingDir: "{app}"; IconFilename: "{app}\instalador\icono.ico"; Tasks: escritorio

[Run]
Filename: "{app}\python\pythonw.exe"; Parameters: "-m raidopt.escritorio --sin-actualizar"; WorkingDir: "{app}"; Description: "{cm:LaunchProgram,Optimizador RAID}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Se borra el código y el Python de la app; tus datos se quedan salvo que borres la carpeta a mano
Type: filesandordirs; Name: "{app}\raidopt\__pycache__"
Type: filesandordirs; Name: "{app}\python"
