@echo off
setlocal

set auto_path=D:\autoprocess\auto_in\fineBank

start call %auto_path%\AutoProcessFineBank1.bat 
start call %auto_path%\AutoProcessFineBank2.bat 
start call %auto_path%\AutoProcessFineBank3.bat 
start call %auto_path%\AutoProcessFineBank4.bat 
start call %auto_path%\AutoProcessFineBank5.bat 

endlocal
rem pause