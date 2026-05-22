@echo off
cd backend
python -m pip install --prefer-binary -r requirements.txt
uvicorn main:app --reload --port 8000
