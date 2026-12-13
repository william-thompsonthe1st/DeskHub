Option Explicit
Dim files, shell, root, pythonw, config, example, scriptPath
Set files = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
root = files.GetParentFolderName(WScript.ScriptFullName)
pythonw = files.BuildPath(root, ".venv\Scripts\pythonw.exe")
config = files.BuildPath(root, "config.json")
example = files.BuildPath(root, "config.example.json")
scriptPath = files.BuildPath(root, "pc\background.pyw")
If Not files.FileExists(pythonw) Then
  MsgBox "The Python environment is not set up yet. Run Start DeskHub.cmd once to complete setup, then use this background launcher.", 48, "DeskHub"
  WScript.Quit 1
End If
If Not files.FileExists(scriptPath) Then
  MsgBox "The DeskHub background program is missing. Keep this file in the project folder.", 48, "DeskHub"
  WScript.Quit 1
End If
If Not files.FileExists(config) Then
  If Not files.FileExists(example) Then
    MsgBox "config.example.json is missing from the project folder.", 48, "DeskHub"
    WScript.Quit 1
  End If
  files.CopyFile example, config, False
End If
shell.CurrentDirectory = root
shell.Run Chr(34) & pythonw & Chr(34) & " " & Chr(34) & scriptPath & Chr(34), 0, False
