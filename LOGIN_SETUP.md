# 로그인 기능 설치 가이드

간단한 JWT 기반 로그인 시스템이 추가되었습니다! (PostgreSQL 사용)

## 🚀 설치 및 실행

### 1️⃣ Docker로 실행 (권장)

가장 간단한 방법입니다! PostgreSQL과 모든 서비스가 자동으로 실행됩니다.

```bash
# 1. 환경변수 설정
# .env 파일 생성 또는 수정
cat > .env << EOF
OPENAI_API_KEY=your-openai-api-key-here
JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
POSTGRES_USER=raguser
POSTGRES_PASSWORD=ragpassword
POSTGRES_DB=ragdb
EOF

# 2. Docker Compose로 모든 서비스 실행
docker-compose up -d

# 3. 로그 확인 (선택사항)
docker-compose logs -f backend

# 4. 브라우저에서 접속
# Frontend: http://localhost
# Backend API: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

**서비스가 시작되면:**
- PostgreSQL: `localhost:5432`
- Backend: `http://localhost:8000`
- Frontend: `http://localhost` (포트 80)
- OpenSearch: `http://localhost:9200`

### 2️⃣ 로컬 개발 환경에서 실행

Docker 없이 직접 실행하려면:

#### PostgreSQL 설치 및 실행

```bash
# Homebrew로 PostgreSQL 설치 (Mac)
brew install postgresql@15

# PostgreSQL 서비스 시작
brew services start postgresql@15

# 데이터베이스 생성
createdb ragdb

# 사용자 생성 (선택사항, 기본 사용자 사용 가능)
psql -c "CREATE USER raguser WITH PASSWORD 'ragpassword';"
psql -c "GRANT ALL PRIVILEGES ON DATABASE ragdb TO raguser;"
```

#### 백엔드 패키지 설치
```bash
cd backend
pip install -r requirements.txt
```

또는 Poetry 사용 시:
```bash
cd backend
poetry install
```

#### 환경변수 설정
`backend/.env` 파일을 생성하세요:

```env
# OpenAI API
OPENAI_API_KEY=your-openai-api-key

# JWT 시크릿 키 (보안을 위해 복잡한 문자열로 변경하세요)
JWT_SECRET_KEY=your-super-secret-jwt-key-change-this-in-production-123456789

# PostgreSQL Database (로컬 개발 환경)
DATABASE_URL=postgresql://raguser:ragpassword@localhost:5432/ragdb
```

**중요**: 프로덕션 환경에서는 반드시 복잡하고 안전한 시크릿 키를 사용하세요!

예시로 안전한 키 생성 방법:
```bash
# Python으로 랜덤 시크릿 키 생성
python -c "import secrets; print(secrets.token_urlsafe(32))"

# 또는 openssl 사용
openssl rand -base64 32
```

#### 백엔드 실행
```bash
cd backend
python main.py
```

또는:
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 2️⃣ 프론트엔드 설정

프론트엔드는 별도의 패키지 설치가 필요 없습니다 (이미 기존 의존성에 포함).

#### 프론트엔드 실행
```bash
cd frontend
npm run dev
```

## 📝 사용 방법

### 1. 회원가입
1. 브라우저에서 `http://localhost:5173` 접속
2. 자동으로 `/login` 페이지로 리다이렉트됩니다
3. "Register" 탭 클릭
4. 정보 입력:
   - Username (필수)
   - Email (필수)
   - Full Name (선택)
   - Password (필수, 최소 6자)
   - Confirm Password (필수)
5. "Create Account" 버튼 클릭

### 2. 로그인
1. "Login" 탭에서 Username과 Password 입력
2. "Login" 버튼 클릭
3. 성공하면 대시보드로 이동합니다

### 3. 로그아웃
- 우측 상단 프로필 아이콘 클릭 → "Log out" 선택

## 🔐 보안 기능

- ✅ **비밀번호 해싱**: bcrypt를 사용하여 안전하게 저장
- ✅ **JWT 토큰**: 7일 유효기간
- ✅ **Protected Routes**: 인증 없이 접근 불가
- ✅ **자동 리다이렉트**: 미인증 시 로그인 페이지로 이동

## 💾 데이터 저장

