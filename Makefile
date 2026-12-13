lint:
	uv run ruff check .

format:
	uv run ruff format .

run:
	uv run python manage.py runserver 8001

worker:
	uv run celery -A config worker -l info

beat:
	uv run celery -A config beat -l info