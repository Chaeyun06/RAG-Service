# Wiki 검색 기능 업데이트

## 개요

Wiki 소스 추가 방식을 **단일 URL 기반**에서 **키워드 검색 기반**으로 변경했습니다.

## 변경 전 vs 변경 후

### 변경 전
- 사용자가 특정 Wiki 페이지 URL을 입력
- 해당 페이지만 크롤링하여 임베딩
- 문제: 원하는 내용이 여러 페이지에 분산되어 있을 때 불편함

### 변경 후
- 사용자가 Wiki Base URL + 키워드를 입력
- Confluence Search API를 사용하여 키워드가 **제목 또는 내용에 포함된** 모든 페이지 검색
- 검색된 여러 페이지를 한 번에 임베딩
- 더 포괄적이고 정확한 RAG 검색 가능

## 구현 내용

### 1. Backend 변경

#### `atlassian_client.py`
- ✅ `search_wiki_pages()` 추가: Confluence Search API (CQL) 사용
  - 키워드로 페이지 제목 및 내용 검색
  - 최대 검색 결과 수 제한 가능
- ✅ `get_multiple_pages_content()` 추가: 여러 페이지 내용을 한 번에 가져오기
- ✅ `_html_to_text()` 개선: BeautifulSoup을 사용한 더 나은 HTML → 텍스트 변환
- ✅ 인증 정보 로딩 개선

**필수 환경 변수:**
```bash
ATLASSIAN_API_TOKEN=your-api-token
ATLASSIAN_EMAIL=your-email@example.com
```

#### `rag_chain.py`
- ✅ `add_wiki_by_search()` 추가: 키워드 검색 기반 Wiki 문서 추가
  1. Wiki 검색 (keyword → pages)
  2. 페이지 내용 가져오기
  3. 텍스트 청킹
  4. 임베딩 생성 및 OpenSearch 저장

#### `main.py`
- ✅ `WikiEmbedRequest` 모델 변경:
  ```python
  # Before
  url: str  # 페이지 URL
  crawl_depth: Optional[str]
  
  # After
  url: str  # Base URL
  keyword: str  # 검색 키워드
  max_pages: Optional[int]  # 최대 페이지 수
  ```
- ✅ `WikiEmbedResponse` 모델 변경:
  ```python
  # Before
  title: str  # 단일 제목
  chunks_added: int
  
  # After
  titles: List[str]  # 여러 페이지 제목들
  chunks_added: int
  pages_found: int  # 검색된 페이지 수
  ```
- ✅ `/api/projects/{project_id}/sources/wiki` 엔드포인트 수정

#### `requirements.txt`
- ✅ `aiohttp==3.9.1` 추가 (비동기 HTTP 클라이언트)

### 2. Frontend 변경

#### `AddSourceModal.tsx`
- ✅ UI 변경:
  - "Wiki Page URL" → "Wiki Base URL"
  - "Search Keyword" 입력 필드 추가
  - "Max Pages" 입력 필드 추가
  - "Crawl Depth" 옵션 제거
- ✅ API 요청 변경:
  ```typescript
  // Before
  { url, crawl_depth }
  
  // After
  { url, keyword, max_pages }
  ```
- ✅ 성공 메시지 개선: 검색된 페이지 수와 추가된 페이지 수 표시

## 사용 방법

### 1. Backend 환경 설정

```bash
# .env 파일에 Atlassian 인증 정보 추가
ATLASSIAN_API_TOKEN=your-api-token-here
ATLASSIAN_EMAIL=your-email@example.com
```

### 2. 의존성 설치

```bash
cd backend
pip install -r requirements.txt
```

### 3. Wiki 소스 추가

1. 프로젝트 페이지에서 "Add Source" 클릭
2. "Wiki" 탭 선택
3. 입력:
   - **Wiki Base URL**: `https://yoursite.atlassian.net`
   - **Search Keyword**: `discourse` 또는 `inzoi forum`
   - **Max Pages**: `10` (기본값)
4. "Add Source" 클릭

### 4. 검색 예시

- **키워드**: `discourse, inzoi forum`
  - → "discourse" 또는 "inzoi forum"이 **제목이나 내용에 포함된** 모든 페이지 검색
  
- **키워드**: `API documentation`
  - → "API documentation"이 포함된 모든 페이지 검색

## Confluence Search API (CQL)

### CQL Query Language

```cql
text ~ "keyword"
```

- `text ~`: 전문 검색 (제목 + 내용)
- `"keyword"`: 검색할 키워드

### API Endpoint

```
GET /wiki/rest/api/search
?cql=text ~ "keyword"
&limit=50
&expand=content.space,content.metadata.labels
```

## 주의사항

1. **API 토큰 필수**: Confluence API 접근을 위해 API 토큰이 필요합니다.
   - 생성 방법: Atlassian Account Settings → Security → API tokens

2. **검색 결과 제한**: 너무 많은 페이지가 검색되면 시간이 오래 걸릴 수 있으므로 `max_pages` 설정 권장

3. **키워드 정확도**: 
   - 구체적인 키워드 사용 권장
   - 너무 일반적인 키워드는 불필요한 페이지까지 검색할 수 있음

## 문제 해결

### 오류: "Atlassian credentials not found"

```bash
# .env 파일 확인
ATLASSIAN_API_TOKEN=...
ATLASSIAN_EMAIL=...
```

### 오류: "검색 결과가 없습니다"

1. 키워드가 정확한지 확인
2. Base URL이 올바른지 확인 (`https://yoursite.atlassian.net`)
3. Confluence에서 직접 검색해보기

### 오류: "API Error (401 Unauthorized)"

- API 토큰이 유효한지 확인
- 이메일 주소가 정확한지 확인

## 테스트

```bash
# Backend 테스트
cd backend
python -m pytest tests/test_wiki_search.py  # (테스트 파일 작성 필요)

# 수동 테스트
curl -X POST "http://localhost:8000/api/projects/1/sources/wiki" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "url": "https://yoursite.atlassian.net",
    "keyword": "discourse",
    "max_pages": 5
  }'
```

## 향후 개선 사항

- [ ] 검색 결과 미리보기 (추가 전 확인)
- [ ] 페이지 필터링 (Space, Label 등)
- [ ] 캐싱 최적화
- [ ] 백그라운드 작업 처리 (Celery 등)
- [ ] 검색 히스토리 저장

## 관련 파일

- `backend/atlassian_client.py`
- `backend/rag_chain.py`
- `backend/main.py`
- `backend/requirements.txt`
- `frontend/src/components/project/AddSourceModal.tsx`

