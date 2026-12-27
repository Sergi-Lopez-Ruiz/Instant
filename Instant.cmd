@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "INSTANT_ROOT=%~dp0"
set "RESULT=1"
pushd "%SystemRoot%\System32" || exit /b 1
set "MODE=--local"
if /i "%~1"=="--check" set "MODE=--check"
if /i "%~1"=="--publish" set "MODE=--publish"
echo === Instant ===
if "%MODE%"=="--local" echo Claves locales. No se enviaran a GitHub.
if "%MODE%"=="--publish" echo Preparar la firma y la publicacion en GitHub.
if not exist "%INSTANT_ROOT%scripts\signing.py" (
    echo Falta scripts\signing.py. Extrae la carpeta completa del repositorio.
    goto finish
)
call :python
if defined PYTHON_EXE goto run
echo Falta Python 3.9 o posterior.
if /i "%~1"=="--check" goto finish
where.exe winget.exe >nul 2>&1
if errorlevel 1 goto missing
choice.exe /C SN /N /M "Instalar Python 3.13 con WinGet? [S/N] "
if not "%errorlevel%"=="1" goto finish
winget.exe install --id Python.Python.3.13 --exact --source winget
call :python
if defined PYTHON_EXE goto run
:missing
echo Instala Python desde https://www.python.org/downloads/windows/
echo Si ya lo instalaste, vuelve a abrir Instant.cmd.
goto finish

:run
"%PYTHON_EXE%" %PYTHON_FLAGS% -I "%INSTANT_ROOT%scripts\signing.py" %MODE%
set "RESULT=%errorlevel%"
:finish
popd
if not "%RESULT%"=="0" echo El proceso no se ha completado. Revisa el mensaje anterior.
if /i not "%~1"=="--check" pause
exit /b %RESULT%

:python
set "PYTHON_EXE="
set "PYTHON_FLAGS="
for /f "delims=" %%P in ('where.exe py.exe 2^>nul') do if not defined PYTHON_EXE call :try "%%P" -3
for /f "delims=" %%P in ('where.exe python.exe 2^>nul ^| findstr.exe /i /v /l "WindowsApps"') do if not defined PYTHON_EXE call :try "%%P"
for %%P in ("%LocalAppData%\Programs\Python\Python313\python.exe" "%ProgramFiles%\Python313\python.exe" "%SystemRoot%\py.exe") do if not defined PYTHON_EXE if exist "%%~P" call :try "%%~P"
exit /b

:try
"%~1" %2 -I -c "import sys; sys.exit(sys.version_info[:2] < (3,9))" >nul 2>&1
if errorlevel 1 exit /b
set "PYTHON_EXE=%~1"
set "PYTHON_FLAGS=%2"
exit /b 0
