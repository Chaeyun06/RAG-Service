# Wiki 실시간 API 사용 가이드

## 설정 방법

### 1. Atlassian API Token 생성

1. https://id.atlassian.com/manage-profile/security/api-tokens 방문
2. "Create API token" 클릭
3. 토큰 이름 입력 (예: "inZOI Forum RAG")
4. 생성된 토큰 복사

### 2. 환경변수 설정

`backend/.env` 파일에 다음 내용 추가:

```bash
# Atlassian Confluence API 인증
ATLASSIAN_EMAIL=your_email@krafton.com
ATLASSIAN_API_TOKEN=your_api_token_here
```

### 3. 필요한 패키지 설치

```bash
cd backend
poetry install
```

## 동작 방식

### 🌐 실시간 Wiki 조회 프로세스

1. **사용자 질문** → RAG 검색으로 관련 청크 찾기
2. **Wiki URL 추출** → 청크에서 `**Wiki 출처**: https://...` 패턴 찾기
3. **실시간 API 호출** → Confluence REST API로 페이지 내용 가져오기
4. **최신 내용 표시** → 사용자에게 실시간 Wiki 내용 제공

### 📦 Fallback 메커니즘

- API 호출 실패 시 → txt 파일의 섹션 내용 사용
- 인증 정보 없을 시 → txt 파일의 섹션 내용 사용
- 네트워크 오류 시 → txt 파일의 섹션 내용 사용

## 장단점

### ✅ 장점
- **항상 최신 정보**: Wiki가 업데이트되면 즉시 반영
- **자동 동기화**: txt 파일 재생성 불필요
- **실시간 데이터**: 변경사항이 바로 보임

### ⚠️ 단점
- **응답 속도**: API 호출로 인한 지연 (1-2초)
- **API 제한**: 호출 횟수 제한 가능
- **인증 필요**: API Token 관리 필요
- **네트워크 의존**: 인터넷 연결 필수

## 사용 예시

```python
# rag_chain.py 내부에서 자동으로 실행됨
wiki_page = await atlassian_client.get_page_content(
    "https://krafton.atlassian.net/wiki/spaces/GPS/pages/560169511"
)

# 결과:
{
    "title": "서비스 개요",
    "content": "실시간 Wiki 페이지 내용...",
    "url": "https://krafton.atlassian.net/wiki/...",
    "last_updated": "2025-12-02T..."
}
```

## 디버그 로그

실시간 Wiki 조회 시 다음과 같은 로그가 출력됩니다:

```
🌐 Fetching real-time Wiki content from: https://krafton.atlassian.net/wiki/...
✅ Using real-time Wiki content: 2847 chars
📄 Source 1:
  - Title: 서비스 개요
  - URL: https://krafton.atlassian.net/wiki/...
  - Content length: 2847 chars
  - Using real-time Wiki: True
```

## 트러블슈팅

### 1. 인증 오류 (401 Unauthorized)
- `ATLASSIAN_EMAIL`과 `ATLASSIAN_API_TOKEN` 확인
- API Token이 만료되지 않았는지 확인

### 2. 권한 오류 (403 Forbidden)
- 해당 Wiki 페이지에 읽기 권한이 있는지 확인

### 3. 느린 응답 속도
- 캐시가 작동 중인지 확인 (두 번째 요청은 빨라야 함)
- 네트워크 상태 확인

### 4. Fallback 모드로 동작
- `.env` 파일에 인증 정보가 있는지 확인
- 로그에서 `⚠️ Fallback to txt file content` 메시지 확인

