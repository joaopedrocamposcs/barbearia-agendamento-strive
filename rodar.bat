@echo off
rem Joao Barbearia - liga o servidor com dois cliques (Windows).
rem Cria o ambiente virtual e o .env se nao existirem, instala as
rem dependencias, liga o servidor e abre http://127.0.0.1:8000/
cd /d %~dp0
if not exist .venv (
    python -m venv .venv
)
if not exist .env (
    copy .env.example .env >nul
    echo Arquivo .env criado. Sem token, o Pix roda em sandbox simulado.
    echo Com token de staging, cole ele em JUNTOS_SE_FAZ_API_TOKEN no .env.
)
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
start "Joao Barbearia - servidor" python -m uvicorn backend.main:app --reload
timeout /t 3 /nobreak >nul
start "" http://127.0.0.1:8000/
echo Servidor ligado em http://127.0.0.1:8000/ - nao feche a janela do servidor.
pause
