@echo off
if exist "%SystemRoot%\SysWOW64\mshta.exe" (
 start "" "%SystemRoot%\SysWOW64\mshta.exe" "%~dp0..\sources\reports.hta"
) else (
 start "" "%SystemRoot%\System32\mshta.exe" "%~dp0..\sources\reports.hta"
)
