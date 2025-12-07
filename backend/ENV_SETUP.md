# 📝 환경 변수 설정 가이드

이 파일은 `.env.example`을 복사하여 `.env` 파일을 만들고 실제 값을 입력하세요.

```bash
cp .env.example .env
```

## 필수 환경 변수

### 1. OpenAI API Key (필수)
```bash
OPENAI_API_KEY=sk-your-actual-openai-api-key
```

### 2. OpenSearch 설정 (필수)

#### Option A: AWS OpenSearch Service + Basic Auth
```bash
OPENSEARCH_URL=https://search-your-domain.ap-northeast-2.es.amazonaws.com
OPENSEARCH_USER=admin
OPENSEARCH_PASSWORD=YourSecurePassword123!
```

#### Option B: AWS OpenSearch Service + IAM Auth (권장)
```bash
OPENSEARCH_URL=https://search-your-domain.ap-northeast-2.es.amazonaws.com
AWS_REGION=ap-northeast-2
# OPENSEARCH_USER와 OPENSEARCH_PASSWORD는 불필요
# ~/.aws/credentials에 AWS 자격증명 필요
```

#### Option C: 로컬 Docker OpenSearch (개발용)
```bash
OPENSEARCH_URL=http://localhost:9200
# 보안 비활성화 시 USER/PASSWORD 불필요
```

### 3. Atlassian API (선택)
```bash
ATLASSIAN_EMAIL=your-email@company.com
ATLASSIAN_API_TOKEN=your-atlassian-api-token
```

## OpenSearch 로컬 설치 (Docker)

개발 환경에서 로컬 OpenSearch를 실행하려면:

```bash
docker run -d \
  -p 9200:9200 -p 9600:9600 \
  -e "discovery.type=single-node" \
  -e "DISABLE_SECURITY_PLUGIN=true" \
  --name opensearch \
  opensearchproject/opensearch:2.11.0
```

또는 `docker-compose.yml` 사용:

```yaml
version: '3'
services:
  opensearch:
    image: opensearchproject/opensearch:2.11.0
    environment:
      - discovery.type=single-node
      - DISABLE_SECURITY_PLUGIN=true
    ports:
      - "9200:9200"
      - "9600:9600"
```

실행: `docker-compose up -d`

## AWS OpenSearch Service 설정

1. AWS Console에서 OpenSearch 도메인 생성
2. 엔드포인트 확인 (예: `https://search-...amazonaws.com`)
3. 접근 정책 설정:
   - Fine-grained access control (Master user 생성)
   - 또는 IAM 기반 인증

4. `.env`에 설정 추가

## 환경 변수 우선순위

1. `.env` 파일의 값
2. 시스템 환경 변수
3. 기본값 (코드에서 정의)

## 보안 주의사항

⚠️ `.env` 파일은 절대 Git에 커밋하지 마세요!
- `.gitignore`에 `.env` 추가됨
- `.env.example`만 공유하세요

