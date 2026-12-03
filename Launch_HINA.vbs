Set fso = CreateObject("Scripting.FileSystemObject")
Set WshShell = CreateObject("WScript.Shell")
appDir = fso.GetParentFolderName(WScript.ScriptFullName)
venvPy = fso.BuildPath(appDir, ".venv\Scripts\pythonw.exe")
parentVenvPy = fso.BuildPath(fso.GetParentFolderName(appDir), ".venv\Scripts\pythonw.exe")
If fso.FileExists(venvPy) Then
    pyExe = """" & venvPy & """"
ElseIf fso.FileExists(parentVenvPy) Then
    pyExe = """" & parentVenvPy & """"
Else
    pyExe = "pythonw.exe"
End If
WshShell.CurrentDirectory = appDir
WshShell.Run pyExe & " """ & fso.BuildPath(appDir, "body_app.py") & """", 0, False
