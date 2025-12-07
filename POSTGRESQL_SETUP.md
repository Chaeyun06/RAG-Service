# PostgreSQL 마이그레이션 완료! 🎉

이제 JSON 파일 대신 **PostgreSQL 데이터베이스**를 사용합니다!

## 🚀 빠른 시작 (Docker 사용)

```bash
# 1. 환경변수 설정
cat > .env << 'EOF'
OPENAI_API_KEY=your-openai-api-key-here
JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")
POSTGRES_USER=raguser
POSTGRES_PASSWORD=ragpassword
POSTGRES_DB=ragdb
EOF

# 2. 모든 서비스 시작 (PostgreSQL 포함)
docker-compose up -d

# 3. 로그 확인
docker-compose logs -f backend postgres

# 4. 브라우저에서 접속
# http://localhost - 프론트엔드
# http://localhost:8000/docs - API 문서
```

## 📊 실행 중인 서비스

```bash
# 상태 확인
docker-compose ps

# 예상 출력:
# rag-postgres       postgres         Up (healthy)   5432/tcp
# rag-backend        python           Up (healthy)   8000/tcp
# rag-frontend       nginx            Up             80/tcp
# rag-opensearch     opensearch       Up (healthy)   9200/tcp
```

## 🔍 데이터베이스 확인

### psql로 접속
```bash
# Docker 컨테이너 내에서
docker exec -it rag-postgres psql -U raguser -d ragdb

# 또는 로컬에서 (PostgreSQL 클라이언트 설치된 경우)
psql -h localhost -U raguser -d ragdb
```

### SQL 쿼리 예시
```sql
-- 사용자 목록 조회
SELECT id, username, email, full_name, created_at FROM users;

-- 사용자 수 확인
SELECT COUNT(*) FROM users;

-- 특정 사용자 조회
SELECT * FROM users WHERE username = 'testuser';
```

## 🧹 데이터 초기화

### 모든 데이터 삭제 (개발용)
```bash
# 방법 1: Docker 볼륨 삭제
docker-compose down -v
docker-compose up -d

# 방법 2: SQL로 테이블 초기화
docker exec -it rag-postgres psql -U raguser -d ragdb -c "TRUNCATE users RESTART IDENTITY CASCADE;"
```

## 📦 패키지 설치 (로컬 개발)

Docker 없이 로컬에서 개발하려면:

```bash
cd backend
pip install -r requirements.txt

# 또는
poetry install
```

## 🔧 환경변수 (.env 파일)

```env
# OpenAI API
OPENAI_API_KEY=sk-your-key-here

# JWT
JWT_SECRET_KEY=your-super-secret-key

# PostgreSQL (Docker 사용 시)
POSTGRES_USER=raguser
POSTGRES_PASSWORD=ragpassword
POSTGRES_DB=ragdb

# PostgreSQL (로컬 실행 시)
DATABASE_URL=postgresql://raguser:ragpassword@localhost:5432/ragdb
```

## 🎯 변경 사항

### 이전 (JSON 파일)
```python
# backend/data/users.json에 저장
{
  "username1": { ... }
}
```

### 현재 (PostgreSQL)
```python
# PostgreSQL 데이터베이스에 저장
# SQLAlchemy ORM 사용
# 트랜잭션, 인덱스, 동시성 지원
```

### 새로운 파일들
- `backend/database.py` - DB 연결 및 모델
- `backend/auth.py` - 완전히 재작성 (PostgreSQL 사용)
- `docker-compose.yml` - PostgreSQL 서비스 추가

## 🔐 보안 개선사항

✅ **동시성 문제 해결** - 여러 요청 동시 처리 가능
✅ **트랜잭션 지원** - 데이터 일관성 보장
✅ **인덱싱** - username, email 고속 조회
✅ **타임스탬프** - created_at, updated_at 자동 관리
✅ **비밀번호 검증** - 이메일 중복 체크

## 🧪 테스트

### API 테스트
```bash
# 회원가입
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "password123",
    "full_name": "Test User"
  }'

# 로그인
curl -X POST http://localhost:8000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "password123"
  }'
```

### DB 연결 테스트
```bash
# 헬스체크
curl http://localhost:8000/api/health

# 예상 출력:
# {
#   "status": "ok",
#   "rag_initialized": true,
#   "database_connected": true,
#   "openai_key_set": true,
#   "projects_count": 1
# }
```

## 🐛 문제 해결

### PostgreSQL 컨테이너가 시작 안됨
```bash
# 로그 확인
docker-compose logs postgres

# 포트 충돌 확인
lsof -i :5432

# 다시 시작
docker-compose restart postgres
```

### "relation users does not exist" 에러
```bash
# 테이블이 생성되지 않음 - 백엔드 재시작
docker-compose restart backend

# 또는 수동으로 테이블 생성
docker exec -it rag-backend python -c "from database import init_db; init_db()"
```

### 패키지 설치 오류
```bash
# psycopg2 오류 (Mac)
brew install postgresql@15
pip install psycopg2-binary

# 또는 Docker 재빌드
docker-compose build --no-cache backend
```

## 📈 다음 단계

추가로 구현 가능한 기능들:

- [ ] 이메일 인증
- [ ] 비밀번호 재설정
- [ ] 리프레시 토큰
- [ ] 사용자 프로필 편집
- [ ] 계정 비활성화/삭제
- [ ] 관리자 권한
- [ ] OAuth 로그인 (Google, GitHub)

## 🎉 완료!

이제 프로덕션 레벨의 인증 시스템을 갖추었습니다!

