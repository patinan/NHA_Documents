@echo off
setlocal

set auto_path=D:\autoprocess\AutoProcessDM\rent\run_25

start call %auto_path%\AutoProcessCancelRentDM_01.bat
start call %auto_path%\AutoProcessCancelRentDM_02.bat
start call %auto_path%\AutoProcessCancelRentDM_03.bat
start call %auto_path%\AutoProcessCancelRentDM_04.bat
start call %auto_path%\AutoProcessCancelRentDM_05.bat

endlocal
rem pause