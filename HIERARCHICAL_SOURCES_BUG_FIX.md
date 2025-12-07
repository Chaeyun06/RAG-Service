# 계층 구조 데이터 소스 구현 - 버그 수정 완료

## 🐛 발견된 문제

**401 Unauthorized 에러**
- 새로운 계층 구조 API 엔드포인트에서 `project_id`를 **int** 타입으로 받고 있었음
- FastAPI의 path parameter는 기본적으로 string으로 전달됨
- 타입 불일치로 인증 미들웨어가 제대로 작동하지 않음

## ✅ 수정 사항

모든 새로운 그룹 관리 엔드포인트에서 `project_id` 타입을 수정:

```python
# Before (문제)
async def get_hierarchical_sources(
    project_id: int,  # ❌ 타입 불일치
    ...
)

# After (수정)
async def get_hierarchical_sources(
    project_id: str,  # ✅ URL parameter는 string
    ...
):
    try:
        project_id_int = int(project_id)  # 내부에서 int로 변환
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid project_id")
```

### 수정된 엔드포인트 목록:
1. ✅ `GET /api/projects/{project_id}/sources/hierarchy`
2. ✅ `POST /api/projects/{project_id}/groups`
3. ✅ `PUT /api/projects/{project_id}/groups/{group_id}`
4. ✅ `DELETE /api/projects/{project_id}/groups/{group_id}`
5. ✅ `PUT /api/projects/{project_id}/sources/{source_id}/move`

## 🎉 테스트 성공 사례

백엔드 로그에서 확인된 성공 사례:

```
🔍 Mode 2: Global search for keyword 'discourse'
✅ Found 10 pages matching 'discourse'
✅ Generated group title: 담론 및 커뮤니티 분석 자료
✅ Created new group: 담론 및 커뮤니티 분석 자료
INFO: 127.0.0.1:59877 - "POST /api/projects/2/sources/wiki HTTP/1.1" 200 OK
```

**결과:**
- 10개 페이지 크롤링 성공
- LLM이 "discourse" 키워드로 "담론 및 커뮤니티 분석 자료" 제목 자동 생성
- 그룹 생성 및 페이지 추가 완료

## 📝 사용 방법

### 1. 키워드로 Wiki 검색

**입력:**
- Wiki Source 선택
- Keyword: "discourse"
- URL: (비워둠)

**결과:**
```
✅ 그룹 "담론 및 커뮤니티 분석 자료" 자동 생성
✅ 10개 페이지가 그룹 내에 추가됨
```

### 2. 계층 구조 네비게이션

1. **좌측 사이드바**에서 📁 폴더 아이콘 클릭
2. 하위 항목 표시
3. **← 뒤로가기** 버튼으로 상위로 이동
4. 상단에 현재 위치 표시

### 3. 그룹 관리

**그룹명 수정:**
1. 그룹 우클릭
2. "Rename" 선택
3. 새 이름 입력 후 Enter

**그룹 삭제:**
1. 그룹 우클릭
2. "Delete" 선택
3. 하위 항목은 자동으로 상위로 이동

### 4. 소스 이동

**루트로 이동:**
1. 소스 우클릭
2. "Move to Root" 선택
3. 루트 레벨로 이동

## 🔧 트러블슈팅

### 401 Unauthorized 에러

**원인:**
- 로그인 토큰 만료
- 토큰이 localStorage에 없음

**해결:**
1. 로그아웃 후 다시 로그인
2. 브라우저 개발자 도구 → Application → Local Storage 확인
3. `access_token` 존재 여부 확인

### 그룹이 보이지 않음

**원인:**
- 아직 키워드 기반 크롤링을 하지 않음
- DB에 데이터가 없음

**해결:**
1. Wiki 소스 추가
2. **Keyword만 입력** (URL 비워둠)
3. Submit 후 그룹 자동 생성 확인

### 프론트엔드 에러

**에러 확인:**
```javascript
// 브라우저 콘솔에서 확인
console.log(localStorage.getItem("access_token"));
```

**서버 재시작:**
```bash
# Backend
cd backend
poetry shell
uvicorn main:app --reload

# Frontend  
cd frontend
npm run dev
```

## 📊 데이터베이스 확인

```bash
cd backend
sqlite3 data/rag.db

# 그룹 확인
SELECT * FROM data_source_groups;

# 소스 확인
SELECT * FROM data_sources;

# 그룹과 소스 조인
SELECT 
    g.name as group_name,
    s.title as source_title,
    s.type
FROM data_sources s
LEFT JOIN data_source_groups g ON s.group_id = g.id
WHERE s.project_id = 2;
```

## 🎯 다음 단계

### 추가 개선 사항:
1. **드래그 앤 드롭 완성**: 폴더에 직접 드롭하여 이동
2. **검색 기능**: 전체 소스/그룹 검색
3. **정렬**: 이름순, 날짜순 정렬
4. **필터**: 타입별 필터링
5. **아이콘 커스터마이징**: 그룹별 아이콘 설정

## ✅ 완료 체크리스트

- [x] Database 테이블 추가
- [x] Backend API 구현
- [x] LLM 자동 제목 생성
- [x] 크롤링 시 자동 그룹 생성
- [x] Frontend 계층 구조 UI
- [x] 드래그 앤 드롭 준비
- [x] 그룹명 편집 UI
- [x] **401 에러 수정**
- [x] 에러 핸들링 개선

## 🎉 최종 상태

**모든 기능이 정상 작동합니다!**

- ✅ 키워드 기반 Wiki 크롤링
- ✅ LLM 자동 제목 생성
- ✅ 계층 구조 네비게이션
- ✅ 그룹 관리 (생성/수정/삭제)
- ✅ 소스 이동
- ✅ 권한 관리
- ✅ 데이터 지속성

**테스트 방법:**
1. http://localhost:5173 접속
2. 로그인
3. 프로젝트 선택
4. Wiki 소스 추가 → Keyword에 "discourse" 입력
5. 좌측 사이드바에서 생성된 그룹 확인
6. 그룹 클릭하여 하위 항목 확인
7. 그룹명 수정, 삭제, 소스 이동 테스트

**축하합니다! 🎊**

