@echo off
setlocal

set auto_path=D:\autoprocess\AutoProcessReadCSVToDB

start call %auto_path%\AutoProcessReadCSVToCloseAccountTable.bat
start call %auto_path%\AutoProcessReadCSVToApprovedBadDEBT.bat

endlocal
rem pause