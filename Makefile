makemigrations:
	docker compose exec web uv run python manage.py makemigrations
migrate:
	docker compose exec web uv run python manage.py migrate
admin:
	docker compose exec web uv run python manage.py createsuperuser
py:
	docker compose exec -it web uv run python manage.py shell_plus

tests:
	docker compose exec web uv run pytest

website:
# LINK - http://localhost:4321/
	npm run dev

deploy:
	cd frontend && rm -rf dist .astro && npm run build && npx wrangler pages deploy dist --project-name codebetterthanever --commit-dirty=true