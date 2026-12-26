@echo off
:: ตรวจสอบและบังคับขอสิทธิ์ Administrator อัตโนมัติ
>nul 2>&1 "%SYSTEMROOT%\system32\cacls.exe" "%SYSTEMROOT%\system32\config\system"
if '%errorlevel%' NEQ '0' (
    goto UACPrompt
) else ( goto GotAdmin )

:UACPrompt
echo Set UAC = CreateObject("Shell.Application") > "%temp%\getadmin.vbs"
echo UAC.ShellExecute "%~s0", "", "", "runas", 1 >> "%temp%\getadmin.vbs"
"%temp%\getadmin.vbs"
exit /B

:GotAdmin
if exist "%temp%\getadmin.vbs" ( del "%temp%\getadmin.vbs" )
pushd "%CD%"
CD /D "%~dp0"

:: เปลี่ยน "IPv4.exe" เป็นชื่อไฟล์ .exe ของคุณ (หรือใส่ path เต็มถ้าอยู่คนละโฟลเดอร์)
start "" "IPv4.exe"
exit