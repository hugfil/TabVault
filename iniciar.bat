@echo off
rem TabVault - arranque (a partir do codigo) com um clique (Windows)
cd /d "%~dp0"
title TabVault - servidor (fechar esta janela para parar)

set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY (
    python --version >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo.
    echo  Nao encontrei o Python neste PC.
    echo  Instala o Python 3 em https://www.python.org/downloads/
    echo  e marca a opcao "Add python.exe to PATH" durante a instalacao.
    echo  Depois volta a fazer duplo clique em iniciar.bat
    echo.
    start "" https://www.python.org/downloads/
    pause
    exit /b 1
)

rem pypdf e opcional: permite pesquisar o texto dentro dos PDFs
%PY% -c "import pypdf" >nul 2>nul
if errorlevel 1 (
    echo A instalar o pypdf ^(so da primeira vez, opcional^)...
    %PY% -m pip install --user --quiet --disable-pip-version-check pypdf
)

%PY% app\server.py --abrir
echo.
echo O servidor parou.
pause
