@echo off
setlocal

set auto_path=D:\autoprocess\auto_in\water

start call %auto_path%\AutoProcessDueWater1.bat 
start call %auto_path%\AutoProcessDueWater2.bat 
start call %auto_path%\AutoProcessDueWater3.bat 
start call %auto_path%\AutoProcessDueWater4.bat 
start call %auto_path%\AutoProcessDueWater5.bat 

endlocal
rem pause