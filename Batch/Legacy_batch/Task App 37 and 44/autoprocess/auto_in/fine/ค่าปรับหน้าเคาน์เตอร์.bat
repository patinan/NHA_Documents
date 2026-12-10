@echo off
setlocal

set auto_path=D:\autoprocess\auto_in\fine

start call %auto_path%\AutoProcessFine1.bat 
start call %auto_path%\AutoProcessFine2.bat 
start call %auto_path%\AutoProcessFine3.bat 
start call %auto_path%\AutoProcessFine4.bat 
start call %auto_path%\AutoProcessFine5.bat 

endlocal
rem pause