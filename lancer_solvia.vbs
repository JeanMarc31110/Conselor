' Demarrage silencieux de Solvia : aucune console, sticker de conseil.
' Le lanceur de session n'est pas modifie : seul le programme de suivi change.
' Journal : logs\lanceur_solvia.log
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
If Not fso.FolderExists(dir & "\logs") Then fso.CreateFolder(dir & "\logs")
sh.CurrentDirectory = dir
sh.Run "cmd.exe /c ""powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & dir & "\lancer_session.ps1"" -NoSticker -FollowScript solvia.py > """ & dir & "\logs\lanceur_solvia.log"" 2>&1""", 0, False
