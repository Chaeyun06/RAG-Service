# RAG Cursor - AI-Powered Documentation Assistant

LangChain, FastAPI, React를 사용한 RAG (Retrieval-Augmented Generation) 기반 문서 질의응답 시스템입니다.

## 🚀 빠른 시작

### Docker를 사용한 실행 (권장)

가장 빠르고 간편한 방법입니다:

```bash
# 1. 저장소 클론
git clone <repository-url>
cd rag-corsor

# 2. 환경 변수 설정
cp .env.example .env
# .env 파일을 열어서 OPENAI_API_KEY를 실제 키로 변경

# 3. Docker Compose로 모든 서비스 실행
docker-compose up -d

# 4. 브라우저에서 접속
# Frontend: http://localhost
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

자세한 Docker 사용법은 [DOCKER_GUIDE.md](./DOCKER_GUIDE.md)를 참조하세요.

### 로컬 개발 환경에서 실행

Docker 없이 직접 실행하려면:

#### Backend 실행

```bash
cd backend

# 가상환경 생성 및 활성화
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 패키지 설치
pip install -r requirements.txt

# 환경변수 설정
cp .env.example .env
# .env 파일을 열어서 필요한 값 입력

# OpenSearch 실행 (Docker 사용)
docker run -d -p 9200:9200 -p 9600:9600 \
  -e "discovery.type=single-node" \
  -e "DISABLE_SECURITY_PLUGIN=true" \
  opensearchproject/opensearch:2.11.0

# 서버 실행
python main.py
```

#### Frontend 실행

```bash
cd frontend

# 패키지 설치
npm install

# 개발 서버 실행
npm run dev
```

## 📋 필수 요구사항

### Docker를 사용하는 경우
- Docker Desktop (Mac/Windows) 또는 Docker Engine + Docker Compose (Linux)
- OpenAI API Key

### 로컬 개발 환경을 사용하는 경우
- Python 3.9 이상
- Node.js 18 이상
- OpenSearch 2.x (Docker로 실행 가능)
- OpenAI API Key

## 🏗️ 프로젝트 구조

```
rag-corsor/
├── backend/                 # FastAPI 백엔드
│   ├── main.py             # FastAPI 앱 메인
│   ├── rag_chain.py        # RAG 로직
│   ├── opensearch_client.py # OpenSearch 연동
│   ├── slack_client.py     # Slack 연동
│   ├── atlassian_client.py # Confluence 연동
│   ├── requirements.txt    # Python 패키지
│   ├── Dockerfile         # 프로덕션 Dockerfile
│   └── data/              # 데이터 저장소
│
├── frontend/               # React 프론트엔드
│   ├── src/
│   │   ├── pages/         # 페이지 컴포넌트
│   │   ├── components/    # UI 컴포넌트
│   │   └── lib/          # 유틸리티
│   ├── package.json
│   ├── Dockerfile        # 프로덕션 Dockerfile
│   └── Dockerfile.dev    # 개발용 Dockerfile
│
├── docker-compose.yml      # 프로덕션 Docker Compose
├── docker-compose.dev.yml  # 개발용 Docker Compose
├── Makefile               # 편리한 명령어 모음
├── .env.example           # 환경변수 예시
└── DOCKER_GUIDE.md        # Docker 상세 가이드
```

## 🎯 주요 기능

### ✅ 구현된 기능
- **사용자 인증**: JWT 기반 로그인/회원가입 시스템
- **프로젝트 관리**: 여러 프로젝트 생성 및 관리
- **데이터 소스 연동**:
  - Confluence Wiki 페이지 임베딩
  - Slack 채널 메시지 임베딩
  - **웹 크롤러**: 공식문서 및 일반 웹페이지 크롤링 (새로 추가! 🆕)
  - 파일 업로드 및 임베딩
- **AI 챗봇**: 각 프로젝트별 컨텍스트 기반 질의응답
- **벡터 검색**: OpenSearch를 사용한 고성능 임베딩 저장 및 검색
- **소스 추적**: 답변에 사용된 소스 표시
- **실시간 동기화**: 데이터 소스 자동 동기화

### 🔜 계획된 기능
- Google Drive 연동
- Notion 연동
- GitHub 문서 연동
- 답변 품질 피드백
- 검색 필터링

## 🛠️ 개발 도구

### Makefile 명령어

프로젝트 루트에서 사용 가능한 편리한 명령어들:

```bash
make help        # 사용 가능한 모든 명령어 보기
make build       # Docker 이미지 빌드
make up          # 프로덕션 모드로 실행
make dev         # 개발 모드로 실행
make down        # 서비스 중지
make logs        # 로그 보기
make logs-be     # Backend 로그만 보기
make logs-fe     # Frontend 로그만 보기
make health      # 헬스체크 실행
make clean       # 모든 컨테이너 및 볼륨 제거
make backup      # OpenSearch 데이터 백업
```

## 🔧 환경 변수

`.env` 파일에 설정해야 하는 환경 변수들:

### 필수
```bash
OPENAI_API_KEY=sk-...               # OpenAI API Key
JWT_SECRET_KEY=your-secret-key      # JWT 토큰 시크릿 키
```

### PostgreSQL 설정 (자동 설정됨, 변경 가능)
```bash
POSTGRES_USER=raguser               # PostgreSQL 사용자명
POSTGRES_PASSWORD=ragpassword       # PostgreSQL 비밀번호
POSTGRES_DB=ragdb                   # PostgreSQL 데이터베이스명
DATABASE_URL=postgresql://raguser:ragpassword@postgres:5432/ragdb  # 전체 DB URL
```

### OpenSearch 설정
```bash
OPENSEARCH_HOST=opensearch           # OpenSearch 호스트
OPENSEARCH_PORT=9200                 # OpenSearch 포트
OPENSEARCH_USERNAME=admin            # OpenSearch 사용자명
OPENSEARCH_PASSWORD=admin            # OpenSearch 비밀번호
OPENSEARCH_USE_SSL=false             # SSL 사용 여부
```

### 선택사항 (기능 사용 시)
```bash
# Slack 연동
SLACK_BOT_TOKEN=xoxb-...