### Docker 사용 시
- 사용자 정보는 PostgreSQL 컨테이너에 저장됩니다
- `postgres-data` Docker 볼륨에 영구 저장
- 컨테이너 재시작해도 데이터 유지
- 데이터 초기화 방법:
  ```bash
  docker-compose down -v  # 볼륨까지 삭제
  docker-compose up -d    # 다시 시작
  ```

### 로컬 실행 시
- PostgreSQL 데이터베이스에 저장
- 서버 재시작해도 유지됩니다

### 테이블 구조
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## 🛠️ API 엔드포인트

### 인증 API
- `POST /api/auth/register` - 회원가입
- `POST /api/auth/login` - 로그인
- `GET /api/auth/me` - 현재 사용자 정보

### 인증이 필요한 API (모든 프로젝트 관련 API)
- `GET /api/projects` - 프로젝트 목록 조회
- `POST /api/projects` - 프로젝트 생성
- `GET /api/projects/{id}` - 프로젝트 상세
- `PUT /api/projects/{id}` - 프로젝트 수정
- `DELETE /api/projects/{id}` - 프로젝트 삭제
- 그 외 모든 프로젝트 및 소스 관련 API

## 🧪 테스트

### cURL로 회원가입 테스트
```bash
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123",
    "full_name": "Test User"
  }'
```

### cURL로 로그인 테스트
```bash
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "password123"
  }'
```

## 🐛 문제 해결

### "Could not validate credentials" 에러
- 토큰이 만료되었거나 유효하지 않습니다
- 로그아웃 후 다시 로그인하세요

### "Failed to fetch" 에러
- 백엔드 서버가 실행 중인지 확인하세요 (`http://localhost:8000`)
- CORS 설정이 올바른지 확인하세요

### 데이터베이스 연결 오류
```bash
# Docker 사용 시
docker-compose logs postgres  # PostgreSQL 로그 확인
docker-compose restart postgres  # PostgreSQL 재시작

# 로컬 실행 시
brew services restart postgresql@15  # PostgreSQL 재시작
psql -U raguser -d ragdb -c "SELECT 1;"  # 연결 테스트
```

### 패키지 설치 오류
```bash
# bcrypt 관련 오류 시
pip install --upgrade pip
pip install bcrypt
pip install passlib[bcrypt]

# psycopg2 관련 오류 시 (Mac)
brew install postgresql@15
pip install psycopg2-binary
```

### 데이터베이스 마이그레이션
테이블 구조가 변경되면:
```bash
# 간단한 방법 (개발 환경)
docker-compose down -v  # 모든 데이터 삭제
docker-compose up -d    # 재시작 (테이블 자동 생성)

# 또는 Python으로 직접
python -c "from database import init_db; init_db()"
```

## 🏗️ 아키텍처

### 기술 스택
- **Frontend**: React + TypeScript + Vite
- **Backend**: FastAPI + Python
- **Database**: PostgreSQL 15
- **ORM**: SQLAlchemy 2.0
- **Authentication**: JWT (python-jose)
- **Password Hashing**: bcrypt (passlib)

### 데이터 플로우
```
┌─────────────────────────────────────┐
│         Frontend (React)            │
│  - 로그인/회원가입 폼                 │
│  - JWT 토큰 저장 (localStorage)      │
│  - API 요청 시 토큰 포함              │
└─────────────────────────────────────┘
              ↓ HTTPS
┌─────────────────────────────────────┐
│       Backend API (FastAPI)         │
│  - 회원가입/로그인 엔드포인트          │
│  - JWT 토큰 발급 및 검증              │
│  - bcrypt로 비밀번호 해싱             │
│  - SQLAlchemy ORM 사용               │
└─────────────────────────────────────┘
              ↓
┌─────────────────────────────────────┐
│       Database (PostgreSQL)         │
│  - users 테이블                     │
│  - 인덱스: username, email          │
│  - 트랜잭션 지원                     │
└─────────────────────────────────────┘
```

## 📚 추가 개선 사항 (선택)

향후 추가하면 좋은 기능들:
- [ ] 비밀번호 재설정
- [ ] 이메일 인증
- [ ] OAuth 로그인 (Google, GitHub 등)
- [ ] 2단계 인증
- [ ] 사용자 권한 관리
- [ ] 프로젝트 공유 기능

## 🎉 완료!

이제 프로젝트에 간단하지만 안전한 로그인 시스템이 추가되었습니다!

