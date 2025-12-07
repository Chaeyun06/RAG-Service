# 웹 크롤러 기능 가이드

## 개요

공식문서, 기술 블로그, 일반 웹페이지를 크롤링하여 RAG 데이터로 구축할 수 있는 기능이 추가되었습니다.

## 주요 기능

### 1. 단일 페이지 크롤링
- 특정 웹페이지의 콘텐츠만 가져와서 임베딩

### 2. 깊이 우선 크롤링
- 시작 페이지와 링크된 페이지들도 함께 크롤링
- 같은 도메인 내의 페이지만 크롤링 (외부 링크 제외)
- 최대 크롤링 깊이: 2단계

### 3. 사이트맵 크롤링
- `sitemap.xml` URL을 입력하면 사이트맵에 나열된 모든 페이지 크롤링
- 공식문서 사이트에서 효과적

### 4. 키워드 필터링
- 특정 키워드가 URL이나 제목에 포함된 페이지만 선택적으로 크롤링
- 예: "tutorial", "guide", "api" 등

### 5. 페이지 수 제한
- 크롤링할 최대 페이지 수 설정 가능 (10, 25, 50, 100)
- 과도한 크롤링 방지

## 사용 방법

### 프론트엔드 (UI)

1. **프로젝트 페이지**에서 "Add Data Source" 버튼 클릭
2. **Web** 탭 선택
3. 필요한 정보 입력:
   - **Website URL**: 크롤링할 웹페이지 URL 또는 sitemap.xml URL
   - **Crawl Depth**: 
     - `Current page only`: 해당 페이지만 크롤링
     - `Include linked pages`: 링크된 페이지도 함께 크롤링 (최대 50페이지)
   - **Keyword Filter** (선택): 특정 키워드가 포함된 페이지만 크롤링
   - **Max Pages**: 최대 크롤링 페이지 수 (10~100)
4. "Add & Process" 버튼 클릭

### 백엔드 API

#### 엔드포인트
```
POST /api/projects/{project_id}/sources/web
```

#### 요청 예시
```json
{
  "url": "https://docs.example.com",
  "crawl_depth": "deep",
  "keyword": "tutorial",
  "max_pages": 50
}
```

#### 응답 예시
```json
{
  "status": "success",
  "source_id": "web-1234567890.123",
  "title": "Example Docs (+ 24 pages)",
  "chunks_added": 450,
  "pages_crawled": 25,
  "message": "25개 페이지를 성공적으로 크롤링하고 임베딩했습니다."
}
```

## 사용 예시

### 예시 1: 단일 공식문서 페이지 크롤링
```
URL: https://docs.python.org/3/tutorial/index.html
Crawl Depth: Current page only
Keyword: (비움)
Max Pages: 10
```

### 예시 2: React 공식문서 전체 크롤링 (키워드 필터링)
```
URL: https://react.dev/learn
Crawl Depth: Include linked pages
Keyword: hooks
Max Pages: 50
```
→ "hooks"가 포함된 페이지만 최대 50개 크롤링

### 예시 3: 사이트맵을 이용한 크롤링
```
URL: https://docs.example.com/sitemap.xml
Crawl Depth: Current page only (사이트맵 모드에서는 무시됨)
Keyword: api
Max Pages: 100
```
→ 사이트맵에서 "api"가 포함된 페이지 최대 100개 크롤링

## 기술 스택

### 백엔드
- **BeautifulSoup4**: HTML 파싱
- **requests**: HTTP 요청
- **lxml**: 빠른 XML/HTML 파서
- **LangChain**: 텍스트 분할 및 임베딩

### 크롤러 특징
- Rate limiting: 각 요청 사이 0.5초 대기 (서버 부하 방지)
- User-Agent 설정: 크롤러 감지 회피
- 불필요한 태그 제거: `<script>`, `<style>`, `<nav>`, `<footer>` 등
- 메인 콘텐츠 자동 감지: `<main>`, `<article>`, `.content` 등

## 제한 사항

1. **JavaScript 렌더링**: JavaScript로 동적 생성되는 콘텐츠는 크롤링되지 않음
   - 해결 방법: Playwright나 Selenium 같은 브라우저 자동화 도구 필요 (향후 개선)

2. **인증 필요 페이지**: 로그인이 필요한 페이지는 크롤링 불가
   - 해결 방법: 공개된 페이지만 크롤링 가능

3. **robots.txt**: robots.txt를 자동으로 확인하지 않음
   - 주의: 크롤링이 허용된 페이지만 사용하세요

4. **크롤링 속도**: Rate limiting으로 인해 많은 페이지를 크롤링하면 시간이 오래 걸림
   - 50개 페이지: 약 25~30초 소요

## 문제 해결

### 크롤링 실패 (❌ 오류 메시지)

**원인 1: URL이 잘못되었거나 접근 불가**
- 해결: URL을 확인하고 브라우저에서 직접 접속 가능한지 확인

**원인 2: 콘텐츠가 너무 짧음 (100자 미만)**
- 해결: 본문이 있는 페이지인지 확인

**원인 3: 키워드 필터로 걸러진 페이지**
- 해결: 키워드를 제거하거나 더 일반적인 키워드 사용

### 임베딩 실패

**원인: OpenAI API 키 문제**
- 해결: `.env` 파일에서 `OPENAI_API_KEY` 확인

**원인: OpenSearch 연결 문제**
- 해결: OpenSearch 서비스가 실행 중인지 확인

## 설치

### 1. 백엔드 의존성 설치

```bash
cd backend
pip install -r requirements.txt
```

또는

```bash
poetry install
```

### 2. 프론트엔드 재빌드 (이미 설치되어 있으면 불필요)

```bash
cd frontend
npm install
```

## 테스트

### 간단한 테스트

1. 백엔드 실행:
```bash
cd backend
python main.py
```

2. 프론트엔드 실행:
```bash
cd frontend
npm run dev
```

3. 브라우저에서 `http://localhost:5173` 접속
4. 프로젝트 선택 → "Add Data Source" → "Web" 탭
5. 테스트용 URL 입력:
   - 예: `https://www.python.org/about/`
   - Crawl Depth: Current page only
6. "Add & Process" 클릭
7. 성공 메시지 확인

## 향후 개선 사항

- [ ] JavaScript 렌더링 지원 (Playwright 통합)
- [ ] robots.txt 자동 확인
- [ ] 크롤링 진행률 실시간 표시 (WebSocket)
- [ ] PDF, Word 문서 크롤링 지원
- [ ] 크롤링 스케줄링 (자동 업데이트)
- [ ] 크롤링 이력 및 통계 표시

## 라이선스 및 주의사항

⚠️ **중요**: 
- 크롤링하려는 웹사이트의 이용약관과 robots.txt를 확인하세요
- 과도한 크롤링은 서버에 부하를 줄 수 있으므로 주의하세요
- 저작권이 있는 콘텐츠는 내부용으로만 사용하세요

