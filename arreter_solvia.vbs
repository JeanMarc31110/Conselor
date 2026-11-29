' Arret de Solvia : cree logs\STOP puis lance arreter_solvia.ps1 (invisible), qui
' attend ~5 s l'arret propre puis tue les processus Solvia restants (arbre complet).
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
If Not fso.FolderExists(dir & "\logs") Then fso.CreateFolder(dir & "\logs")
fso.CreateTextFile(dir & "\logs\STOP", True).Close
sh.Run "powershell.exe -NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File """ & dir & "\arreter_solvia.ps1""", 0, True
