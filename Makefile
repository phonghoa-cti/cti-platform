# Stack OpenCTI demo (project phonghoa-f01-demo): lõi + connector MITRE + CISA KEV. Cần deploy/demo/.env (sao từ .env.example).
COMPOSE = docker compose --env-file deploy/demo/.env -f deploy/demo/compose.yml -f deploy/demo/compose.mitre.yml -f deploy/demo/compose.kev.yml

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

# Smoke đầu-cuối: GHI dữ liệu vào OpenCTI lab (scheduler --publish), chỉ chạy trên lab.
smoke-e2e:
	SMOKE_E2E=1 bash scripts/smoke_opencti.sh

# Demo portal trên ảnh chụp F07 thật, chỉ loopback (docs/huong-dan/chay-lab-dau-cuoi.md, mục 7).
PYTHON ?= .venv/bin/python
SNAPSHOT ?= data/f07-snapshot.json
CVE_FEED ?= data/cve-feed.json
VAI ?= analyst

demo-portal:
	$(PYTHON) scripts/chay_portal.py --snapshot $(SNAPSHOT) --cve-feed $(CVE_FEED) --vai $(VAI)

smoke-demo-portal:
	$(PYTHON) scripts/chay_portal.py --smoke
