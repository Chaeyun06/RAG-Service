"""
Database migration script for hierarchical data sources

Adds:
1. data_source_groups table - for folder structure
2. data_sources table - linking OpenSearch sources to groups
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import engine, Base, SessionLocal
from database import DataSourceGroup, DataSource
from sqlalchemy import text


def migrate():
    """Run migration to add hierarchical source tables"""
    print("🔄 Starting hierarchical sources migration...")
    
    try:
        # Create new tables
        print("📊 Creating new tables...")
        Base.metadata.create_all(bind=engine)
        print("✅ Tables created successfully")
        
        # Verify tables exist
        db = SessionLocal()
        try:
            # Check data_source_groups table
            result = db.execute(text("SELECT COUNT(*) FROM data_source_groups"))
            count = result.scalar()
            print(f"✅ data_source_groups table verified (rows: {count})")
            
            # Check data_sources table
            result = db.execute(text("SELECT COUNT(*) FROM data_sources"))
            count = result.scalar()
            print(f"✅ data_sources table verified (rows: {count})")
            
        finally:
            db.close()
        
        print("✅ Migration completed successfully!")
        print("\n📝 Note: Existing OpenSearch data is preserved.")
        print("   New sources will be organized hierarchically.")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    migrate()

