# ================================
# OpenSearch 환경 변수 설정 가이드
# ================================

## 🔧 .env 파일 설정 방법

### ✅ 올바른 설정 (로컬 개발 - 권장)

```bash
# .env 파일 내용

# OpenAI API Key
OPENAI_API_KEY=sk-proj-xxxxxxxxxxxxxxxxxxxxx

# OpenSearch - 로컬 Docker
OPENSEARCH_URL=http://localhost:9200
```

### ❌ 잘못된 설정 (플레이스홀더)

```bash
# 이렇게 하면 안 됨!
OPENSEARCH_URL=https://search-your-domain.ap-northeast-2.es.amazonaws.com
OPENSEARCH_URL=your-opensearch-endpoint.amazonaws.com
```

---

## 🚀 빠른 시작 (로컬 OpenSearch)

### 1단계: Docker로 OpenSearch 실행

```bash
docker run -d \
  -p 9200:9200 -p 9600:9600 \
  -e "discovery.type=single-node" \
  -e "DISABLE_SECURITY_PLUGIN=true" \
  --name opensearch \
  opensearchproject/opensearch:2.11.0
```

### 2단계: .env 파일 수정

`backend/.env` 파일에 다음 내용 추가:

```bash
OPENAI_API_KEY=sk-your-actual-key
OPENSEARCH_URL=http://localhost:9200
```

### 3단계: 연결 테스트

```bash
curl http://localhost:9200
```

응답이 오면 성공!

### 4단계: 서버 재시작

```bash
# Poetry 환경에서
python main.py
# 또는
uvicorn main:app --reload
```

---

## 🌐 AWS OpenSearch 사용 시

### .env 설정 (Basic Auth)

```bash
OPENAI_API_KEY=sk-your-actual-key
OPENSEARCH_URL=https://search-my-actual-domain-12345.ap-northeast-2.es.amazonaws.com
OPENSEARCH_USER=admin
OPENSEARCH_PASSWORD=MySecurePassword123!
```

### .env 설정 (IAM Auth)

```bash
OPENAI_API_KEY=sk-your-actual-key
OPENSEARCH_URL=https://search-my-actual-domain-12345.ap-northeast-2.es.amazonaws.com
AWS_REGION=ap-northeast-2
```

---

## 🔍 문제 해결

### 에러: "OPENSEARCH_URL contains placeholder value"

**원인**: `.env` 파일에 예시 URL이 들어있음

**해결**: 실제 OpenSearch URL로 변경
- 로컬: `http://localhost:9200`
- AWS: 실제 엔드포인트 URL 사용

### 에러: "Connection refused"

**원인**: OpenSearch가 실행되지 않음

**해결**:
```bash
# OpenSearch 상태 확인
docker ps | grep opensearch

# 없으면 실행
docker run -d -p 9200:9200 -e "discovery.type=single-node" -e "DISABLE_SECURITY_PLUGIN=true" --name opensearch opensearchproject/opensearch:2.11.0
```

---

## 📝 .env 파일 전체 템플릿

```bash
# OpenAI
OPENAI_API_KEY=sk-your-actual-key-here

# OpenSearch (로컬)
OPENSEARCH_URL=http://localhost:9200

# Atlassian (선택)
ATLASSIAN_EMAIL=your-email@company.com
ATLASSIAN_API_TOKEN=your-token
```

---

## ✅ 설정 완료 확인

```bash
# 터미널에서 실행
cd backend
python -c "from opensearch_client import OpenSearchClient; print('✅ 연결 성공!')"
```

성공하면 서버를 실행하세요! 🎉

