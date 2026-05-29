@echo off
REM Evita exibir cada comando executado, deixando a janela mais limpa.
setlocal
REM Isola variaveis deste script para nao alterar o ambiente global do Windows.

REM Captura a pasta onde este .bat esta salvo, que deve ser a raiz do projeto.
set "PROJECT_DIR=%~dp0"
REM Remove a barra final para evitar caminhos duplicados em comandos posteriores.
if "%PROJECT_DIR:~-1%"=="\" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"
REM Define o Python esperado dentro do ambiente virtual local.
set "PYTHON_EXE=%PROJECT_DIR%\.venv\Scripts\python.exe"

REM Impede iniciar a aplicacao sem ambiente virtual criado.
if not exist "%PYTHON_EXE%" (
  echo Ambiente virtual nao encontrado em:
  echo %PYTHON_EXE%
  echo.
  echo Crie a .venv e instale as dependencias antes de iniciar a aplicacao.
  pause
  exit /b 1
)

REM Abre uma janela PowerShell ja posicionada no projeto e sobe o Uvicorn em modo reload.
start "Buscador de Vagas Remotas" powershell.exe -NoLogo -NoExit -ExecutionPolicy Bypass -Command "Set-Location -LiteralPath '%PROJECT_DIR%'; & '%PYTHON_EXE%' -m uvicorn app.main:app --reload"

REM Finaliza o escopo local das variaveis criadas acima.
endlocal
