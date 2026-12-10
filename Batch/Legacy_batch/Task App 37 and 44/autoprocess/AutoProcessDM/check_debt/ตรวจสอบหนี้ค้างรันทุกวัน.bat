@echo off
setlocal

set auto_path=D:\autoprocess\AutoProcessDM\check_debt

start call %auto_path%\AutoProcessCheckDebt_01.bat
start call %auto_path%\AutoProcessCheckDebt_02.bat
start call %auto_path%\AutoProcessCheckDebt_03.bat
start call %auto_path%\AutoProcessCheckDebt_04.bat
start call %auto_path%\AutoProcessCheckDebt_05.bat
start call %auto_path%\AutoProcessCheckDebt_06.bat
start call %auto_path%\AutoProcessCheckDebt_07.bat
start call %auto_path%\AutoProcessCheckDebt_08.bat
start call %auto_path%\AutoProcessCheckDebt_09.bat
start call %auto_path%\AutoProcessCheckDebt_10.bat

endlocal
rem pause