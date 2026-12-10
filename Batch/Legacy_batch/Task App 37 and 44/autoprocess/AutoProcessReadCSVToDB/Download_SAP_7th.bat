
@echo off
echo user usrsas > ftpcmd.dat
echo eis2011>> ftpcmd.dat
echo cd /usr/sap/trans/ABAP/EIS2>>ftpcmd.dat
echo lcd D:\autoprocess\AutoProcessReadCSVToDB\csv>>ftpcmd.dat
echo bin>> ftpcmd.dat
echo prompt>>ftpcmd.dat

echo mget EX_F_AR_Close_account_AR.csv>> ftpcmd.dat
echo mget EX_F_AR_APPROVED_BAD_DEBT_AR.csv>>ftpcmd.dat

echo quit>> ftpcmd.dat
C:\Windows\System32\ftp -n -s:ftpcmd.dat 192.168.142.30
del ftpcmd.dat
