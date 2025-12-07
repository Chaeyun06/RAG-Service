# Source Access Restrictions Guide

## 개요

프로젝트의 각 데이터 소스(Wiki, Slack 등)에 대해 특정 멤버의 접근을 제한할 수 있는 기능입니다.

## 주요 기능

### 1. 소스별 멤버 접근 차단
- 프로젝트 Owner 또는 Admin은 특정 소스에 대해 멤버의 접근을 차단할 수 있습니다
- 차단된 멤버는 해당 소스의 데이터를 검색하거나 조회할 수 없습니다
- Owner는 차단 대상에서 제외됩니다 (항상 모든 소스에 접근 가능)

### 2. 관리 UI
- **위치**: 각 데이터 소스의 Settings 메뉴 (점 3개 아이콘 → Settings)
- **Access Restrictions 섹션**:
  - 현재 차단된 멤버 목록 표시
  - 차단 가능한 멤버 목록 (Owner 제외)
  - 클릭 한 번으로 차단/해제 가능

## 사용 방법

### 소스 설정 열기
1. 프로젝트 페이지에서 왼쪽 사이드바의 데이터 소스 목록을 확인
2. 원하는 소스에 마우스를 올리면 나타나는 점 3개 아이콘 클릭
3. "Settings" 메뉴 선택

### 멤버 차단하기
1. Source Settings 모달에서 "Access Restrictions" 섹션으로 스크롤
2. "Block Member" 목록에서 차단할 멤버 찾기
3. 멤버 옆의 "Block" 버튼 클릭
4. 차단된 멤버는 "Blocked Members" 섹션으로 이동

### 멤버 차단 해제하기
1. "Blocked Members" 목록에서 해제할 멤버 찾기
2. "Unblock" 버튼 클릭
3. 해제된 멤버는 다시 "Block Member" 목록으로 이동

## 데이터베이스 구조

### SourceRestriction 테이블
```sql
CREATE TABLE source_restrictions (
    id INTEGER PRIMARY KEY,
    project_id INTEGER REFERENCES projects(id),
    source_id VARCHAR(255),  -- 데이터 소스 ID
    user_id INTEGER REFERENCES users(id),  -- 차단된 사용자
    created_at DATETIME
);
```

## API 엔드포인트

### 1. 차단 목록 조회
```
GET /api/projects/{project_id}/sources/{source_id}/restrictions
```
- 권한: Admin 이상
- 응답: 차단된 사용자 목록

### 2. 멤버 차단
```
POST /api/projects/{project_id}/sources/{source_id}/restrictions
Body: { "user_id": 123 }
```
- 권한: Admin 이상
- Owner는 차단 불가

### 3. 차단 해제
```
DELETE /api/projects/{project_id}/sources/{source_id}/restrictions/{restriction_id}
```
- 권한: Admin 이상

## 권한 체계

| 역할 | 차단 가능 여부 | 차단 대상 가능 여부 |
|------|---------------|-------------------|
| Owner | ✅ | ❌ (항상 접근 가능) |
| Admin | ✅ | ✅ |
| Member | ❌ | ✅ |
| Viewer | ❌ | ✅ |

## 마이그레이션

데이터베이스에 새 테이블을 추가하려면:

```bash
cd backend
python migrate_source_restrictions.py
```

또는 서버 재시작 시 자동으로 테이블이 생성됩니다.

## 주의사항

1. **Owner 권한**: 프로젝트 Owner는 항상 모든 소스에 접근할 수 있으며, 차단 대상이 될 수 없습니다.

2. **Admin 권한 필요**: 소스 접근 제한 기능은 Admin 이상의 권한이 필요합니다.

3. **실시간 적용**: 차단/해제는 즉시 적용되며, 차단된 사용자는 해당 소스의 데이터를 검색할 수 없습니다.

4. **UI 자동 새로고침**: 차단/해제 후 목록이 자동으로 새로고침됩니다.

## 향후 개선 사항

- [ ] 소스별 읽기/쓰기 권한 세분화
- [ ] 역할별 기본 권한 설정
- [ ] 차단 이유 메모 추가
- [ ] 차단 기록 로그 보기
- [ ] 벌크 차단/해제 기능

