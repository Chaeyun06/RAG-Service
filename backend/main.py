from fastapi import FastAPI, HTTPException, UploadFile, File, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict
from contextlib import asynccontextmanager
import os
import uuid
from datetime import datetime, timedelta
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from rag_chain import RAGChain
from database import (
    init_db, get_db, check_db_connection,
    Project, ProjectMember, ProjectRole, ProjectStatus,
    User as DBUser, SourceRestriction,
    DataSourceGroup, DataSource
)
from auth import (
    User, UserRegister, UserLogin, Token,
    create_user, authenticate_user, create_access_token,
    get_current_user, get_current_active_user,
    ACCESS_TOKEN_EXPIRE_MINUTES
)

# 환경변수 로드
load_dotenv()

# RAG 체인 전역 변수
rag_chain = None

# In-memory storage (실제 프로덕션에서는 DB 사용)
projects_db: Dict[str, dict] = {}
sources_db: Dict[str, List[dict]] = {}  # project_id -> sources list

@asynccontextmanager
async def lifespan(app: FastAPI):
    """서버 시작/종료 시 실행되는 lifespan 이벤트"""
    global rag_chain
    
    # Database 초기화
    print("🔄 Initializing database...")
    try:
        init_db()
        if check_db_connection():
            print("✅ Database connected successfully")
        else:
            print("⚠️ Database connection failed, but server will continue")
    except Exception as e:
        print(f"⚠️ Database initialization failed: {e}")
        print("Server will start but authentication features may not work")
    
    # RAG Chain 초기화
    try:
        rag_chain = RAGChain()
        rag_chain.initialize()
        print("✅ RAG Chain initialized successfully")
    except Exception as e:
        print(f"⚠️ RAG Chain initialization failed: {e}")
        print("Server will start but RAG features may not work")
    
    # 기본 프로젝트 생성 (RAG 초기화와 관계없이 항상 실행)
    _create_default_projects()
    
    yield
    
    # Shutdown (필요시 cleanup 코드 추가)
    print("🔻 Shutting down...")


def _create_default_projects():
    """기본 프로젝트 생성 - 더 이상 사용하지 않음 (각 사용자가 자신의 프로젝트를 생성)"""
    # 기본 프로젝트 생성 제거: 각 사용자가 로그인 후 자신의 프로젝트를 만들도록 변경
    print("✅ Skipping default project creation - users will create their own projects")



app = FastAPI(title="RAG API", version="1.0.0", lifespan=lifespan)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:5174",
        "http://localhost:8080",
        "http://localhost:8082",
        "http://localhost:8083",  # 추가
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== Request/Response Models ====================

# User Search Models
class UserSearchResult(BaseModel):
    id: int
    username: str
    email: str
    full_name: Optional[str] = None

class UserSearchResponse(BaseModel):
    users: List[UserSearchResult]

# Team Member Models
class TeamMemberBase(BaseModel):
    user_id: int
    role: str  # owner, admin, member, viewer

class TeamMemberAdd(BaseModel):
    user_id: int
    role: Optional[str] = "member"

class TeamMemberResponse(BaseModel):
    id: int
    user_id: int
    username: str
    email: str
    full_name: Optional[str]
    role: str
    added_at: str

# Project Models (Updated)
class ProjectCreate(BaseModel):
    name: str
    description: str
    member_ids: Optional[List[int]] = []  # 초기 팀 멤버 ID 리스트
    status: Optional[str] = "ACTIVE"  # 기본값: ACTIVE (대문자)

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None

class ProjectResponse(BaseModel):
    id: int
    name: str
    description: str
    owner_id: int
    owner_username: str
    status: str
    created_at: str
    updated_at: str
    members: List[TeamMemberResponse]
    sourcesCount: int = 0  # 나중에 소스 연결 시 업데이트

class ProjectsListResponse(BaseModel):
    projects: List[ProjectResponse]

# Data Source Models
class DataSourceCreate(BaseModel):
    type: str  # wiki, slack, file
    title: str
    url: Optional[str] = None

# Wiki URL 임베딩 요청 모델
class WikiEmbedRequest(BaseModel):
    url: Optional[str] = None  # Wiki URL (단일 페이지 또는 검색 범위)
    keyword: Optional[str] = None  # 검색 키워드 (선택사항)
    max_pages: Optional[int] = 10  # 최대 추가할 페이지 수

class WikiEmbedResponse(BaseModel):
    status: str  # "success", "processing", "error"
    source_id: str
    titles: List[str]  # 추가된 페이지 제목들
    chunks_added: int
    pages_found: int
    message: str

# Slack 연동 요청/응답 모델
class SlackEmbedRequest(BaseModel):
    channel_name: str
    days: Optional[int] = 30  # 기본 30일
    custom_title: Optional[str] = None  # 사용자 지정 제목

class SlackEmbedResponse(BaseModel):
    status: str  # "success", "error"
    source_id: str
    title: str
    chunks_added: int
    messages_count: int
    message: str

# Web Crawling 요청/응답 모델
class WebCrawlRequest(BaseModel):
    url: str
    crawl_depth: Optional[str] = "current"  # "current" or "deep"
    keyword: Optional[str] = None  # 검색 키워드 필터
    max_pages: Optional[int] = 50  # 최대 크롤링 페이지 수

class WebCrawlResponse(BaseModel):
    status: str  # "success", "error"
    source_id: str
    title: str
    chunks_added: int
    pages_crawled: int
    message: str

# Jira 연동 요청/응답 모델
class JiraEmbedRequest(BaseModel):
    url: Optional[str] = None  # Jira URL (스프린트 또는 에픽)
    project_key: Optional[str] = None  # 프로젝트 키 (예: KF)
    sprint_id: Optional[str] = None  # 스프린트 ID
    epic_key: Optional[str] = None  # 에픽 키 (예: KF-123)

class JiraEmbedResponse(BaseModel):
    status: str  # "success", "error"
    source_id: str
    title: str
    chunks_added: int
    issues_count: int
    message: str
    hierarchy: List[Dict]  # 계층 구조

class DataSourceResponse(BaseModel):
    id: str
    type: str
    title: str
    url: Optional[str] = None
    lastSynced: str
    status: str
    blocked_users: List[int] = []  # 차단된 사용자 ID 목록
    group_id: Optional[int] = None  # 소속 그룹 ID (None = 루트)

# Hierarchical Data Source Group Models
class DataSourceGroupCreate(BaseModel):
    name: str
    parent_id: Optional[int] = None
    keyword: Optional[str] = None

class DataSourceGroupUpdate(BaseModel):
    name: str

class DataSourceGroupResponse(BaseModel):
    id: int
    name: str
    parent_id: Optional[int] = None
    keyword: Optional[str] = None
    created_at: str
    updated_at: str
    children_count: int = 0
    sources_count: int = 0

class DataSourceMoveRequest(BaseModel):
    target_group_id: Optional[int] = None  # None = move to root

class HierarchicalSourcesResponse(BaseModel):
    groups: List[DataSourceGroupResponse]
    sources: List[DataSourceResponse]

class DataSourcesListResponse(BaseModel):
    sources: List[DataSourceResponse]

# Query Models
class QueryRequest(BaseModel):
    question: str
    source_ids: Optional[List[str]] = None  # 선택된 소스 ID 목록 (없으면 전체 검색)

class Source(BaseModel):
    id: str
    type: str
    title: str
    excerpt: str
    relevance: int
    url: Optional[str] = None

class QueryResponse(BaseModel):
    answer: str
    sources: List[Source] = []

class HealthResponse(BaseModel):
    status: str
    message: str


# ==================== Health Endpoints ====================

@app.get("/", response_model=HealthResponse)
async def root():
    """헬스 체크 엔드포인트"""
    return {
        "status": "ok",
        "message": "RAG API is running"
    }

@app.get("/api/health")
async def health():
    """상세 헬스 체크"""
    return {
        "status": "ok",
        "rag_initialized": rag_chain is not None,
        "database_connected": check_db_connection(),
        "openai_key_set": bool(os.getenv("OPENAI_API_KEY")),
        "projects_count": len(projects_db)
    }


