Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "C:\Users\DELL\web-ai-body"
WshShell.Run """C:\Users\DELL\.venv\Scripts\pythonw.exe"" ""C:\Users\DELL\web-ai-body\body_app.py""", 0, False