# AWS (OpenSearch AWS 사용 시)
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...

# Confluence 연동
ATLASSIAN_API_TOKEN=...
ATLASSIAN_EMAIL=...
ATLASSIAN_SITE_URL=https://your-site.atlassian.net
```

## 📚 API 문서

Backend 서버 실행 후 다음 URL에서 API 문서를 확인할 수 있습니다:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 주요 엔드포인트

#### 인증 (새로 추가!)
- `POST /api/auth/register` - 회원가입
- `POST /api/auth/login` - 로그인
- `GET /api/auth/me` - 현재 사용자 정보 조회

**참고**: 아래 모든 API는 인증이 필요합니다. 요청 시 `Authorization: Bearer {token}` 헤더를 포함해야 합니다.

#### 프로젝트 관리
- `GET /api/projects` - 모든 프로젝트 조회
- `POST /api/projects` - 새 프로젝트 생성
- `GET /api/projects/{id}` - 특정 프로젝트 조회
- `PUT /api/projects/{id}` - 프로젝트 수정
- `DELETE /api/projects/{id}` - 프로젝트 삭제

#### 데이터 소스 관리
- `GET /api/projects/{id}/sources` - 프로젝트의 소스 조회
- `POST /api/projects/{id}/sources/wiki` - Wiki 페이지 추가
- `POST /api/projects/{id}/sources/slack` - Slack 채널 추가
- `POST /api/projects/{id}/sources/web` - 웹 페이지 크롤링 (🆕)
- `POST /api/upload` - 파일 업로드

#### 질의응답
- `POST /api/projects/{id}/query` - 프로젝트별 질문하기
- `POST /api/query` - 글로벌 질문하기

## 🧪 테스트

### Backend API 테스트

```bash
# 헬스체크
curl http://localhost:8000/api/health

# 프로젝트 조회
curl http://localhost:8000/api/projects

# 질문하기
curl -X POST http://localhost:8000/api/projects/1/query \
  -H "Content-Type: application/json" \
  -d '{"question":"인공지능이란?"}'
```

### Frontend 개발 서버

```bash
cd frontend
npm run dev
```

## 🐛 트러블슈팅

### 포트 충돌
```bash
# 사용 중인 포트 확인
lsof -i :8000  # backend
lsof -i :80    # frontend
lsof -i :9200  # opensearch

# docker-compose.yml에서 포트 변경
```

### OpenSearch 연결 실패
```bash
# OpenSearch 상태 확인
curl http://localhost:9200/_cluster/health

# 로그 확인
docker-compose logs opensearch
```

### Frontend가 Backend에 연결 안됨
- CORS 설정 확인 (`backend/main.py`의 `allow_origins`)
- Backend가 실행 중인지 확인
- 네트워크 설정 확인 (Docker 사용 시)

### OpenAI API 오류
- `.env` 파일에 올바른 API 키 설정 확인
- API 키 크레딧 잔액 확인
- OpenAI 서비스 상태 확인

## 📖 추가 문서

- **[웹 크롤러 가이드](./WEB_CRAWLER_GUIDE.md)** - 웹 크롤링 기능 사용법 (🆕)
- **[로그인 기능 설치 가이드](./LOGIN_SETUP.md)** - 인증 시스템 설정 및 사용법
- [Docker 상세 가이드](./DOCKER_GUIDE.md) - Docker 사용법 및 배포 가이드
- [Backend README](./backend/README.md) - Backend 상세 문서
- [Frontend README](./frontend/README.md) - Frontend 상세 문서

## 🤝 기여하기

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 📄 라이선스

This project is licensed under the MIT License.

## 🙏 감사의 말

- [LangChain](https://github.com/langchain-ai/langchain)
- [FastAPI](https://fastapi.tiangolo.com/)
- [React](https://react.dev/)
- [OpenSearch](https://opensearch.org/)
- [shadcn/ui](https://ui.shadcn.com/)

## 📞 문의

이슈나 질문이 있으시면 GitHub Issues를 통해 연락 주세요.

