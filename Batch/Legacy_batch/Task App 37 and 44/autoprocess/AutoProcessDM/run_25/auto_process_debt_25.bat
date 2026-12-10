@echo off
setlocal

set auto_path=D:\autoprocess\AutoProcessDM\run_25

start call %auto_path%\AutoCancleAid.bat 
start call %auto_path%\AutoCancleBuy.bat
start call %auto_path%\AutoCancleHireContract.bat
start call %auto_path%\AutoCancleHirePurchase.bat
start call %auto_path%\AutoCancleRent.bat

endlocal
rem pause