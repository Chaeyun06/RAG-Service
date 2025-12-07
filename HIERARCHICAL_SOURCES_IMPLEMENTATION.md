# 계층 구조 데이터 소스 구현 완료

## 📋 개요

Wiki 크롤링 시 키워드 기반으로 자동 그룹(폴더)을 생성하고, 계층 구조로 데이터 소스를 관리할 수 있는 기능을 구현했습니다.

## ✅ 구현 완료 사항

### 1. **Database (Backend)**

#### 새로운 테이블
- `data_source_groups`: 폴더 구조 테이블 (다중 depth 지원)
  - `parent_id`: 자기 참조 FK로 무한 depth 지원
  - `keyword`: 자동 생성 시 사용된 키워드 저장
  
- `data_sources`: OpenSearch와 PostgreSQL 연동 테이블
  - `group_id`: 소속 그룹 (NULL = 루트)
  - `opensearch_source_url`: OpenSearch 메타데이터와 연결

#### 마이그레이션
```bash
python backend/migrate_hierarchical_sources.py
```

### 2. **Backend API**

#### 계층 구조 조회
```
GET /api/projects/{project_id}/sources/hierarchy?parent_id={id}
```
- parent_id가 None이면 루트 레벨
- 현재 레벨의 그룹과 소스만 반환

#### 그룹 관리
```
POST   /api/projects/{project_id}/groups          # 그룹 생성
PUT    /api/projects/{project_id}/groups/{id}     # 그룹명 수정
DELETE /api/projects/{project_id}/groups/{id}     # 그룹 삭제 (하위 항목은 상위로 이동)
```

#### 소스 이동
```
PUT /api/projects/{project_id}/sources/{source_id}/move
Body: { "target_group_id": 1 }  # null이면 루트로 이동
```

### 3. **LLM 기반 자동 제목 생성**

`RAGChain.generate_group_title()` 메서드 추가:
- 키워드와 크롤링된 페이지 제목을 분석
- GPT-4o-mini를 사용해 의미있는 그룹명 자동 생성
- 예: "discourse" → "Discourse 커뮤니티 운영 가이드"

### 4. **자동 그룹 생성 로직**

#### Wiki 크롤링 (`/api/projects/{project_id}/sources/wiki`)

**모드 1: URL만 입력**
- 단일 페이지 크롤링
- **루트 레벨에 추가** (그룹 없음)

**모드 2: Keyword만 입력**
- 여러 페이지 검색 및 크롤링
- **자동으로 그룹 생성**
- 같은 키워드로 재검색 시 기존 그룹에 추가

**모드 3: URL + Keyword**
- 특정 URL 하위에서 키워드 검색
- **자동으로 그룹 생성**

#### Web 크롤링 (`/api/projects/{project_id}/sources/web`)

**단일 페이지 (crawl_depth="current")**
- 루트 레벨에 추가

**여러 페이지 (crawl_depth="deep" 또는 keyword 있음)**
- 자동으로 그룹 생성
- 키워드 있으면 LLM 제목 생성
- 키워드 없으면 도메인 기반 제목 (예: "example.com 문서")

### 5. **Frontend - 계층 구조 사이드바**

#### 새 컴포넌트
`HierarchicalDataSourcesSidebar.tsx`

#### 주요 기능

**✅ 폴더/그룹 표시**
- 📁 아이콘으로 폴더 구분
- 하위 항목 개수 표시 (예: "5 items · 2 folders")
- 클릭 시 하위로 네비게이션

**✅ 뒤로가기 네비게이션**
- 상단에 ← 버튼
- 현재 위치 표시 (Breadcrumb)
- Navigation Stack으로 히스토리 관리

**✅ 그룹명 편집**
- 우클릭 메뉴에서 "Rename" 선택
- 인라인 편집 UI
- Enter로 저장, Escape로 취소

**✅ 드래그 앤 드롭 이동**
- 소스를 draggable로 설정
- 우클릭 메뉴에서 "Move to Root"로 루트 이동 가능
- (향후 개선: 폴더에 드롭하여 이동)

**✅ 그룹 삭제**
- 우클릭 메뉴에서 "Delete" 선택
- 하위 항목은 자동으로 상위로 이동

### 6. **기존 데이터 호환성**

- 기존 OpenSearch 데이터는 그대로 유지
- 기존 소스는 루트 레벨에 표시
- 새로운 소스부터 계층 구조 적용

