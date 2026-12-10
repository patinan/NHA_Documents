@echo off
setlocal

set auto_path=D:\autoprocess\AutoProcessDM\aid\run_10

start call %auto_path%\AutoProcessCancelAidDM_01.bat
start call %auto_path%\AutoProcessCancelAidDM_02.bat
start call %auto_path%\AutoProcessCancelAidDM_03.bat
start call %auto_path%\AutoProcessCancelAidDM_04.bat
start call %auto_path%\AutoProcessCancelAidDM_05.bat
start call %auto_path%\AutoProcessCancelAidDM_06.bat
start call %auto_path%\AutoProcessCancelAidDM_07.bat
start call %auto_path%\AutoProcessCancelAidDM_08.bat
start call %auto_path%\AutoProcessCancelAidDM_09.bat
start call %auto_path%\AutoProcessCancelAidDM_10.bat

endlocal
rem pause