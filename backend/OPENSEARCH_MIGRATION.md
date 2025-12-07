# RAG Backend - OpenSearch Migration Guide

이 문서는 백엔드를 FAISS에서 OpenSearch로 마이그레이션한 내용을 설명합니다.

## 🎯 변경 사항 요약

### 1. **의존성 추가**
- `opensearch-py`: OpenSearch Python 클라이언트
- `requests-aws4auth`: AWS IAM 인증
- `boto3`: AWS SDK (IAM 인증용)

### 2. **새로운 파일**
- `opensearch_client.py`: OpenSearch 연결 및 인덱스 관리
- `migrate_to_opensearch.py`: FAISS → OpenSearch 마이그레이션 스크립트
- `ENV_SETUP.md`: 환경 변수 설정 가이드

### 3. **수정된 파일**
- `rag_chain.py`: FAISS → OpenSearchVectorSearch로 변경
- `requirements.txt`: OpenSearch 패키지 추가

## 🚀 설치 및 설정

### Step 1: 패키지 설치

```bash
cd backend
pip install -r requirements.txt
```

### Step 2: 환경 변수 설정

`.env` 파일을 생성하고 다음 내용을 추가하세요:

```bash
# OpenAI API Key (필수)
OPENAI_API_KEY=sk-your-actual-api-key

# OpenSearch URL (필수)
OPENSEARCH_URL=https://your-opensearch-endpoint.amazonaws.com

# 인증 방식 선택:
# Option 1: Basic Auth
OPENSEARCH_USER=admin
OPENSEARCH_PASSWORD=your-password

# Option 2: AWS IAM (Basic Auth 대신 사용)
# AWS_REGION=ap-northeast-2
```

자세한 설정 방법은 `ENV_SETUP.md`를 참조하세요.

### Step 3: OpenSearch 준비

#### A. 로컬 개발 환경 (Docker)

```bash
docker run -d \
  -p 9200:9200 -p 9600:9600 \
  -e "discovery.type=single-node" \
  -e "DISABLE_SECURITY_PLUGIN=true" \
  --name opensearch \
  opensearchproject/opensearch:2.11.0
```

환경 변수 설정:
```bash
OPENSEARCH_URL=http://localhost:9200
```

#### B. AWS OpenSearch Service

1. AWS Console에서 OpenSearch 도메인 생성
2. 엔드포인트 URL 확인
3. Fine-grained access control 설정 (Master user 생성)
4. `.env`에 설정 추가

### Step 4: 마이그레이션 (선택사항)

기존 FAISS 데이터가 있다면:

```bash
python migrate_to_opensearch.py
```

이 스크립트는:
- `data/vectorstores/` 디렉토리의 모든 FAISS 인덱스를 스캔
- 각 프로젝트의 문서를 OpenSearch로 이전
- 진행 상황을 실시간으로 출력

## 📊 주요 변경 사항

### Before (FAISS)

```python
from langchain_community.vectorstores import FAISS

# 로컬 파일 시스템에 저장
vectorstore = FAISS.from_documents(docs, embeddings)
vectorstore.save_local("data/vectorstores/project-1")

# 로드
vectorstore = FAISS.load_local("data/vectorstores/project-1", embeddings)
```

### After (OpenSearch)

```python
from langchain_community.vectorstores import OpenSearchVectorSearch

# OpenSearch에 직접 저장 (자동 인덱싱)
vectorstore = OpenSearchVectorSearch(
    index_name="rag-project-1",
    embedding_function=embeddings,
    opensearch_url=os.getenv("OPENSEARCH_URL"),
    http_auth=(username, password)
)

# 문서 추가 (자동으로 임베딩 생성 및 저장)
vectorstore.add_documents(docs)
```

## 🔧 API 변경 사항

### 기존 API는 모두 동일하게 작동

프론트엔드는 변경 없이 그대로 사용 가능합니다:

- `POST /api/projects/{project_id}/sources/wiki`: Wiki 추가
- `POST /api/projects/{project_id}/query`: 질문 답변
- `GET /api/projects/{project_id}/sources`: 소스 조회

### 내부 동작 변경

