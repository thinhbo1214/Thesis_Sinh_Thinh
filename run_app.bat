@echo off
REM Mo giao dien DSS phan bo uu dai (Streamlit) tai http://localhost:8501
REM Can chay truoc: .venv\Scripts\python -m src.run_all  (tao data/processed/app/)
cd /d "%~dp0"
if not exist ".venv\Scripts\streamlit.exe" (
  echo Chua cai moi truong. Chay: python -m venv .venv ^&^& .venv\Scripts\python -m pip install -r requirements.txt
  pause
  exit /b 1
)
".venv\Scripts\streamlit.exe" run app\streamlit_app.py
