@echo off
if exist "%SystemRoot%\SysWOW64\cscript.exe" (
 "%SystemRoot%\SysWOW64\cscript.exe" //nologo "%~dp0..\..\..\core\diagnose.js" "%~dp0.."
) else (
 "%SystemRoot%\System32\cscript.exe" //nologo "%~dp0..\..\..\core\diagnose.js" "%~dp0.."
)
pause
