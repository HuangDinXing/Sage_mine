.PHONY: help dev prod build-dev build-prod up-dev up-prod down logs clean

help:
	@echo "Available commands:"
	@echo "  make dev          - Start development environment"
	@echo "  make prod         - Start production environment"
	@echo "  make build-dev    - Build development images"
	@echo "  make build-prod   - Build production images"
	@echo "  make up-dev       - Start dev containers (detached)"
	@echo "  make up-prod      - Start prod containers (detached)"
	@echo "  make down         - Stop all containers"
	@echo "  make logs         - Show logs"
	@echo "  make clean        - Remove all containers, volumes, and images"
	@echo "  make gpu-check    - Check GPU status in backend container"

dev:
	docker compose -f compose.dev.yaml up --build

prod:
	docker compose -f compose.prod.yaml up -d --build

build-dev:
	docker compose -f compose.dev.yaml build

build-prod:
	docker compose -f compose.prod.yaml build

up-dev:
	docker compose -f compose.dev.yaml up -d

up-prod:
	docker compose -f compose.prod.yaml up -d

down:
	docker compose -f compose.dev.yaml down || true
	docker compose -f compose.prod.yaml down || true

logs:
	docker compose -f compose.dev.yaml logs -f || docker compose -f compose.prod.yaml logs -f

clean:
	docker compose -f compose.dev.yaml down -v --rmi all || true
	docker compose -f compose.prod.yaml down -v --rmi all || true

gpu-check:
	docker compose -f compose.dev.yaml exec backend check-gpu || docker compose -f compose.prod.yaml exec backend python3 -c "import torch; print(f'CUDA available: {torch.cuda.is_available()}')"
