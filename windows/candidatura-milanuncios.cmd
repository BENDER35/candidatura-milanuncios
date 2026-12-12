@echo off
rem Lanzador Windows para Spontaneous Applications — Milanuncios (delega en el .ps1 de esta carpeta)
setlocal
powershell -ExecutionPolicy Bypass -File "%~dp0candidatura-milanuncios.ps1" %*
exit /b %ERRORLEVEL%
