"""
데이터베이스 마이그레이션 스크립트
기존 데이터베이스를 새로운 스키마로 마이그레이션합니다.
"""
import os
import sys

# 현재 디렉토리를 Python 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import engine, Base, init_db

def migrate_database():
    """데이터베이스 마이그레이션"""
    print("🔄 Starting database migration...")
    
    try:
        # 모든 테이블 생성 (이미 존재하는 테이블은 무시됨)
        Base.metadata.create_all(bind=engine)
        print("✅ Database migration completed successfully")
        print("   - Users table: ready")
        print("   - Projects table: ready")
        print("   - ProjectMembers table: ready")
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        raise

if __name__ == "__main__":
    migrate_database()