1. **Wiki 추가 시**
   - 이전: FAISS 인덱스 파일 생성 (`data/vectorstores/{project_id}/`)
   - 현재: OpenSearch 인덱스 생성 (`rag-project-{project_id}`)

2. **검색 시**
   - 이전: 로컬 FAISS 파일에서 검색
   - 현재: OpenSearch API를 통한 분산 검색

3. **데이터 지속성**
   - 이전: 파일 시스템 (백업/복구 수동)
   - 현재: OpenSearch 클러스터 (자동 복제 및 백업)

## 🎯 장점

### 1. **확장성**
- 수평 확장 가능 (노드 추가)
- 대용량 데이터 처리

### 2. **동시성**
- 여러 사용자 동시 접근 가능
- Lock 문제 없음

### 3. **관리 용이성**
- AWS OpenSearch: 관리형 서비스
- 자동 백업 및 스냅샷
- 모니터링 대시보드 제공

### 4. **성능**
- 분산 인덱싱 및 검색
- 캐싱 최적화
- kNN 알고리즘 최적화 (HNSW)

## 🧪 테스트

### 1. OpenSearch 연결 확인

```bash
python -c "from opensearch_client import OpenSearchClient; client = OpenSearchClient(); print(client.health())"
```

### 2. 서버 실행

```bash
uvicorn main:app --reload
```

### 3. API 테스트

```bash
# 헬스 체크
curl http://localhost:8000/api/health

# Wiki 추가
curl -X POST http://localhost:8000/api/projects/1/sources/wiki \
  -H "Content-Type: application/json" \
  -d '{"url": "https://your-wiki-url"}'

# 질문
curl -X POST http://localhost:8000/api/projects/1/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is this about?"}'
```

## 🔍 트러블슈팅

### 1. OpenSearch 연결 실패

```
❌ Error: Connection refused
```

**해결:**
- OpenSearch가 실행 중인지 확인
- URL이 올바른지 확인 (`http://` 또는 `https://`)
- 방화벽 설정 확인

### 2. 인증 실패

```
❌ Error: 403 Forbidden
```

**해결:**
- `OPENSEARCH_USER`, `OPENSEARCH_PASSWORD` 확인
- AWS IAM 권한 확인 (IAM 사용 시)
- Fine-grained access control 설정 확인

### 3. 인덱스 생성 실패

```
❌ Error: kNN not supported
```

**해결:**
- OpenSearch 버전 확인 (1.x 이상 필요)
- kNN 플러그인 활성화 확인

### 4. 마이그레이션 실패

```
❌ Error migrating project: timeout
```

**해결:**
- 배치 크기 줄이기 (`batch_size=20`)
- 타임아웃 증가 (`timeout=60`)

## 📈 모니터링

### OpenSearch 대시보드

1. AWS Console → OpenSearch Service → 도메인 선택
2. Kibana/Dashboard URL 접속
3. Index Management에서 인덱스 확인

### CLI로 인덱스 확인

```bash
# 인덱스 목록
curl -X GET "http://localhost:9200/_cat/indices?v"

# 특정 인덱스 통계
curl -X GET "http://localhost:9200/rag-project-1/_stats"

# 문서 개수
curl -X GET "http://localhost:9200/rag-project-1/_count"
```

## 🔄 롤백 방법

OpenSearch로 전환 후 문제가 있다면:

1. **백업된 FAISS 데이터 복원**
```bash
mv data/vectorstores.backup data/vectorstores
```

2. **requirements.txt 복원**
```txt
faiss-cpu==1.7.4  # 주석 해제
# opensearch-py==2.4.2  # 주석 처리
```

3. **rag_chain.py 복원**
```bash
git checkout HEAD~1 backend/rag_chain.py
```

4. **서버 재시작**
```bash
pip install -r requirements.txt
uvicorn main:app --reload
```

## 📚 추가 리소스

- [OpenSearch 공식 문서](https://opensearch.org/docs/latest/)
- [AWS OpenSearch Service](https://aws.amazon.com/opensearch-service/)
- [LangChain OpenSearch Integration](https://python.langchain.com/docs/integrations/vectorstores/opensearch)

## 🤝 기여

문제가 발생하거나 개선 사항이 있다면 이슈를 생성해주세요.