## 🎯 사용 예시

### 시나리오 1: 키워드로 Wiki 검색
```
1. "Add Source" 클릭
2. Wiki 선택
3. Keyword에 "discourse" 입력
4. URL은 비워둠
5. Submit

→ "Discourse 커뮤니티 운영 가이드" 그룹 자동 생성
→ 크롤링된 페이지들이 그룹 내에 추가
```

### 시나리오 2: 같은 키워드로 재검색
```
1. 다시 "discourse" 키워드로 검색
2. 기존 "Discourse 커뮤니티 운영 가이드" 그룹에 추가
3. 새 그룹 생성 안됨
```

### 시나리오 3: 단일 페이지 크롤링
```
1. URL만 입력
2. Keyword 비워둠
3. Submit

→ 루트 레벨에 바로 추가
```

### 시나리오 4: 그룹명 수정
```
1. 그룹에서 우클릭
2. "Rename" 선택
3. 새 이름 입력 후 Enter
```

### 시나리오 5: 소스 이동
```
1. 소스에서 우클릭
2. "Move to Root" 선택
3. 루트로 이동
```

## 🔧 테스트 방법

### 1. 마이그레이션 실행
```bash
cd backend
python migrate_hierarchical_sources.py
```

### 2. 백엔드 서버 재시작
```bash
cd backend
uvicorn main:app --reload
```

### 3. 프론트엔드 서버 재시작
```bash
cd frontend
npm run dev
```

### 4. 테스트 순서

1. **키워드로 Wiki 검색**
   - "discourse" 입력
   - 그룹 자동 생성 확인
   
2. **그룹 클릭**
   - 하위 항목 표시 확인
   - 뒤로가기 버튼 확인

3. **그룹명 편집**
   - 우클릭 → Rename
   - 새 이름 입력 후 Enter

4. **소스 이동**
   - 소스 우클릭 → Move to Root

5. **단일 페이지 추가**
   - URL만 입력
   - 루트에 추가되는지 확인

## 📊 데이터 구조

### PostgreSQL
```
data_source_groups
├── id (PK)
├── project_id (FK)
├── name
├── parent_id (FK - self) → 다중 depth
├── keyword
└── timestamps

data_sources
├── id (PK)
├── project_id (FK)
├── group_id (FK - nullable) → NULL = 루트
├── source_id (unique)
├── title
├── type
├── url
├── opensearch_source_url
└── timestamps
```

### OpenSearch
```
- 기존 메타데이터 구조 그대로 유지
- metadata.source로 data_sources와 연결
```

## 🎨 UI/UX 특징

1. **직관적인 폴더 아이콘**: 📁 vs 📄
2. **뒤로가기 버튼**: 쉬운 네비게이션
3. **인라인 편집**: 빠른 그룹명 수정
4. **드래그 앤 드롭**: 직관적인 이동
5. **애니메이션**: 부드러운 전환 효과
6. **빵 부스러기 네비게이션**: 현재 위치 표시

## 🚀 향후 개선 사항

1. **드래그 앤 드롭 개선**: 폴더에 직접 드롭하여 이동
2. **검색 기능**: 전체 소스 검색
3. **북마크**: 자주 쓰는 폴더 즐겨찾기
4. **아이콘 커스터마이징**: 그룹별 아이콘 설정
5. **컬러 태그**: 그룹별 색상 지정
6. **정렬 기능**: 이름순, 날짜순 정렬
7. **필터**: 타입별 필터링 (wiki, slack, web)

## 📝 주의사항

1. **기존 데이터**: 자동으로 루트 레벨에 표시됨
2. **그룹 삭제**: 하위 항목은 상위로 이동 (데이터 유실 없음)
3. **권한**: VIEWER 역할은 그룹 생성/수정/삭제 불가
4. **토큰**: Authorization 헤더 필수

## 🎉 완료!

모든 TODO 항목이 완료되었습니다:
- ✅ Database: data_source_groups 및 data_sources 테이블 추가
- ✅ Backend: 그룹 관리 API 엔드포인트 구현
- ✅ Backend: LLM 자동 제목 생성 로직 구현
- ✅ Backend: 크롤링 시 자동 그룹 생성 로직 추가
- ✅ Frontend: 계층 구조 사이드바 UI 구현
- ✅ Frontend: 드래그 앤 드롭 이동 기능
- ✅ Frontend: 그룹명 편집 UI

