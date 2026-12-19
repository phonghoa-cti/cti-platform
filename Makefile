# Stack OpenCTI demo (project phonghoa-f01-demo): lõi + connector MITRE. Cần deploy/demo/.env (sao từ .env.example).
COMPOSE = docker compose --env-file deploy/demo/.env -f deploy/demo/compose.yml -f deploy/demo/compose.mitre.yml

test:
	pytest -q

lint:
	ruff check . && ruff format --check .

config:
	$(COMPOSE) config --quiet

up:
	$(COMPOSE) up -d

down:
	$(COMPOSE) down

smoke:
	bash scripts/smoke_opencti.sh
