# RAG Backend API

LangChain과 FastAPI를 사용한 RAG (Retrieval-Augmented Generation) 백엔드 서버입니다.

## 설치 및 실행

### 1. 가상환경 생성 및 활성화

```bash
# macOS/Linux
python -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 2. 패키지 설치

```bash
pip install -r requirements.txt
```

### 3. 환경변수 설정

`.env` 파일을 생성하고 OpenAI API 키를 설정합니다:

```bash
cp .env.example .env
# .env 파일을 열어서 OPENAI_API_KEY를 실제 키로 변경
```

### 4. 서버 실행

```bash
python main.py
```

또는

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

서버가 실행되면 http://localhost:8000 에서 접속 가능합니다.

## API 문서

서버 실행 후 다음 URL에서 자동 생성된 API 문서를 확인할 수 있습니다:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## API 엔드포인트

### GET /

헬스 체크 엔드포인트

### POST /api/query

질문에 대한 답변 생성

**Request Body:**

```json
{
  "question": "인공지능이란 무엇인가요?"
}
```

**Response:**

```json
{
  "answer": "인공지능(AI)은...",
  "sources": [
    {
      "content": "문서 내용...",
      "metadata": {}
    }
  ]
}
```

### GET /api/health

상세 헬스 체크 (RAG 초기화 상태, OpenAI API 키 설정 여부 확인)

## 디렉토리 구조

```
backend/
├── main.py              # FastAPI 애플리케이션
├── rag_chain.py         # RAG 체인 로직
├── requirements.txt     # Python 패키지 목록
├── .env                 # 환경변수 (git에 포함 안됨)
├── .env.example         # 환경변수 예시
├── data/                # 문서 파일 저장
│   └── test.txt        # 샘플 데이터
└── README.md           # 이 파일
```

## 테스트

curl을 사용한 테스트:

```bash
# 헬스 체크
curl http://localhost:8000/

# 질문하기
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{"question":"인공지능이란 무엇인가요?"}'
```

## 문서 추가/변경

`data/test.txt` 파일을 수정하거나 새로운 문서를 추가한 후 서버를 재시작하면 새로운 문서가 벡터 스토어에 반영됩니다.

## 트러블슈팅

### OpenAI API 키 오류

- `.env` 파일에 올바른 API 키가 설정되어 있는지 확인
- API 키에 충분한 크레딧이 있는지 확인

### CORS 오류

- `main.py`의 `allow_origins`에 프론트엔드 URL이 포함되어 있는지 확인

### 모듈 없음 오류

- 가상환경이 활성화되어 있는지 확인
- `pip install -r requirements.txt` 재실행
