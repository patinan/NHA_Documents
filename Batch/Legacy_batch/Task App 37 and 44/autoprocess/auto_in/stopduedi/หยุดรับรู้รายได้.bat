@echo off
setlocal

set auto_path=D:\autoprocess\auto_in\stopduedi

start call %auto_path%\AutoProcessStopDi1.bat 
start call %auto_path%\AutoProcessStopDi2.bat 
start call %auto_path%\AutoProcessStopDi3.bat 
start call %auto_path%\AutoProcessStopDi4.bat 

endlocal
rem pause