"""Database configuration and models"""
import os
from sqlalchemy import create_engine, Column, Integer, String, Boolean, DateTime, ForeignKey, Text, Enum
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import enum

# Database URL from environment variable
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    # "postgresql://raguser:ragpassword@localhost:5432/ragdb"
    "sqlite:///./data/rag.db"  # 임시로 SQLite 사용 (PostgreSQL 연결 실패 시)
)

# Create SQLAlchemy engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,  # 연결 유효성 체크
    pool_recycle=3600,   # 1시간마다 연결 재생성
    echo=False,          # SQL 로그 (개발 시 True로 설정 가능)
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}  # SQLite용 설정
)

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class
Base = declarative_base()


# ==================== User Model ====================

class User(Base):
    """User model for authentication"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"


# ==================== Project Role Enum ====================

class ProjectRole(str, enum.Enum):
    """Project member roles"""
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


# ==================== Project Status Enum ====================

class ProjectStatus(str, enum.Enum):
    """Project status"""
    ACTIVE = "active"
    ARCHIVED = "archived"
    DRAFT = "draft"


# ==================== Project Model ====================

class Project(Base):
    """Project model for organizing RAG knowledge bases"""
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(Enum(ProjectStatus), default=ProjectStatus.ACTIVE, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    owner = relationship("User", backref="owned_projects")
    members = relationship("ProjectMember", back_populates="project", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Project(id={self.id}, name='{self.name}', owner_id={self.owner_id})>"


# ==================== Project Member Model ====================

class ProjectMember(Base):
    """Project member model for team collaboration"""
    __tablename__ = "project_members"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    role = Column(Enum(ProjectRole), default=ProjectRole.MEMBER, nullable=False)
    added_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    project = relationship("Project", back_populates="members")
    user = relationship("User", backref="project_memberships")

    def __repr__(self):
        return f"<ProjectMember(project_id={self.project_id}, user_id={self.user_id}, role={self.role})>"


# ==================== Source Restriction Model ====================

class SourceRestriction(Base):
    """Source restriction model for limiting access to specific data sources"""
    __tablename__ = "source_restrictions"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    source_id = Column(String(255), nullable=False)  # Data source ID
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)  # Blocked user
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    project = relationship("Project", backref="source_restrictions")
    user = relationship("User", backref="restricted_sources")

    def __repr__(self):
        return f"<SourceRestriction(project_id={self.project_id}, source_id='{self.source_id}', user_id={self.user_id})>"


# ==================== Data Source Group Model ====================

class DataSourceGroup(Base):
    """Data source group model for hierarchical organization (supports multi-depth)"""
    __tablename__ = "data_source_groups"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    name = Column(String(500), nullable=False)
    parent_id = Column(Integer, ForeignKey("data_source_groups.id"), nullable=True)  # Self-referencing for multi-depth
    keyword = Column(String(255), nullable=True)  # Original keyword used for creation
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    project = relationship("Project", backref="data_source_groups")
    parent = relationship("DataSourceGroup", remote_side=[id], backref="children")
    sources = relationship("DataSource", back_populates="group", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<DataSourceGroup(id={self.id}, name='{self.name}', parent_id={self.parent_id})>"


# ==================== Data Source Model ====================

class DataSource(Base):
    """Data source model linking OpenSearch documents to groups"""
    __tablename__ = "data_sources"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False)
    group_id = Column(Integer, ForeignKey("data_source_groups.id"), nullable=True)  # Null = root level
    source_id = Column(String(255), nullable=False, unique=True, index=True)  # MD5 hash from OpenSearch
    title = Column(String(500), nullable=False)
    type = Column(String(50), nullable=False)  # wiki, slack, file, web
    url = Column(Text, nullable=True)
    opensearch_source_url = Column(Text, nullable=False)  # Original source URL in OpenSearch metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    project = relationship("Project", backref="data_sources")
    group = relationship("DataSourceGroup", back_populates="sources")

    def __repr__(self):
        return f"<DataSource(id={self.id}, title='{self.title}', group_id={self.group_id})>"


# ==================== Database Initialization ====================

def init_db():
    """Initialize database tables"""
    try:
        # Create all tables
        Base.metadata.create_all(bind=engine)
        print("✅ Database tables created successfully")
    except Exception as e:
        print(f"❌ Error creating database tables: {e}")
        raise


def get_db():
    """
    Dependency for getting database session
    Usage in FastAPI endpoints:
        def my_endpoint(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ==================== Database Health Check ====================

def check_db_connection():
    """Check if database connection is working"""
    try:
        from sqlalchemy import text
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

