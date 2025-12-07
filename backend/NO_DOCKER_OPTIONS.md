# FAISS 임시 사용을 위한 간단한 설정

## Docker 없이 빠르게 테스트하려면

### 1. pyproject.toml에서 FAISS 활성화

```toml
[tool.poetry.dependencies]
# OpenSearch 주석 처리
# opensearch-py = "^2.4.2"
# requests-aws4auth = "^1.2.3"
# boto3 = "^1.34.34"

# FAISS 활성화
faiss-cpu = "^1.7.4"
```

### 2. poetry install

```bash
poetry install
```

### 3. rag_chain.py의 import 수정

임시로 FAISS import로 변경하거나, 조건부로 처리

---

## 권장 사항

**개발 단계에 따른 권장 방법:**

### 🏃 빠른 프론트엔드 테스트
→ **Option 1: OpenSearch 없이 실행**
- RAG 기능 제외하고 UI/UX만 테스트

### 🧪 전체 기능 테스트
→ **Option 2: AWS OpenSearch** (Docker 불필요)
- 실제 환경과 동일하게 테스트

### 💻 로컬 개발
→ **Docker OpenSearch** (한 번만 설치)
- 가장 빠르고 안정적

