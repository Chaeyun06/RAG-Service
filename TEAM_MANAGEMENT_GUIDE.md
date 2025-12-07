# Team Management Feature

## 개요
프로젝트에 팀 멤버를 추가하고 관리할 수 있는 기능이 추가되었습니다.

## 주요 기능

### 1. 프로젝트 생성 시 팀 멤버 추가
- 프로젝트 생성 모달에서 팀 멤버를 초대할 수 있습니다
- 이름 또는 이메일로 사용자를 검색합니다
- 동명이인이 있을 경우 이메일과 함께 표시되어 정확한 사용자를 선택할 수 있습니다

### 2. 프로젝트 팀 관리
- Project 페이지에서 "Team" 버튼을 클릭하여 팀 관리 패널을 열 수 있습니다
- 팀 멤버 추가/제거가 가능합니다
- 멤버의 역할을 변경할 수 있습니다 (Owner/Admin만 가능)

### 3. 역할 기반 권한
- **Owner**: 프로젝트 소유자, 모든 권한
- **Admin**: 관리자, 멤버 관리 및 프로젝트 설정 변경 가능
- **Member**: 일반 멤버, 프로젝트 데이터 읽기/쓰기 가능
- **Viewer**: 뷰어, 프로젝트 데이터 읽기만 가능

## 데이터베이스 마이그레이션

새로운 테이블이 추가되었습니다:
- `projects`: 프로젝트 정보
- `project_members`: 프로젝트 멤버십 및 역할

### 마이그레이션 실행

```bash
cd backend
python migrate_db.py
```

## API 엔드포인트

### 사용자 검색
```
GET /api/users/search?query={search_term}
```

### 프로젝트 관리
```
GET /api/projects                    # 사용자의 모든 프로젝트 조회
POST /api/projects                   # 새 프로젝트 생성 (member_ids 포함)
GET /api/projects/{project_id}       # 특정 프로젝트 조회
DELETE /api/projects/{project_id}    # 프로젝트 삭제
```

### 팀 멤버 관리
```
POST /api/projects/{project_id}/members              # 멤버 추가
DELETE /api/projects/{project_id}/members/{member_id} # 멤버 제거
PUT /api/projects/{project_id}/members/{member_id}/role # 역할 변경
```

## 프론트엔드 컴포넌트

### 새로운 컴포넌트
1. **TeamMemberSelector**: 팀 멤버 검색 및 선택 컴포넌트
2. **TeamManagementPanel**: 프로젝트 페이지의 팀 관리 패널

### 업데이트된 컴포넌트
1. **CreateProjectModal**: 2단계 프로세스로 변경 (프로젝트 정보 → 팀 멤버 추가)
2. **ProjectCard**: 새로운 데이터 구조에 맞게 업데이트
3. **Project**: 팀 관리 패널 통합

## 사용 방법

### 1. 프로젝트 생성 시 팀 멤버 초대
1. Dashboard에서 "New Project" 클릭
2. 프로젝트 이름과 설명 입력
3. "Next: Add Team" 클릭
4. 검색창에 사용자 이름 또는 이메일 입력
5. 검색 결과에서 사용자 선택
6. "Create Project" 클릭

### 2. 기존 프로젝트에 멤버 추가
1. 프로젝트 페이지로 이동
2. 우측 상단의 "Team (N)" 버튼 클릭
3. 우측 패널이 팀 관리 패널로 전환
4. "+" 버튼 클릭하여 멤버 검색
5. 사용자 선택하여 추가

### 3. 멤버 역할 변경
1. 팀 관리 패널에서 멤버 찾기
2. 역할 드롭다운 선택
3. 새로운 역할 선택 (Owner와 Admin만 가능)

### 4. 멤버 제거
1. 팀 관리 패널에서 멤버 찾기
2. 휴지통 아이콘 클릭
3. 확인 대화상자에서 "Remove" 클릭

## 주의사항

- Owner는 제거할 수 없습니다
- Owner만 프로젝트를 삭제할 수 있습니다
- Admin과 Owner만 멤버를 관리할 수 있습니다
- 본인의 역할은 변경할 수 없습니다

## 향후 개발 계획

- [ ] 이메일 초대 기능 (시스템에 등록되지 않은 사용자 초대)
- [ ] 멤버별 활동 로그
- [ ] 세부 권한 설정 (데이터 소스별 접근 권한 등)
- [ ] 팀 멤버에게 알림 전송

