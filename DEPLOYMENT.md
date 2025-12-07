# 배포 가이드

## 📦 Docker Hub에 이미지 업로드하기

### 1. 준비사항

1. **Docker Hub 계정 생성**
   - https://hub.docker.com 에서 계정 생성
   - 사용자명을 기억해두세요 (예: `myusername`)

2. **스크립트 실행 권한 부여**
   ```bash
   chmod +x build-and-push.sh
   ```

### 2. 이미지 빌드 및 업로드

```bash
# 방법 1: 스크립트 사용 (권장)
./build-and-push.sh YOUR_DOCKER_USERNAME 1.0.0

# 예시
./build-and-push.sh johndoe 1.0.0
```

스크립트가 자동으로:
1. Docker Hub에 로그인
2. Backend 이미지 빌드
3. Frontend 이미지 빌드
4. 두 이미지를 Docker Hub에 업로드

### 3. 수동으로 업로드하기

스크립트를 사용하지 않으려면:

```bash
# 1. Docker Hub 로그인
docker login

# 2. Backend 이미지 빌드
docker build -t YOUR_USERNAME/rag-backend:1.0.0 ./backend
docker build -t YOUR_USERNAME/rag-backend:latest ./backend

# 3. Frontend 이미지 빌드
docker build -t YOUR_USERNAME/rag-frontend:1.0.0 ./frontend
docker build -t YOUR_USERNAME/rag-frontend:latest ./frontend

# 4. 이미지 푸시
docker push YOUR_USERNAME/rag-backend:1.0.0
docker push YOUR_USERNAME/rag-backend:latest
docker push YOUR_USERNAME/rag-frontend:1.0.0
docker push YOUR_USERNAME/rag-frontend:latest
```

## 🚀 다른 서버에 배포하기

### 1. 서버에 필요한 파일 복사

배포 대상 서버에 다음 파일들을 복사:

```bash
# 로컬에서 압축
tar -czf deploy-package.tar.gz \
  docker-compose.prod.yml \
  .env.example

# 서버로 전송 (예: scp)
scp deploy-package.tar.gz user@server:/path/to/deploy/

# 서버에서 압축 해제
ssh user@server
cd /path/to/deploy
tar -xzf deploy-package.tar.gz
```

또는 필수 파일만:
- `docker-compose.prod.yml`
- `.env.example` (참고용)

### 2. 서버에서 설정

```bash
# 1. Docker 설치 확인
docker --version
docker-compose --version

# 2. 환경 변수 설정
cp .env.example .env
nano .env  # 실제 값으로 수정

# 3. docker-compose.prod.yml 수정
nano docker-compose.prod.yml
# YOUR_DOCKER_USERNAME을 실제 Docker Hub 사용자명으로 변경
# 예: myusername/rag-backend:latest
```

### 3. 배포 실행

```bash
# 이미지 다운로드 및 실행
docker-compose -f docker-compose.prod.yml pull
docker-compose -f docker-compose.prod.yml up -d

# 로그 확인
docker-compose -f docker-compose.prod.yml logs -f

# 상태 확인
docker-compose -f docker-compose.prod.yml ps
```

### 4. 헬스체크

```bash
# Backend 확인
curl http://YOUR_SERVER_IP:8000/api/health

# Frontend 확인
curl http://YOUR_SERVER_IP/
```

## ☁️ 클라우드 플랫폼 배포

### AWS ECS/ECR

```bash
# 1. ECR 로그인
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin \
  123456789.dkr.ecr.us-east-1.amazonaws.com

# 2. 이미지 태그 변경
docker tag rag-backend:latest \
  123456789.dkr.ecr.us-east-1.amazonaws.com/rag-backend:latest

# 3. ECR에 푸시
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/rag-backend:latest

# 4. ECS Task Definition 생성 및 서비스 배포
# (AWS Console 또는 CLI 사용)
```

### Google Cloud Platform (GCP)

```bash
# 1. GCP 인증
gcloud auth configure-docker

# 2. 이미지 태그 변경
docker tag rag-backend:latest \
  gcr.io/YOUR_PROJECT_ID/rag-backend:latest

# 3. GCR에 푸시
docker push gcr.io/YOUR_PROJECT_ID/rag-backend:latest

# 4. Cloud Run 배포
gcloud run deploy rag-backend \
  --image gcr.io/YOUR_PROJECT_ID/rag-backend:latest \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated
```

### Azure Container Registry (ACR)

```bash
# 1. ACR 로그인
az acr login --name myregistry

# 2. 이미지 태그 변경
docker tag rag-backend:latest \
  myregistry.azurecr.io/rag-backend:latest

# 3. ACR에 푸시
docker push myregistry.azurecr.io/rag-backend:latest

# 4. Azure Container Instances 배포
az container create \
  --resource-group myResourceGroup \
  --name rag-backend \
  --image myregistry.azurecr.io/rag-backend:latest \
  --dns-name-label rag-backend \
  --ports 8000
```

