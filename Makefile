SHELL := /bin/bash

.PHONY: up down logs ps test smoke

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=200

ps:
	docker compose ps

test:
	pytest -q

smoke:
	bash scripts/smoke_test.sh
