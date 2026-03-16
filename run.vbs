
' Launches the app silently (no terminal window) and opens the browser
Dim fso, dir, bat
Set fso = CreateObject("Scripting.FileSystemObject")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
bat = dir & "\run.bat"

Set shell = CreateObject("WScript.Shell")
shell.Run "cmd /c """ & bat & """", 0, False
