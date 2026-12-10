@echo off
setlocal

set auto_path=D:\autoprocess\AutoProcessDM\hirePurchase\run_10

start call %auto_path%\AutoProcessCancelHirePurchase_01.bat
start call %auto_path%\AutoProcessCancelHirePurchase_02.bat
start call %auto_path%\AutoProcessCancelHirePurchase_03.bat

endlocal
rem pause