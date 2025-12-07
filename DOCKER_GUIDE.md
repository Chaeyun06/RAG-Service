# Docker 가이드

## 🐳 Docker로 프로젝트 실행하기

### 사전 준비

1. **Docker 및 Docker Compose 설치**
   - [Docker Desktop](https://www.docker.com/products/docker-desktop) 설치 (Mac/Windows)
   - Linux: Docker Engine과 Docker Compose 플러그인 설치

2. **환경 변수 설정**
   ```bash
   # .env.example을 복사하여 .env 파일 생성
   cp .env.example .env
   
   # .env 파일을 열어서 필수 값 입력
   # 최소한 OPENAI_API_KEY는 반드시 설정해야 합니다
   ```

### 빠른 시작

```bash
# 모든 서비스 빌드 및 실행 (최초 실행)
docker-compose up --build

# 백그라운드에서 실행
docker-compose up -d

# 로그 확인
docker-compose logs -f

# 특정 서비스 로그만 확인
docker-compose logs -f backend
docker-compose logs -f frontend
```

### 서비스 접속

- **Frontend**: http://localhost (포트 80)
- **Backend API**: http://localhost:8000
- **API 문서**: http://localhost:8000/docs
- **OpenSearch**: http://localhost:9200
- **OpenSearch Dashboards**: http://localhost:5601

### 주요 명령어

```bash
# 서비스 중지
docker-compose stop

# 서비스 중지 및 컨테이너 제거
docker-compose down

# 볼륨까지 모두 제거 (데이터 삭제됨!)
docker-compose down -v

# 특정 서비스만 재시작
docker-compose restart backend

# 특정 서비스만 재빌드 및 실행
docker-compose up --build backend

# 실행 중인 컨테이너 확인
docker-compose ps

# 컨테이너 내부 접속
docker-compose exec backend bash
docker-compose exec frontend sh
```

### 개별 서비스 빌드

#### Backend만 빌드
```bash
cd backend
docker build -t rag-backend .
docker run -p 8000:8000 --env-file ../.env rag-backend
```

#### Frontend만 빌드
```bash
cd frontend
docker build -t rag-frontend .
docker run -p 80:80 rag-frontend
```

### 프로덕션 배포

프로덕션 환경에서는 다음 사항을 고려하세요:

1. **환경 변수 보안**
   - `.env` 파일을 Git에 절대 커밋하지 마세요
   - 프로덕션에서는 환경 변수를 시크릿 관리 도구로 관리

2. **OpenSearch 보안 설정**
   ```yaml
   # docker-compose.yml에서 OpenSearch 보안 활성화
   opensearch:
     environment:
       - DISABLE_SECURITY_PLUGIN=false
       - OPENSEARCH_INITIAL_ADMIN_PASSWORD=YourStrongPassword123!
   ```

3. **볼륨 백업**
   ```bash
   # OpenSearch 데이터 백업
   docker run --rm -v rag-corsor_opensearch-data:/data \
     -v $(pwd)/backup:/backup alpine \
     tar czf /backup/opensearch-backup-$(date +%Y%m%d).tar.gz /data
   ```

4. **리소스 제한**
   ```yaml
   # docker-compose.yml에 리소스 제한 추가
   services:
     backend:
       deploy:
         resources:
           limits:
             cpus: '2'
             memory: 2G
           reservations:
             memory: 1G
   ```

### 트러블슈팅

#### 포트 충돌
```bash
# 사용 중인 포트 확인
lsof -i :8000  # backend
lsof -i :80    # frontend
lsof -i :9200  # opensearch

# docker-compose.yml에서 포트 변경
ports:
  - "8080:80"  # 예: 80 대신 8080 사용
```

#### 메모리 부족
```bash
# Docker Desktop 메모리 할당 증가 (설정 > Resources > Memory)
# 또는 OpenSearch 메모리 제한 조정
OPENSEARCH_JAVA_OPTS=-Xms256m -Xmx256m
```

#### 컨테이너가 시작되지 않을 때
```bash
# 로그 확인
docker-compose logs backend

# 컨테이너 상태 확인
docker-compose ps

# 이미지 재빌드
docker-compose build --no-cache backend
```

#### 데이터가 초기화될 때
```bash
# 볼륨 확인
docker volume ls

# 볼륨을 유지하면서 재시작
docker-compose down  # -v 옵션 없이
docker-compose up
```

### 개발 환경 설정

개발 중에는 코드 변경이 즉시 반영되도록 설정:

```yaml
# docker-compose.dev.yml (개발용)
services:
  backend:
    volumes:
      - ./backend:/app
    command: uvicorn main:app --host 0.0.0.0 --port 8000 --reload
    
  frontend:
    volumes:
      - ./frontend:/app
      - /app/node_modules
    command: npm run dev
```

```bash
# 개발 모드로 실행
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up
```

### 성능 최적화

1. **빌드 캐시 활용**
   - Dockerfile에서 변경이 적은 레이어를 먼저 배치
   - package.json과 requirements.txt 복사를 소스 코드 복사보다 먼저 실행

2. **멀티 스테이지 빌드**
   - Frontend Dockerfile은 이미 멀티 스테이지 빌드 사용
   - 빌드 도구는 최종 이미지에 포함되지 않음

3. **이미지 크기 최적화**
   - slim/alpine 이미지 사용
   - .dockerignore로 불필요한 파일 제외

## 📊 모니터링

### 헬스체크 확인
```bash
# Backend 헬스체크
curl http://localhost:8000/api/health

# Frontend 헬스체크
curl http://localhost/

# OpenSearch 헬스체크
curl http://localhost:9200/_cluster/health
```

### 리소스 사용량 모니터링
```bash
# 실시간 리소스 사용량
docker stats

# 특정 컨테이너만
docker stats rag-backend
```

## 🚀 배포 옵션

### 클라우드 플랫폼
- **AWS**: ECS, EKS, Elastic Beanstalk
- **GCP**: Cloud Run, GKE
- **Azure**: Container Instances, AKS
- **DigitalOcean**: App Platform, Kubernetes

### 컨테이너 레지스트리
```bash
# Docker Hub에 푸시
docker tag rag-backend:latest yourusername/rag-backend:latest
docker push yourusername/rag-backend:latest

# AWS ECR
aws ecr get-login-password --region region | docker login --username AWS --password-stdin aws_account_id.dkr.ecr.region.amazonaws.com
docker tag rag-backend:latest aws_account_id.dkr.ecr.region.amazonaws.com/rag-backend:latest
docker push aws_account_id.dkr.ecr.region.amazonaws.com/rag-backend:latest
```

## 📝 참고 자료

- [Docker 공식 문서](https://docs.docker.com/)
- [Docker Compose 문서](https://docs.docker.com/compose/)
- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [Nginx Docker](https://hub.docker.com/_/nginx)
- [OpenSearch Docker](https://opensearch.org/docs/latest/install-and-configure/install-opensearch/docker/)

