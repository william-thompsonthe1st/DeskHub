Option Explicit
Dim files, root, marker, stream
Set files = CreateObject("Scripting.FileSystemObject")
root = files.GetParentFolderName(WScript.ScriptFullName)
marker = files.BuildPath(root, ".deskhub-stop")
Set stream = files.CreateTextFile(marker, True)
stream.WriteLine "stop"
stream.Close