# ==================== Authentication Endpoints ====================

@app.post("/api/auth/register", response_model=Token)
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """회원가입"""
    try:
        # 사용자 생성
        new_user = create_user(db, user_data)
        
        # JWT 토큰 생성
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": new_user.username},
            expires_delta=access_token_expires
        )
        
        # 비밀번호 제외하고 반환
        user_response = User(
            username=new_user.username,
            email=new_user.email,
            full_name=new_user.full_name,
            is_active=new_user.is_active
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": user_response
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")


@app.post("/api/auth/login", response_model=Token)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """로그인"""
    # 사용자 인증
    user = authenticate_user(db, user_data.username, user_data.password)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # JWT 토큰 생성
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.username},
        expires_delta=access_token_expires
    )
    
    # 비밀번호 제외하고 반환
    user_response = User(
        username=user.username,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active
    )
    
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": user_response
    }


@app.get("/api/auth/me", response_model=User)
async def get_me(current_user: User = Depends(get_current_active_user)):
    """현재 로그인한 사용자 정보 조회"""
    return current_user


# ==================== User Search Endpoints ====================

@app.get("/api/users/search", response_model=UserSearchResponse)
async def search_users(
    query: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    사용자 검색 (이름 또는 이메일로 검색)
    동명이인이 있을 경우 모두 반환
    """
    if not query or len(query) < 2:
        raise HTTPException(status_code=400, detail="Query must be at least 2 characters")
    
    # 이름, 사용자명, 이메일로 검색
    search_pattern = f"%{query}%"
    users = db.query(DBUser).filter(
        (DBUser.full_name.ilike(search_pattern)) |
        (DBUser.username.ilike(search_pattern)) |
        (DBUser.email.ilike(search_pattern))
    ).filter(
        DBUser.is_active == True
    ).limit(10).all()
    
    # 현재 사용자는 제외
    users = [u for u in users if u.username != current_user.username]
    
    return {
        "users": [
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name
            }
            for user in users
        ]
    }


# ==================== Project Endpoints ====================

def get_project_or_404(db: Session, project_id: int) -> Project:
    """프로젝트 조회 헬퍼"""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

def check_project_access(project: Project, user_id: int, required_role: Optional[str] = None):
    """프로젝트 접근 권한 확인"""
    # Owner는 항상 접근 가능
    if project.owner_id == user_id:
        return True
    
    # 멤버 확인
    member = next((m for m in project.members if m.user_id == user_id), None)
    if not member:
        raise HTTPException(status_code=403, detail="Access denied: You are not a member of this project")
    
    # 역할 확인 (필요한 경우)
    if required_role:
        role_hierarchy = {
            "viewer": 0,
            "member": 1,
            "admin": 2,
            "owner": 3
        }
        if role_hierarchy.get(member.role.value, 0) < role_hierarchy.get(required_role, 0):
            raise HTTPException(status_code=403, detail=f"Access denied: {required_role} role required")
    
    return True

def project_to_response(project: Project, db: Session = None) -> dict:
    """프로젝트를 응답 형식으로 변환"""
    members = []
    
    # Owner 추가
    if project.owner:
        members.append({
            "id": 0,  # Owner는 ProjectMember 테이블에 없으므로 0
            "user_id": project.owner.id,
            "username": project.owner.username,
            "email": project.owner.email,
            "full_name": project.owner.full_name,
            "role": "owner",
            "added_at": project.created_at.isoformat()
        })
    
    # 다른 멤버들 추가
    for member in project.members:
        members.append({
            "id": member.id,
            "user_id": member.user.id,
            "username": member.user.username,
            "email": member.user.email,
            "full_name": member.user.full_name,
            "role": member.role.value,
            "added_at": member.added_at.isoformat()
        })
    
    # 소스 개수 계산
    sources_count = 0
    if db:
        sources_count = db.query(DataSource).filter(
            DataSource.project_id == project.id
        ).count()
    
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description or "",
        "owner_id": project.owner_id,
        "owner_username": project.owner.username if project.owner else "",
        "status": project.status.value.lower() if hasattr(project.status, 'value') else str(project.status).lower(),
        "created_at": project.created_at.isoformat(),
        "updated_at": project.updated_at.isoformat(),
        "members": members,
        "sourcesCount": sources_count
    }

@app.get("/api/projects", response_model=ProjectsListResponse)
async def get_projects(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """현재 사용자가 접근 가능한 모든 프로젝트 조회"""
    from sqlalchemy.orm import joinedload
    from database import User as DBUser
    
    # 현재 사용자의 DB 정보 가져오기
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Owner인 프로젝트 + 멤버인 프로젝트
    owned_projects = db.query(Project).filter(
        Project.owner_id == db_user.id
    ).options(
        joinedload(Project.owner),
        joinedload(Project.members).joinedload(ProjectMember.user)
    ).all()
    
    member_projects = db.query(Project).join(
        ProjectMember, Project.id == ProjectMember.project_id
    ).filter(
        ProjectMember.user_id == db_user.id
    ).options(
        joinedload(Project.owner),
        joinedload(Project.members).joinedload(ProjectMember.user)
    ).all()
    
    # 중복 제거
    all_projects = {p.id: p for p in owned_projects + member_projects}.values()
    
    return {
        "projects": [project_to_response(p, db) for p in all_projects]
    }

@app.post("/api/projects", response_model=ProjectResponse)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """새 프로젝트 생성"""
    from database import User as DBUser
    
    # 현재 사용자의 DB 정보 가져오기
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # 프로젝트 생성
    new_project = Project(
        name=project_data.name,
        description=project_data.description,
        owner_id=db_user.id,
        status=ProjectStatus[project_data.status.upper()] if project_data.status else ProjectStatus.ACTIVE
    )
    db.add(new_project)
    db.flush()  # ID 생성을 위해 flush
    
    # 초기 멤버 추가 (있는 경우)
    if project_data.member_ids:
        for user_id in project_data.member_ids:
            # 사용자가 존재하는지 확인
            member_user = db.query(DBUser).filter(DBUser.id == user_id).first()
            if member_user:
                project_member = ProjectMember(
                    project_id=new_project.id,
                    user_id=user_id,
                    role=ProjectRole.MEMBER
                )
                db.add(project_member)
    
    db.commit()
    db.refresh(new_project)
    
    return project_to_response(new_project, db)

@app.get("/api/projects/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """특정 프로젝트 조회"""
    from database import User as DBUser
    from sqlalchemy.orm import joinedload
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    project = db.query(Project).filter(Project.id == project_id).options(
        joinedload(Project.owner),
        joinedload(Project.members).joinedload(ProjectMember.user)
    ).first()
    
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    check_project_access(project, db_user.id)
    
    return project_to_response(project, db)

@app.patch("/api/projects/{project_id}")
async def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """프로젝트 업데이트 (프로젝트 멤버 누구나 가능)"""
    from database import User as DBUser
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    project = get_project_or_404(db, project_id)
    
    # 프로젝트 멤버 또는 Owner인지 확인
    is_owner = project.owner_id == db_user.id
    is_member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == db_user.id
    ).first() is not None
    
    if not (is_owner or is_member):
        raise HTTPException(status_code=403, detail="Only project members can update the project")
    
    # 업데이트 가능한 필드들
    if project_data.name is not None:
        project.name = project_data.name
    if project_data.description is not None:
        project.description = project_data.description
    if project_data.status is not None:
        project.status = ProjectStatus[project_data.status.upper()]
    
    db.commit()
    db.refresh(project)
    
    return project_to_response(project, db)

@app.delete("/api/projects/{project_id}")
async def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """프로젝트 삭제 (Owner만 가능)"""
    from database import User as DBUser
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    project = get_project_or_404(db, project_id)
    
    if project.owner_id != db_user.id:
        raise HTTPException(status_code=403, detail="Only project owner can delete the project")
    
    db.delete(project)
    db.commit()
    
    return {"message": "Project deleted successfully"}


# ==================== Project Member Endpoints ====================

@app.post("/api/projects/{project_id}/members", response_model=TeamMemberResponse)
async def add_project_member(
    project_id: int,
    member_data: TeamMemberAdd,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """프로젝트에 멤버 추가 (Owner 또는 Admin만 가능)"""
    from database import User as DBUser
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    project = get_project_or_404(db, project_id)
    check_project_access(project, db_user.id, required_role="admin")
    
    # 추가할 사용자 확인
    new_member_user = db.query(DBUser).filter(DBUser.id == member_data.user_id).first()
    if not new_member_user:
        raise HTTPException(status_code=404, detail="User to add not found")
    
    # 이미 멤버인지 확인
    existing_member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id,
        ProjectMember.user_id == member_data.user_id
    ).first()
    
    if existing_member:
        raise HTTPException(status_code=400, detail="User is already a member of this project")
    
    # Owner는 멤버로 추가할 수 없음
    if project.owner_id == member_data.user_id:
        raise HTTPException(status_code=400, detail="Project owner cannot be added as a member")
    
    # 멤버 추가
    new_member = ProjectMember(
        project_id=project_id,
        user_id=member_data.user_id,
        role=ProjectRole(member_data.role) if member_data.role else ProjectRole.MEMBER
    )
    db.add(new_member)
    db.commit()
    db.refresh(new_member)
    
    return {
        "id": new_member.id,
        "user_id": new_member.user_id,
        "username": new_member_user.username,
        "email": new_member_user.email,
        "full_name": new_member_user.full_name,
        "role": new_member.role.value,
        "added_at": new_member.added_at.isoformat()
    }

@app.delete("/api/projects/{project_id}/members/{member_id}")
async def remove_project_member(
    project_id: int,
    member_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """프로젝트에서 멤버 제거 (Owner 또는 Admin만 가능)"""
    from database import User as DBUser
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    project = get_project_or_404(db, project_id)
    check_project_access(project, db_user.id, required_role="admin")
    
    # 멤버 조회
    member = db.query(ProjectMember).filter(
        ProjectMember.id == member_id,
        ProjectMember.project_id == project_id
    ).first()
    
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    db.delete(member)
    db.commit()
    
    return {"message": "Member removed successfully"}

@app.put("/api/projects/{project_id}/members/{member_id}/role")
async def update_member_role(
    project_id: int,
    member_id: int,
    role_data: TeamMemberAdd,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """프로젝트 멤버의 역할 변경 (Owner 또는 Admin만 가능)"""
    from database import User as DBUser
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    project = get_project_or_404(db, project_id)
    check_project_access(project, db_user.id, required_role="admin")
    
    # 멤버 조회
    member = db.query(ProjectMember).filter(
        ProjectMember.id == member_id,
        ProjectMember.project_id == project_id
    ).first()
    
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    # 역할 업데이트
    if role_data.role:
        member.role = ProjectRole(role_data.role)
        db.commit()
        db.refresh(member)
    
    return {"message": "Member role updated successfully"}


# ==================== Source Restriction Endpoints ====================

class SourceRestrictionRequest(BaseModel):
    user_id: int

@app.get("/api/projects/{project_id}/sources/{source_id}/restrictions")
async def get_source_restrictions(
    project_id: int,
    source_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """특정 소스의 차단된 멤버 목록 조회"""
    from database import User as DBUser
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    project = get_project_or_404(db, project_id)
    check_project_access(project, db_user.id, required_role="admin")
    
    # 차단된 사용자 목록 조회
    restrictions = db.query(SourceRestriction).filter(
        SourceRestriction.project_id == project_id,
        SourceRestriction.source_id == source_id
    ).all()
    
    blocked_users = []
    for restriction in restrictions:
        user = db.query(DBUser).filter(DBUser.id == restriction.user_id).first()
        if user:
            blocked_users.append({
                "id": restriction.id,
                "user_id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "blocked_at": restriction.created_at.isoformat()
            })
    
    return {"blocked_users": blocked_users}

@app.post("/api/projects/{project_id}/sources/{source_id}/restrictions")
async def add_source_restriction(
    project_id: int,
    source_id: str,
    restriction_data: SourceRestrictionRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """특정 소스에서 멤버 차단 (Owner 또는 Admin만 가능)"""
    from database import User as DBUser
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    project = get_project_or_404(db, project_id)
    check_project_access(project, db_user.id, required_role="admin")
    
    # Owner는 차단할 수 없음
    if project.owner_id == restriction_data.user_id:
        raise HTTPException(status_code=400, detail="Cannot restrict project owner")
    
    # 차단할 사용자가 프로젝트 멤버인지 확인
    is_member = (
        db.query(ProjectMember)
        .filter(ProjectMember.project_id == project_id, ProjectMember.user_id == restriction_data.user_id)
        .first()
    )
    
    if not is_member:
        raise HTTPException(status_code=400, detail="User is not a member of this project")
    
    # 이미 차단되어 있는지 확인
    existing_restriction = db.query(SourceRestriction).filter(
        SourceRestriction.project_id == project_id,
        SourceRestriction.source_id == source_id,
        SourceRestriction.user_id == restriction_data.user_id
    ).first()
    
    if existing_restriction:
        raise HTTPException(status_code=400, detail="User is already restricted from this source")
    
    # 차단 추가
    new_restriction = SourceRestriction(
        project_id=project_id,
        source_id=source_id,
        user_id=restriction_data.user_id
    )
    db.add(new_restriction)
    db.commit()
    db.refresh(new_restriction)
    
    return {"message": "User restricted from source successfully", "restriction_id": new_restriction.id}

@app.delete("/api/projects/{project_id}/sources/{source_id}/restrictions/{restriction_id}")
async def remove_source_restriction(
    project_id: int,
    source_id: str,
    restriction_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """특정 소스에서 멤버 차단 해제 (Owner 또는 Admin만 가능)"""
    from database import User as DBUser
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    project = get_project_or_404(db, project_id)
    check_project_access(project, db_user.id, required_role="admin")
    
    # 차단 정보 조회
    restriction = db.query(SourceRestriction).filter(
        SourceRestriction.id == restriction_id,
        SourceRestriction.project_id == project_id,
        SourceRestriction.source_id == source_id
    ).first()
    
    if not restriction:
        raise HTTPException(status_code=404, detail="Restriction not found")
    
    db.delete(restriction)
    db.commit()
    
    return {"message": "Restriction removed successfully"}


# ==================== Data Source Endpoints ====================
# TODO: 아래 엔드포인트들을 새로운 DB 기반 프로젝트 시스템으로 업데이트 필요


# ==================== Data Source Group Management Endpoints ====================

@app.get("/api/projects/{project_id}/sources/search")
async def search_all_sources(
    project_id: str,
    query: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    프로젝트의 모든 데이터 소스와 그룹을 검색 (모든 뎁스 포함)
    """
    # project_id를 int로 변환
    try:
        project_id_int = int(project_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid project_id")
    
    # 프로젝트 접근 권한 확인
    project = db.query(Project).filter(Project.id == project_id_int).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # 소유자이거나 멤버인지 확인
    is_owner = project.owner_id == db_user.id
    is_member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id_int,
        ProjectMember.user_id == db_user.id
    ).first() is not None
    
    if not (is_owner or is_member):
        raise HTTPException(status_code=403, detail="Not authorized to access this project")
    
    query_lower = query.lower()
    
    # 모든 그룹 검색 (모든 뎁스)
    all_groups = db.query(DataSourceGroup).filter(
        DataSourceGroup.project_id == project_id_int
    ).all()
    
    filtered_groups = []
    for group in all_groups:
        if query_lower in group.name.lower():
            children_count = db.query(DataSourceGroup).filter(
                DataSourceGroup.parent_id == group.id
            ).count()
            sources_count = db.query(DataSource).filter(
                DataSource.group_id == group.id
            ).count()
            
            filtered_groups.append({
                "id": group.id,
                "name": group.name,
                "parent_id": group.parent_id,
                "keyword": group.keyword,
                "created_at": group.created_at.isoformat(),
                "updated_at": group.updated_at.isoformat(),
                "children_count": children_count,
                "sources_count": sources_count
            })
    
    # 모든 소스 검색 (모든 뎁스)
    all_sources = db.query(DataSource).filter(
        DataSource.project_id == project_id_int
    ).all()
    
    filtered_sources = []
    import hashlib
    for source_db in all_sources:
        # 검색 조건: 제목, URL, 타입에 검색어가 포함되어 있는지 확인
        if (query_lower in source_db.title.lower() or 
            (source_db.url and query_lower in source_db.url.lower()) or
            query_lower in source_db.type.lower()):
            
            last_synced = source_db.updated_at.strftime("%Y-%m-%d %H:%M")
            correct_source_id = hashlib.md5(source_db.opensearch_source_url.encode()).hexdigest()[:16]
            
            # 차단된 사용자 목록
            restrictions = db.query(SourceRestriction).filter(
                SourceRestriction.project_id == project_id_int,
                SourceRestriction.source_id == correct_source_id
            ).all()
            blocked_users = [r.user_id for r in restrictions]
            
            filtered_sources.append({
                "id": correct_source_id,
                "type": source_db.type,
                "title": source_db.title,
                "url": source_db.url,
                "lastSynced": last_synced,
                "status": "ready",
                "blocked_users": blocked_users,
                "group_id": source_db.group_id
            })
    
    return {
        "groups": filtered_groups,
        "sources": filtered_sources
    }


@app.get("/api/projects/{project_id}/sources/hierarchy", response_model=HierarchicalSourcesResponse)
async def get_hierarchical_sources(
    project_id: str,  # URL parameter는 string으로 받아서 변환
    parent_id: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    계층 구조로 데이터 소스 조회
    parent_id가 None이면 루트 레벨, 있으면 해당 그룹의 하위 항목만 조회
    """
    # project_id를 int로 변환
    try:
        project_id_int = int(project_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid project_id")
    
    # 프로젝트 접근 권한 확인
    project = db.query(Project).filter(Project.id == project_id_int).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # 소유자이거나 멤버인지 확인
    is_owner = project.owner_id == db_user.id
    is_member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id_int,
        ProjectMember.user_id == db_user.id
    ).first() is not None
    
    if not (is_owner or is_member):
        raise HTTPException(status_code=403, detail="Not authorized to access this project")
    
    # 그룹 조회
    groups_query = db.query(DataSourceGroup).filter(
        DataSourceGroup.project_id == project_id_int,
        DataSourceGroup.parent_id == parent_id
    )
    groups = groups_query.all()
    
    groups_response = []
    for group in groups:
        children_count = db.query(DataSourceGroup).filter(
            DataSourceGroup.parent_id == group.id
        ).count()
        sources_count = db.query(DataSource).filter(
            DataSource.group_id == group.id
        ).count()
        
        groups_response.append({
            "id": group.id,
            "name": group.name,
            "parent_id": group.parent_id,
            "keyword": group.keyword,
            "created_at": group.created_at.isoformat(),
            "updated_at": group.updated_at.isoformat(),
            "children_count": children_count,
            "sources_count": sources_count
        })
    
    # 소스 조회 (DB + OpenSearch 결합)
    sources_db_query = db.query(DataSource).filter(
        DataSource.project_id == project_id_int,
        DataSource.group_id == parent_id
    )
    sources_db_items = sources_db_query.all()
    
    sources_response = []
    for source_db in sources_db_items:
        # OpenSearch에서 최신 동기화 정보 가져오기
        last_synced = source_db.updated_at.strftime("%Y-%m-%d %H:%M")
        
        # opensearch_source_url로부터 source_id 재계산
        import hashlib
        correct_source_id = hashlib.md5(source_db.opensearch_source_url.encode()).hexdigest()[:16]
        
        print(f"📋 DB source: title={source_db.title}, db_source_id={source_db.source_id}, calculated_id={correct_source_id}, url={source_db.opensearch_source_url[:100]}")
        
        # 차단된 사용자 목록
        restrictions = db.query(SourceRestriction).filter(
            SourceRestriction.project_id == project_id_int,
            SourceRestriction.source_id == correct_source_id
        ).all()
        blocked_users = [r.user_id for r in restrictions]
        
        sources_response.append({
            "id": correct_source_id,  # 재계산된 source_id 사용
            "type": source_db.type,
            "title": source_db.title,
            "url": source_db.url,
            "lastSynced": last_synced,
            "status": "ready",
            "blocked_users": blocked_users,
            "group_id": source_db.group_id
        })
    
    return {
        "groups": groups_response,
        "sources": sources_response
    }


@app.post("/api/projects/{project_id}/groups", response_model=DataSourceGroupResponse)
async def create_group(
    project_id: str,
    group: DataSourceGroupCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """새 데이터 소스 그룹 생성"""
    try:
        project_id_int = int(project_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid project_id")
    
    # 프로젝트 접근 권한 확인
    project = db.query(Project).filter(Project.id == project_id_int).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # 소유자이거나 admin/member인지 확인
    is_owner = project.owner_id == db_user.id
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id_int,
        ProjectMember.user_id == db_user.id
    ).first()
    
    if not is_owner and (not member or member.role == ProjectRole.VIEWER):
        raise HTTPException(status_code=403, detail="Not authorized to create groups")
    
    # parent_id 검증
    if group.parent_id:
        parent = db.query(DataSourceGroup).filter(
            DataSourceGroup.id == group.parent_id,
            DataSourceGroup.project_id == project_id_int
        ).first()
        if not parent:
            raise HTTPException(status_code=404, detail="Parent group not found")
    
    # 그룹 생성
    new_group = DataSourceGroup(
        project_id=project_id_int,
        name=group.name,
        parent_id=group.parent_id,
        keyword=group.keyword
    )
    db.add(new_group)
    db.commit()
    db.refresh(new_group)
    
    return {
        "id": new_group.id,
        "name": new_group.name,
        "parent_id": new_group.parent_id,
        "keyword": new_group.keyword,
        "created_at": new_group.created_at.isoformat(),
        "updated_at": new_group.updated_at.isoformat(),
        "children_count": 0,
        "sources_count": 0
    }


@app.put("/api/projects/{project_id}/groups/{group_id}", response_model=DataSourceGroupResponse)
async def update_group(
    project_id: str,
    group_id: int,
    group_update: DataSourceGroupUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """그룹명 수정"""
    try:
        project_id_int = int(project_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid project_id")
    
    # 권한 확인
    project = db.query(Project).filter(Project.id == project_id_int).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    is_owner = project.owner_id == db_user.id
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id_int,
        ProjectMember.user_id == db_user.id
    ).first()
    
    if not is_owner and (not member or member.role == ProjectRole.VIEWER):
        raise HTTPException(status_code=403, detail="Not authorized to update groups")
    
    # 그룹 조회 및 수정
    group = db.query(DataSourceGroup).filter(
        DataSourceGroup.id == group_id,
        DataSourceGroup.project_id == project_id_int
    ).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    group.name = group_update.name
    db.commit()
    db.refresh(group)
    
    children_count = db.query(DataSourceGroup).filter(
        DataSourceGroup.parent_id == group.id
    ).count()
    sources_count = db.query(DataSource).filter(
        DataSource.group_id == group.id
    ).count()
    
    return {
        "id": group.id,
        "name": group.name,
        "parent_id": group.parent_id,
        "keyword": group.keyword,
        "created_at": group.created_at.isoformat(),
        "updated_at": group.updated_at.isoformat(),
        "children_count": children_count,
        "sources_count": sources_count
    }


@app.delete("/api/projects/{project_id}/groups/{group_id}")
async def delete_group(
    project_id: str,
    group_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """그룹 삭제 (하위 항목들은 상위로 이동)"""
    try:
        project_id_int = int(project_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid project_id")
    
    # 권한 확인
    project = db.query(Project).filter(Project.id == project_id_int).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    is_owner = project.owner_id == db_user.id
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id_int,
        ProjectMember.user_id == db_user.id
    ).first()
    
    if not is_owner and (not member or member.role == ProjectRole.VIEWER):
        raise HTTPException(status_code=403, detail="Not authorized to delete groups")


@app.get("/api/projects/{project_id}/groups/{group_id}/sources")
async def get_group_all_sources(
    project_id: str,
    group_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """그룹 및 모든 하위 그룹의 소스 ID 목록 반환 (재귀적)"""
    try:
        project_id_int = int(project_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid project_id")
    
    # 권한 확인
    project = db.query(Project).filter(Project.id == project_id_int).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    is_owner = project.owner_id == db_user.id
    is_member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id_int,
        ProjectMember.user_id == db_user.id
    ).first() is not None
    
    if not (is_owner or is_member):
        raise HTTPException(status_code=403, detail="Not authorized to access this project")
    
    # 재귀적으로 모든 하위 그룹 ID 수집
    def get_all_child_group_ids(parent_id: int) -> List[int]:
        child_groups = db.query(DataSourceGroup).filter(
            DataSourceGroup.project_id == project_id_int,
            DataSourceGroup.parent_id == parent_id
        ).all()
        
        all_ids = [parent_id]
        for child in child_groups:
            all_ids.extend(get_all_child_group_ids(child.id))
        
        return all_ids
    
    # 현재 그룹 및 모든 하위 그룹 ID 가져오기
    all_group_ids = get_all_child_group_ids(group_id)
    
    # 해당 그룹들의 모든 소스 가져오기
    sources_db = db.query(DataSource).filter(
        DataSource.project_id == project_id_int,
        DataSource.group_id.in_(all_group_ids)
    ).all()
    
    # source_id 계산
    import hashlib
    source_ids = []
    for source_db in sources_db:
        correct_source_id = hashlib.md5(source_db.opensearch_source_url.encode()).hexdigest()[:16]
        source_ids.append(correct_source_id)
    
    return {"source_ids": source_ids}

    
    # 그룹 조회
    group = db.query(DataSourceGroup).filter(
        DataSourceGroup.id == group_id,
        DataSourceGroup.project_id == project_id_int
    ).first()
    
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    
    # 하위 그룹들을 상위로 이동
    db.query(DataSourceGroup).filter(
        DataSourceGroup.parent_id == group_id
    ).update({"parent_id": group.parent_id})
    
    # 하위 소스들을 상위로 이동
    db.query(DataSource).filter(
        DataSource.group_id == group_id
    ).update({"group_id": group.parent_id})
    
    # 그룹 삭제
    db.delete(group)
    db.commit()
    
    return {"message": "Group deleted successfully"}


@app.put("/api/projects/{project_id}/sources/{source_id}/move")
async def move_source(
    project_id: str,
    source_id: str,
    move_request: DataSourceMoveRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """소스를 다른 그룹으로 이동"""
    try:
        project_id_int = int(project_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid project_id")
    
    # 권한 확인
    project = db.query(Project).filter(Project.id == project_id_int).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    is_owner = project.owner_id == db_user.id
    member = db.query(ProjectMember).filter(
        ProjectMember.project_id == project_id_int,
        ProjectMember.user_id == db_user.id
    ).first()
    
    if not is_owner and (not member or member.role == ProjectRole.VIEWER):
        raise HTTPException(status_code=403, detail="Not authorized to move sources")
    
    # 소스 조회
    source = db.query(DataSource).filter(
        DataSource.source_id == source_id,
        DataSource.project_id == project_id_int
    ).first()
    
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    
    # target_group_id 검증
    if move_request.target_group_id:
        target_group = db.query(DataSourceGroup).filter(
            DataSourceGroup.id == move_request.target_group_id,
            DataSourceGroup.project_id == project_id_int
        ).first()
        if not target_group:
            raise HTTPException(status_code=404, detail="Target group not found")
    
    # 이동
    source.group_id = move_request.target_group_id
    db.commit()
    
    return {"message": "Source moved successfully"}


@app.get("/api/projects/{project_id}/sources", response_model=DataSourcesListResponse)
async def get_sources(
    project_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """프로젝트의 데이터 소스 조회 (OpenSearch에서 실시간 조회, 인증 필요, 소유자만 접근 가능)"""
    # TODO: DB 기반 프로젝트 접근 권한 확인으로 변경 필요
    
    # OpenSearch에서 실제 소스 목록 가져오기
    if rag_chain:
        sources = rag_chain.get_project_sources(project_id)
        
        # 각 소스별 차단된 사용자 목록 추가
        try:
            project_id_int = int(project_id)
            for source in sources:
                restrictions = db.query(SourceRestriction).filter(
                    SourceRestriction.project_id == project_id_int,
                    SourceRestriction.source_id == source["id"]
                ).all()
                source["blocked_users"] = [r.user_id for r in restrictions]
        except (ValueError, Exception) as e:
            print(f"Warning: Could not fetch restrictions for project {project_id}: {e}")
            for source in sources:
                source["blocked_users"] = []
        
        return {"sources": sources}
    
    # RAG chain이 없으면 빈 목록 반환
    return {"sources": []}

@app.get("/api/projects/{project_id}/sources/{source_id}/content")
async def get_source_content(
    project_id: str,
    source_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """특정 소스의 전체 컨텐츠 조회"""
    # 현재 사용자의 DB 정보 조회
    db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # 프로젝트 접근 권한 확인
    try:
        project_id_int = int(project_id)
        project = db.query(Project).filter(Project.id == project_id_int).first()
        
        if not project:
            raise HTTPException(status_code=404, detail="Project not found")
        
        # 프로젝트 멤버 확인
        is_member = db.query(ProjectMember).filter(
            ProjectMember.project_id == project_id_int,
            ProjectMember.user_id == db_user.id
        ).first()
        
        if project.owner_id != db_user.id and not is_member:
            raise HTTPException(status_code=403, detail="Not authorized to access this project")
        
        # 소스 접근 제한 확인
        restriction = db.query(SourceRestriction).filter(
            SourceRestriction.project_id == project_id_int,
            SourceRestriction.source_id == source_id,
            SourceRestriction.user_id == db_user.id
        ).first()
        
        if restriction:
            raise HTTPException(status_code=403, detail="Access to this source is restricted")
        
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid project ID")
    
    # OpenSearch에서 소스 컨텐츠 가져오기
    if rag_chain:
        content = rag_chain.get_source_content(project_id, source_id)
        
        if "error" in content:
            raise HTTPException(status_code=404, detail=content["error"])
        
        return content
    
    raise HTTPException(status_code=503, detail="RAG service not available")

@app.post("/api/projects/{project_id}/sources", response_model=DataSourceResponse)
async def add_source(project_id: str, source: DataSourceCreate):
    """데이터 소스 추가"""
    if project_id not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    
    source_id = str(uuid.uuid4())[:8]
    
    new_source = {
        "id": source_id,
        "type": source.type,
        "title": source.title,
        "url": source.url,
        "lastSynced": "Just now",
        "status": "syncing"
    }
    
    if project_id not in sources_db:
        sources_db[project_id] = []
    
    sources_db[project_id].append(new_source)
    
    # 프로젝트의 소스 카운트 업데이트
    projects_db[project_id]["sourcesCount"] = len(sources_db[project_id])
    projects_db[project_id]["lastUpdated"] = "Just now"
    
    return new_source

@app.delete("/api/projects/{project_id}/sources/{source_id}")
async def delete_source(
    project_id: str, 
    source_id: str,
    current_user: User = Depends(get_current_active_user)
):
    """데이터 소스 삭제 (OpenSearch에서 삭제, 인증 필요, 소유자만 가능)"""
    # TODO: DB 기반 프로젝트 접근 권한 확인으로 변경 필요
    
    # RAG chain을 통해 소스 삭제
    if rag_chain:
        # 먼저 현재 소스 목록을 가져와서 source_id로 URL 찾기
        sources = rag_chain.get_project_sources(project_id)
        source = next((s for s in sources if s["id"] == source_id), None)
        
        if source is None:
            raise HTTPException(status_code=404, detail="Source not found")
        
        source_url = source["url"]
        
        # OpenSearch에서 해당 소스의 모든 문서 삭제
        success = rag_chain.delete_project_source(project_id, source_url)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to delete source")
        
        return {"message": "Source deleted successfully"}
    
    return {"message": "Source deleted successfully"}

@app.post("/api/projects/{project_id}/sources/{source_id}/sync")
async def sync_source(project_id: str, source_id: str):
    """데이터 소스 동기화"""
    if project_id not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    
    sources = sources_db.get(project_id, [])
    source = next((s for s in sources if s["id"] == source_id), None)
    
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found")
    
    # 상태를 syncing으로 변경
    source["status"] = "syncing"
    source["lastSynced"] = "Just now"
    
    # 실제로는 여기서 비동기 작업을 시작하고
    # 완료 후 status를 ready로 변경
    
    return {"message": "Sync started", "source": source}

@app.put("/api/projects/{project_id}/sources/{source_id}/status")
async def update_source_status(project_id: str, source_id: str, status: str):
    """데이터 소스 상태 업데이트"""
    if project_id not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    
    sources = sources_db.get(project_id, [])
    source = next((s for s in sources if s["id"] == source_id), None)
    
    if source is None:
        raise HTTPException(status_code=404, detail="Source not found")
    
    if status not in ["ready", "syncing", "error"]:
        raise HTTPException(status_code=400, detail="Invalid status")
    
    source["status"] = status
    
    return {"message": "Status updated", "source": source}


# ==================== Wiki URL 임베딩 Endpoints ====================

@app.post("/api/projects/{project_id}/sources/wiki", response_model=WikiEmbedResponse)
async def add_wiki_source(
    project_id: str,
    request: WikiEmbedRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Wiki 소스 추가 - 3가지 모드 지원
    
    모드 1: URL만 제공 → 해당 페이지만 크롤링 (루트에 추가)
    모드 2: Keyword만 제공 → krafton.atlassian.net 전체에서 검색 (그룹 생성)
    모드 3: URL + Keyword → URL 하위에서 키워드 검색 (그룹 생성)
    """
    if not rag_chain:
        raise HTTPException(status_code=503, detail="RAG Chain not initialized")
    
    # URL과 Keyword 중 하나는 있어야 함
    has_url = request.url and request.url.strip()
    has_keyword = request.keyword and request.keyword.strip()
    
    if not has_url and not has_keyword:
        raise HTTPException(status_code=400, detail="URL 또는 Keyword 중 하나는 필요합니다")
    
    try:
        project_id_int = int(project_id)
        
        # 모드 1: URL만 있음 → 단일 페이지 크롤링 (루트에 추가)
        if has_url and not has_keyword:
            print(f"📄 Mode 1: Single page crawl from {request.url}")
            result = await rag_chain.add_wiki_document(
                project_id=project_id,
                wiki_url=request.url
            )
            
            # DB에 소스 추가 (루트 레벨, group_id = None)
            if result["status"] == "success":
                import hashlib
                source_url = request.url
                source_id = hashlib.md5(source_url.encode()).hexdigest()[:16]
                
                # 이미 존재하는지 확인
                existing = db.query(DataSource).filter(
                    DataSource.source_id == source_id
                ).first()
                
                if not existing:
                    new_source = DataSource(
                        project_id=project_id_int,
                        group_id=None,  # 루트 레벨
                        source_id=source_id,
                        title=result.get("title", "Untitled"),
                        type="wiki",
                        url=source_url,
                        opensearch_source_url=source_url
                    )
                    db.add(new_source)
                    db.commit()
        
        # 모드 2 & 3: Keyword 있음 → 여러 페이지 크롤링 (그룹 생성)
        else:
            if not has_url:
                print(f"🔍 Mode 2: Global search for keyword '{request.keyword}'")
                result = await rag_chain.add_wiki_by_search(
                    project_id=project_id,
                    base_url="https://krafton.atlassian.net",
                    keyword=request.keyword,
                    max_pages=request.max_pages or 10
                )
            else:
                print(f"🔍 Mode 3: Search in {request.url} for '{request.keyword}'")
                result = await rag_chain.add_wiki_by_search(
                    project_id=project_id,
                    base_url=request.url,
                    keyword=request.keyword,
                    max_pages=request.max_pages or 10
                )
            
            # 여러 페이지 크롤링 성공 → 그룹 생성
            if result["status"] == "success" and result.get("pages_found", 0) > 0:
                titles = result.get("titles", [])
                
                # 기존 그룹이 있는지 확인 (같은 키워드)
                existing_group = db.query(DataSourceGroup).filter(
                    DataSourceGroup.project_id == project_id_int,
                    DataSourceGroup.keyword == request.keyword
                ).first()
                
                if existing_group:
                    print(f"✅ Using existing group: {existing_group.name}")
                    group_id = existing_group.id
                else:
                    # LLM으로 그룹명 생성
                    group_name = await rag_chain.generate_group_title(
                        keyword=request.keyword,
                        sample_titles=titles
                    )
                    
                    # 새 그룹 생성
                    new_group = DataSourceGroup(
                        project_id=project_id_int,
                        name=group_name,
                        parent_id=None,
                        keyword=request.keyword
                    )
                    db.add(new_group)
                    db.commit()
                    db.refresh(new_group)
                    group_id = new_group.id
                    print(f"✅ Created new group: {group_name}")
                
                # 각 페이지를 소스로 추가
                import hashlib
                for title in titles:
                    # OpenSearch에서 해당 title의 source URL 찾기
                    # (간단하게 title을 기반으로 ID 생성)
                    source_url = f"wiki://{request.keyword}/{title}"
                    source_id = hashlib.md5(source_url.encode()).hexdigest()[:16]
                    
                    existing = db.query(DataSource).filter(
                        DataSource.source_id == source_id
                    ).first()
                    
                    if not existing:
                        new_source = DataSource(
                            project_id=project_id_int,
                            group_id=group_id,
                            source_id=source_id,
                            title=title,
                            type="wiki",
                            url=None,
                            opensearch_source_url=source_url
                        )
                        db.add(new_source)
                
                db.commit()
        
        if result["status"] == "success":
            return WikiEmbedResponse(
                status="success",
                source_id=f"wiki-{datetime.now().timestamp()}",
                titles=result.get("titles", [result.get("title", "")]),
                chunks_added=result["chunks_added"],
                pages_found=result.get("pages_found", 1),
                message=result["message"]
            )
        else:
            return WikiEmbedResponse(
                status="error",
                source_id="",
                titles=[],
                chunks_added=0,
                pages_found=0,
                message=result["message"]
            )
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing wiki: {str(e)}")


# ==================== Slack 연동 Endpoints ====================

@app.post("/api/projects/{project_id}/sources/slack", response_model=SlackEmbedResponse)
async def add_slack_source(
    project_id: str,
    request: SlackEmbedRequest,
    current_user: User = Depends(get_current_active_user)
):
    """Slack 채널의 메시지를 가져와 임베딩하고 데이터 소스로 추가 (인증 필요, 소유자만 가능)
    
    1. Slack API를 통해 채널 메시지 가져오기
    2. 메시지를 청크로 분할
    3. 임베딩 생성 후 프로젝트 벡터스토어에 저장 (OpenSearch에 영구 저장)
    4. 메타데이터도 함께 저장되므로 서버 재시작해도 유지됨
    """
    # TODO: DB 기반 프로젝트 접근 권한 확인으로 변경 필요
    
    if not rag_chain:
        raise HTTPException(status_code=503, detail="RAG Chain not initialized")
    
    if not request.channel_name or not request.channel_name.strip():
        raise HTTPException(status_code=400, detail="Channel name is required")
    
    # 채널 이름에서 # 제거
    channel_name = request.channel_name.lstrip('#')
    
    try:
        # Slack 메시지 가져오기 및 임베딩 (OpenSearch에 영구 저장)
        result = await rag_chain.add_slack_messages(
            project_id,
            channel_name,
            request.days,
            request.custom_title
        )
        
        if result["status"] == "success":
            return SlackEmbedResponse(
                status="success",
                source_id=f"slack-{datetime.now().timestamp()}",
                title=result["title"],
                chunks_added=result["chunks_added"],
                messages_count=result["messages_count"],
                message=result["message"]
            )
        else:
            return SlackEmbedResponse(
                status="error",
                source_id="",
                title="",
                chunks_added=0,
                messages_count=0,
                message=result["message"]
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing Slack: {str(e)}")


# ==================== Web Crawling Endpoints ====================

@app.post("/api/projects/{project_id}/sources/web", response_model=WebCrawlResponse)
async def add_web_source(
    project_id: str,
    request: WebCrawlRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """웹 페이지를 크롤링하여 임베딩하고 데이터 소스로 추가 (인증 필요, 소유자만 가능)
    
    1. 웹 페이지 크롤링 (단일 페이지 또는 링크된 페이지까지)
    2. 키워드 필터링 (옵션)
    3. 텍스트를 청크로 분할
    4. 임베딩 생성 후 프로젝트 벡터스토어에 저장 (OpenSearch에 영구 저장)
    """
    if not rag_chain:
        raise HTTPException(status_code=503, detail="RAG Chain not initialized")
    
    if not request.url or not request.url.strip():
        raise HTTPException(status_code=400, detail="URL is required")
    
    try:
        from web_crawler import crawl_documentation
        project_id_int = int(project_id)
        
        # 웹 크롤링
        print(f"🌐 웹 크롤링 시작: {request.url}")
        crawled_pages = crawl_documentation(
            url=request.url,
            crawl_depth=request.crawl_depth,
            keyword=request.keyword,
            max_pages=request.max_pages or 50
        )
        
        if not crawled_pages:
            return WebCrawlResponse(
                status="error",
                source_id="",
                title="",
                chunks_added=0,
                pages_crawled=0,
                message="크롤링된 페이지가 없습니다. URL과 키워드를 확인해주세요."
            )
        
        print(f"✅ {len(crawled_pages)}개 페이지 크롤링 완료")
        
        # 단일 페이지인지 여러 페이지인지 확인
        is_multiple_pages = len(crawled_pages) > 1 or (request.keyword and request.keyword.strip())
        group_id = None
        
        # 여러 페이지 크롤링 → 그룹 생성
        if is_multiple_pages:
            titles = [page['title'] for page in crawled_pages]
            
            # 키워드가 있으면 기존 그룹 확인
            if request.keyword:
                existing_group = db.query(DataSourceGroup).filter(
                    DataSourceGroup.project_id == project_id_int,
                    DataSourceGroup.keyword == request.keyword
                ).first()
                
                if existing_group:
                    print(f"✅ Using existing group: {existing_group.name}")
                    group_id = existing_group.id
                else:
                    # LLM으로 그룹명 생성
                    group_name = await rag_chain.generate_group_title(
                        keyword=request.keyword,
                        sample_titles=titles
                    )
                    
                    new_group = DataSourceGroup(
                        project_id=project_id_int,
                        name=group_name,
                        parent_id=None,
                        keyword=request.keyword
                    )
                    db.add(new_group)
                    db.commit()
                    db.refresh(new_group)
                    group_id = new_group.id
                    print(f"✅ Created new group: {group_name}")
            else:
                # 키워드 없이 여러 페이지 크롤링 → URL 기반 그룹명
                from urllib.parse import urlparse
                domain = urlparse(request.url).netloc
                group_name = f"{domain} 문서"
                
                new_group = DataSourceGroup(
                    project_id=project_id_int,
                    name=group_name,
                    parent_id=None,
                    keyword=None
                )
                db.add(new_group)
                db.commit()
                db.refresh(new_group)
                group_id = new_group.id
                print(f"✅ Created new group: {group_name}")
        
        # 모든 페이지를 임베딩하고 DB에 추가
        total_chunks = 0
        main_title = crawled_pages[0]['title']
        import hashlib
        
        for page in crawled_pages:
            # 각 페이지를 임베딩
            result = await rag_chain.add_web_document(
                project_id=project_id,
                title=page['title'],
                content=page['content'],
                url=page['url']
            )
            
            if result["status"] == "success":
                total_chunks += result.get("chunks_added", 0)
                print(f"  ✅ {page['title']}: {result.get('chunks_added', 0)} chunks")
                
                # DB에 소스 추가
                source_url = page['url']
                source_id = hashlib.md5(source_url.encode()).hexdigest()[:16]
                
                existing = db.query(DataSource).filter(
                    DataSource.source_id == source_id
                ).first()
                
                if not existing:
                    new_source = DataSource(
                        project_id=project_id_int,
                        group_id=group_id,
                        source_id=source_id,
                        title=page['title'],
                        type="web",
                        url=source_url,
                        opensearch_source_url=source_url
                    )
                    db.add(new_source)
        
        db.commit()
        
        return WebCrawlResponse(
            status="success",
            source_id=f"web-{datetime.now().timestamp()}",
            title=f"{main_title} (+ {len(crawled_pages)-1} pages)" if len(crawled_pages) > 1 else main_title,
            chunks_added=total_chunks,
            pages_crawled=len(crawled_pages),
            message=f"{len(crawled_pages)}개 페이지를 성공적으로 크롤링하고 임베딩했습니다."
        )
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing web crawl: {str(e)}")


# ==================== Jira Integration Endpoints ====================

@app.post("/api/projects/{project_id}/sources/jira", response_model=JiraEmbedResponse)
async def add_jira_source(
    project_id: str,
    request: JiraEmbedRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Jira 이슈들을 가져와 임베딩하고 데이터 소스로 추가 (인증 필요, 소유자만 가능)
    
    1. Jira API를 통해 스프린트 또는 에픽의 이슈들 가져오기
    2. 계층 구조 유지 (에픽 → 하위 이슈들)
    3. 이슈 설명, 댓글 등 모든 내용 포함
    4. 임베딩 생성 후 프로젝트 벡터스토어에 저장
    5. DB에 계층 구조로 저장
    """
    if not rag_chain:
        raise HTTPException(status_code=503, detail="RAG Chain not initialized")
    
    # URL 또는 키/ID 중 하나는 있어야 함
    if not request.url and not (request.sprint_id or request.epic_key):
        raise HTTPException(
            status_code=400,
            detail="URL 또는 Sprint ID/Epic Key 중 하나는 필요합니다"
        )
    
    try:
        project_id_int = int(project_id)
        
        # Jira base URL (환경변수 또는 URL에서 추출)
        jira_base_url = "https://cloud.jira.krafton.com"
        
        # URL이 있으면 정보 추출
        if request.url:
            jira_info = rag_chain.atlassian_client.extract_jira_info_from_url(request.url)
            if not jira_info:
                raise HTTPException(status_code=400, detail="Invalid Jira URL")
            
            jira_base_url = await rag_chain.atlassian_client.get_jira_base_url(request.url)
            
            if jira_info["type"] == "sprint":
                sprint_id = jira_info["sprint_id"]
                project_key = jira_info.get("project_key")
                board_id = jira_info.get("board_id")  # Board ID 추출
                issues = await rag_chain.atlassian_client.get_sprint_issues(
                    jira_base_url, sprint_id, project_key, board_id  # board_id 전달
                )
                source_type = "sprint"
                source_identifier = f"Sprint {sprint_id}"
            else:  # issue (Epic)
                epic_key = jira_info["issue_key"]
                issues = await rag_chain.atlassian_client.get_epic_issues(
                    jira_base_url, epic_key
                )
                source_type = "epic"
                source_identifier = epic_key
        else:
            # Sprint ID 또는 Epic Key로 직접 조회
            if request.sprint_id:
                issues = await rag_chain.atlassian_client.get_sprint_issues(
                    jira_base_url, request.sprint_id, request.project_key
                )
                source_type = "sprint"
                source_identifier = f"Sprint {request.sprint_id}"
            else:  # Epic Key
                issues = await rag_chain.atlassian_client.get_epic_issues(
                    jira_base_url, request.epic_key
                )
                source_type = "epic"
                source_identifier = request.epic_key
        
        if not issues:
            raise HTTPException(status_code=404, detail="No issues found")
        
        print(f"✅ Fetched {len(issues)} root issues from Jira")
        
        # RAG Chain에 이슈들 추가 (임베딩)
        result = await rag_chain.add_jira_issues(
            project_id=project_id,
            issues=issues,
            source_type=source_type
        )
        
        if result["status"] == "success":
            # DB에 계층 구조로 저장
            # 1. 그룹 생성 (스프린트 또는 에픽을 그룹으로)
            import hashlib
            group_identifier = f"{source_type}_{source_identifier}"
            group_id_hash = hashlib.md5(group_identifier.encode()).hexdigest()[:16]
            
            # 그룹이 이미 존재하는지 확인
            existing_group = db.query(DataSourceGroup).filter(
                DataSourceGroup.group_id == group_id_hash
            ).first()
            
            if not existing_group:
                new_group = DataSourceGroup(
                    project_id=project_id_int,
                    group_id=group_id_hash,
                    name=result["title"],
                    type="jira",
                    parent_group_id=None
                )
                db.add(new_group)
                db.flush()  # group_id를 얻기 위해
                group_pk = new_group.id
            else:
                group_pk = existing_group.id
            
            # 2. 재귀적으로 이슈들을 DB에 저장
            def save_issues_to_db(issue_list, parent_group_id=None, depth=0):
                for issue in issue_list:
                    issue_key = issue["key"]
                    issue_url = issue["url"]
                    
                    # 이슈를 소스로 저장
                    source_id = hashlib.md5(issue_url.encode()).hexdigest()[:16]
                    
                    existing_source = db.query(DataSource).filter(
                        DataSource.source_id == source_id
                    ).first()
                    
                    if not existing_source:
                        # 자식 이슈가 있으면 그룹으로 저장
                        if issue.get("children"):
                            # 이슈를 그룹으로 만들기
                            issue_group_id = hashlib.md5(f"issue_{issue_key}".encode()).hexdigest()[:16]
                            
                            issue_group = DataSourceGroup(
                                project_id=project_id_int,
                                group_id=issue_group_id,
                                name=f"{issue_key}: {issue['title']}",
                                type="jira",
                                parent_group_id=parent_group_id
                            )
                            db.add(issue_group)
                            db.flush()
                            
                            # 이슈 자체도 소스로 저장 (그룹 내)
                            new_source = DataSource(
                                project_id=project_id_int,
                                group_id=issue_group.id,
                                source_id=source_id,
                                title=f"{issue_key}: {issue['title']}",
                                type="jira",
                                url=issue_url,
                                opensearch_source_url=issue_url
                            )
                            db.add(new_source)
                            
                            # 자식 이슈들을 이 그룹 아래에 저장
                            save_issues_to_db(issue["children"], issue_group.id, depth + 1)
                        else:
                            # 자식이 없으면 일반 소스로 저장
                            new_source = DataSource(
                                project_id=project_id_int,
                                group_id=parent_group_id,
                                source_id=source_id,
                                title=f"{issue_key}: {issue['title']}",
                                type="jira",
                                url=issue_url,
                                opensearch_source_url=issue_url
                            )
                            db.add(new_source)
            
            # 루트 그룹 아래에 이슈들 저장
            save_issues_to_db(issues, group_pk)
            
            db.commit()
            
            return JiraEmbedResponse(
                status="success",
                source_id=f"jira-{datetime.now().timestamp()}",
                title=result["title"],
                chunks_added=result["chunks_added"],
                issues_count=result["issues_count"],
                message=result["message"],
                hierarchy=result["hierarchy"]
            )
        else:
            return JiraEmbedResponse(
                status="error",
                source_id="",
                title="",
                chunks_added=0,
                issues_count=0,
                message=result["message"],
                hierarchy=[]
            )
    
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing Jira: {str(e)}")


# ==================== File Upload Endpoint ====================

@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """파일 업로드"""
    # 파일 저장 디렉토리
    upload_dir = "data/uploads"
    os.makedirs(upload_dir, exist_ok=True)
    
    # 파일 저장
    file_path = os.path.join(upload_dir, file.filename)
    
    try:
        contents = await file.read()
        with open(file_path, "wb") as f:
            f.write(contents)
        
        return {
            "filename": file.filename,
            "filepath": file_path,
            "size": len(contents),
            "message": "File uploaded successfully"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to upload file: {str(e)}")


# ==================== Query Endpoints ====================

@app.post("/api/query", response_model=QueryResponse)
async def query(request: QueryRequest):
    """질문에 대한 답변 생성 (글로벌)"""
    if not rag_chain:
        raise HTTPException(status_code=503, detail="RAG Chain not initialized")
    
    if not request.question or request.question.strip() == "":
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    try:
        result = rag_chain.query(request.question)
        
        # 응답을 프론트엔드 형식에 맞게 변환
        sources = []
        for src in result.get("sources", []):
            sources.append({
                "id": src.get("id", ""),
                "type": src.get("type", "file"),
                "title": src.get("title", ""),
                "excerpt": src.get("excerpt", ""),
                "relevance": src.get("relevance", 0),
                "url": src.get("url")
            })
        
        return {
            "answer": result["answer"],
            "sources": sources
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")

@app.post("/api/projects/{project_id}/query", response_model=QueryResponse)
async def query_project(
    project_id: str,
    request: QueryRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """프로젝트 컨텍스트에서 질문에 대한 답변 생성 (프로젝트 전용 벡터스토어 사용, 인증 필요, 멤버만 가능)"""
    # 프로젝트 접근 권한 확인 (DB 기반)
    from database import User as DBUser
    
    try:
        project_id_int = int(project_id)
        db_user = db.query(DBUser).filter(DBUser.username == current_user.username).first()
        if not db_user:
            raise HTTPException(status_code=404, detail="User not found")
        
        project = get_project_or_404(db, project_id_int)
        check_project_access(project, db_user.id)
    except ValueError:
        # 이전 형식의 project_id (문자열)인 경우 통과 (하위 호환성)
        pass
    except HTTPException:
        raise
    
    if not rag_chain:
        raise HTTPException(status_code=503, detail="RAG Chain not initialized")
    
    if not request.question or request.question.strip() == "":
        raise HTTPException(status_code=400, detail="Question cannot be empty")
    
    try:
        print(f"\n🔍 Processing query for project {project_id}: {request.question}")
        if request.source_ids:
            print(f"   📌 Filtering by source_ids: {request.source_ids}")
            
            # source_id를 실제 URL로 변환 (DB에서 조회)
            source_urls = []
            try:
                project_id_int = int(project_id)
                for source_id in request.source_ids:
                    # DB에서 source_id로 opensearch_source_url 조회
                    source_db = db.query(DataSource).filter(
                        DataSource.project_id == project_id_int,
                        DataSource.source_id == source_id
                    ).first()
                    
                    if source_db:
                        source_urls.append(source_db.opensearch_source_url)
                        print(f"   ✅ Mapped {source_id} -> {source_db.opensearch_source_url}")
                    else:
                        print(f"   ⚠️ Source {source_id} not found in DB")
            except Exception as e:
                print(f"   ⚠️ Error mapping source_ids to URLs: {e}")
                # 에러 발생 시 source_id 그대로 사용 (하위 호환성)
                source_urls = request.source_ids
            
            if source_urls:
                print(f"   📌 Converted to URLs: {source_urls}")
            else:
                print(f"   ⚠️ No valid source URLs found, using original source_ids")
                source_urls = request.source_ids
        else:
            source_urls = None
        
        # 프로젝트 전용 벡터스토어에서 검색 (선택된 소스만)
        result = rag_chain.query_project(project_id, request.question, source_ids=source_urls)
        
        print(f"✅ Query result: answer length = {len(result.get('answer', ''))}, sources = {len(result.get('sources', []))}")
        
        # 응답을 프론트엔드 형식에 맞게 변환
        response_sources = []
        for src in result.get("sources", []):
            response_sources.append({
                "id": src.get("id", ""),
                "type": src.get("type", "wiki"),
                "title": src.get("title", ""),
                "excerpt": src.get("excerpt", ""),
                "relevance": src.get("relevance", 0),
                "url": src.get("url")
            })
        
        return {
            "answer": result["answer"],
            "sources": response_sources
        }
    except Exception as e:
        print(f"❌ Error processing query: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
