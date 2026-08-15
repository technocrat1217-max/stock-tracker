@echo off
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)

call venv\Scripts\activate.bat
pip install -r requirements.txt

echo.
echo Setup complete. To run the app:
echo   venv\Scripts\activate
echo   streamlit run app.py
