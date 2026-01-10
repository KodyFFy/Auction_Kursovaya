# Запуск Frontend

1.  Скачать и установить node.js
2.  Выполнить в терминале   
    `cd frontend`  
    `npm install`  
    `npm run dev`

# Запуск Backend

1.  Скачать python 3.14
2.  Установить зависимтости из файла req.txt
    `cd backend`
    `pip install -r req.txt` для pip
    `uv add -r req.txt` для uv
3.  Запустить backend
    `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` из под .venv / питона
    `uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` из под uv