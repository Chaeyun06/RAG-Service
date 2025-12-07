.PHONY: help build up down logs restart clean dev prod

# 기본 타겟
help:
	@echo "RAG Cursor Docker 명령어"
	@echo ""
	@echo "사용법:"
	@echo "  make [command]"
	@echo ""
	@echo "Commands:"
	@echo "  build       - 모든 Docker 이미지 빌드"
	@echo "  up          - 서비스 시작 (프로덕션)"
	@echo "  dev         - 개발 모드로 서비스 시작"
	@echo "  down        - 서비스 중지 및 컨테이너 제거"
	@echo "  restart     - 서비스 재시작"
	@echo "  logs        - 모든 서비스 로그 보기"
	@echo "  logs-be     - Backend 로그만 보기"
	@echo "  logs-fe     - Frontend 로그만 보기"
	@echo "  clean       - 모든 컨테이너, 볼륨, 이미지 제거"
	@echo "  ps          - 실행 중인 컨테이너 확인"
	@echo "  shell-be    - Backend 컨테이너 접속"
	@echo "  shell-fe    - Frontend 컨테이너 접속"
	@echo "  health      - 헬스체크 실행"

# 이미지 빌드
build:
	docker-compose build

# 프로덕션 모드 실행
up:
	docker-compose up -d

# 개발 모드 실행
dev:
	docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

# 서비스 중지
down:
	docker-compose down

# 서비스 재시작
restart:
	docker-compose restart

# 로그 보기
logs:
	docker-compose logs -f

logs-be:
	docker-compose logs -f backend

logs-fe:
	docker-compose logs -f frontend

logs-os:
	docker-compose logs -f opensearch

# 실행 중인 컨테이너 확인
ps:
	docker-compose ps

# Backend 컨테이너 접속
shell-be:
	docker-compose exec backend bash

# Frontend 컨테이너 접속
shell-fe:
	docker-compose exec frontend sh

# OpenSearch 컨테이너 접속
shell-os:
	docker-compose exec opensearch bash

# 헬스체크
health:
	@echo "=== Backend Health ==="
	@curl -s http://localhost:8000/api/health | python3 -m json.tool || echo "Backend is not responding"
	@echo ""
	@echo "=== OpenSearch Health ==="
	@curl -s http://localhost:9200/_cluster/health | python3 -m json.tool || echo "OpenSearch is not responding"
	@echo ""
	@echo "=== Frontend Health ==="
	@curl -s -o /dev/null -w "Status: %{http_code}\n" http://localhost/ || echo "Frontend is not responding"

# 완전 정리 (데이터 포함)
clean:
	docker-compose down -v
	docker system prune -af

# 빌드 캐시 없이 재빌드
rebuild:
	docker-compose build --no-cache

# 백업
backup:
	@mkdir -p ./backups
	docker run --rm -v rag-corsor_opensearch-data:/data \
		-v $(PWD)/backups:/backup alpine \
		tar czf /backup/opensearch-backup-$$(date +%Y%m%d-%H%M%S).tar.gz /data
	@echo "Backup completed: ./backups/opensearch-backup-$$(date +%Y%m%d-%H%M%S).tar.gz"

# 프로덕션 배포 (예시)
deploy-prod:
	docker-compose -f docker-compose.yml up -d --build

# 환경 변수 확인
check-env:
	@echo "Checking environment variables..."
	@test -f .env && echo "✓ .env file exists" || echo "✗ .env file not found - copy .env.example to .env"
	@test -n "$$OPENAI_API_KEY" && echo "✓ OPENAI_API_KEY is set" || echo "✗ OPENAI_API_KEY is not set"
	@echo ""
	@echo "Run 'cp .env.example .env' and edit .env file with your credentials"

