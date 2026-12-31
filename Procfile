web: sh -c "gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 1 --timeout 600 --access-logfile - --error-logfile - app:app"
worker: python bot.py
