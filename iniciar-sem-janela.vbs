' Arranca o servidor sem janela visivel (para usar no Arranque do Windows).
' Para parar: Gestor de Tarefas > terminar "Python".
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
sh.Run "pyw -3 app\server.py", 0, False