### DigitalOcean App Platform

```bash
# 1. Docker Hub 이미지 사용
# DigitalOcean Console에서:
# - App 생성
# - Docker Hub 이미지 선택
# - YOUR_USERNAME/rag-backend:latest 입력
# - 환경 변수 설정
# - 배포
```

## 🔄 업데이트 배포

### 로컬에서 새 버전 빌드 및 업로드

```bash
# 새 버전으로 빌드 및 푸시
./build-and-push.sh YOUR_DOCKER_USERNAME 1.1.0
```

### 서버에서 업데이트

```bash
# 1. 새 이미지 다운로드
docker-compose -f docker-compose.prod.yml pull

# 2. 서비스 재시작 (다운타임 최소화)
docker-compose -f docker-compose.prod.yml up -d

# 3. 오래된 이미지 정리
docker image prune -f
```

### 롤백 (이전 버전으로 되돌리기)

```bash
# docker-compose.prod.yml에서 버전 변경
# 예: latest -> 1.0.0

nano docker-compose.prod.yml
# image: YOUR_USERNAME/rag-backend:1.0.0 로 변경

# 재배포
docker-compose -f docker-compose.prod.yml pull
docker-compose -f docker-compose.prod.yml up -d
```

## 🔐 보안 고려사항

### 1. 환경 변수 보안

```bash
# .env 파일 권한 설정
chmod 600 .env

# Git에 절대 커밋하지 않기
echo ".env" >> .gitignore
```

### 2. OpenSearch 보안 활성화

```yaml
# docker-compose.prod.yml 수정
opensearch:
  environment:
    - DISABLE_SECURITY_PLUGIN=false
    - OPENSEARCH_INITIAL_ADMIN_PASSWORD=StrongPassword123!
```

### 3. HTTPS 설정 (Nginx + Let's Encrypt)

```bash
# Certbot 사용
docker run -it --rm \
  -v /etc/letsencrypt:/etc/letsencrypt \
  -v /var/www/certbot:/var/www/certbot \
  certbot/certbot certonly --webroot \
  -w /var/www/certbot \
  -d yourdomain.com
```

### 4. 방화벽 설정

```bash
# UFW 사용 (Ubuntu)
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8000/tcp  # Backend (개발용만, 프로덕션에서는 막기)
sudo ufw enable
```

## 📊 모니터링

### 로그 수집

```bash
# 로그를 파일로 저장
docker-compose -f docker-compose.prod.yml logs -f > logs/app.log

# 특정 시간 이후 로그
docker-compose -f docker-compose.prod.yml logs --since 2h

# 마지막 100줄
docker-compose -f docker-compose.prod.yml logs --tail 100
```

### 리소스 모니터링

```bash
# 실시간 리소스 사용량
docker stats

# Prometheus + Grafana 설정 (고급)
# docker-compose-monitoring.yml 참조
```

## 🔧 트러블슈팅

### 이미지 업로드 실패

```bash
# Docker Hub 로그인 확인
docker login

# 네트워크 확인
ping hub.docker.com

# 이미지 크기 확인 (너무 크면 업로드 느림)
docker images | grep rag
```

### 배포 서버에서 이미지 다운로드 실패

```bash
# 이미지가 public인지 확인
# Docker Hub에서 Repository 설정 확인

# 수동으로 pull 시도
docker pull YOUR_USERNAME/rag-backend:latest

# 로그 확인
docker-compose -f docker-compose.prod.yml logs
```

### 서비스가 시작되지 않음

```bash
# 상태 확인
docker-compose -f docker-compose.prod.yml ps

# 특정 서비스 로그 확인
docker-compose -f docker-compose.prod.yml logs backend

# 컨테이너 내부 확인
docker-compose -f docker-compose.prod.yml exec backend bash
```

## 📝 체크리스트

### 배포 전 체크리스트

- [ ] `.env` 파일에 모든 필수 환경 변수 설정
- [ ] Docker Hub 계정 생성 및 로그인
- [ ] 이미지 빌드 테스트 완료
- [ ] 로컬에서 docker-compose로 실행 테스트
- [ ] API 엔드포인트 테스트

### 배포 후 체크리스트

- [ ] 서버에서 모든 컨테이너 정상 실행 확인
- [ ] 헬스체크 API 응답 확인
- [ ] Frontend 접속 확인
- [ ] 로그에 에러 없는지 확인
- [ ] 데이터 볼륨 백업 설정
- [ ] 모니터링 및 알림 설정

## 🆘 도움이 필요하면

- [Docker 문서](https://docs.docker.com/)
- [Docker Hub 가이드](https://docs.docker.com/docker-hub/)
- [FastAPI 배포](https://fastapi.tiangolo.com/deployment/)
- GitHub Issues에 질문하기

