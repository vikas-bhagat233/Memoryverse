.PHONY: env up down logs test test-mcp frontend-build seed bench
env:            ## create .env with random secrets (does not overwrite)
	@test -f .env || (cp .env.example .env && python3 -c "import secrets,re;s=open('.env').read();s=s.replace('JWT_SECRET= ','JWT_SECRET='+secrets.token_urlsafe(48)+' ',1).replace('CHANGE_ME',secrets.token_urlsafe(18).replace('-','x').replace('_','y'));open('.env','w').write(s)" && echo ".env created")
up: env
	docker compose up --build -d
down:
	docker compose down
logs:
	docker compose logs -f --tail=100
test:
	cd backend && python -m pytest -q
test-mcp:
	cd mcp-server && python -m pytest -q
frontend-build:
	cd frontend && npm ci && npm run build
seed:
	python scripts/seed_demo.py
bench:
	python scripts/run_benchmark.py --repeats 3
