@echo off
setlocal

set "PROJECT_DIR=%~dp0"
if "%PROJECT_DIR:~-1%"=="\" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"
set "PYTHON_EXE=%PROJECT_DIR%\.venv\Scripts\python.exe"

if not exist "%PYTHON_EXE%" (
  echo Ambiente virtual nao encontrado em:
  echo %PYTHON_EXE%
  echo.
  echo Crie a .venv e instale as dependencias antes de iniciar a aplicacao.
  pause
  exit /b 1
)

start "Buscador de Vagas Remotas" powershell.exe -NoLogo -NoExit -ExecutionPolicy Bypass -Command "Set-Location -LiteralPath '%PROJECT_DIR%'; & '%PYTHON_EXE%' -m uvicorn app.main:app --reload"

endlocal
