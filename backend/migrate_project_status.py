"""Migration script to add status column to projects table"""
import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Database URL from environment variable
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./data/rag.db"  # SQLite로 기본 설정
)

def migrate():
    """Add status column to projects table"""
    engine = create_engine(DATABASE_URL)
    
    print("🔄 Starting migration: Adding status column to projects table...")
    
    try:
        with engine.connect() as conn:
            # Check if column exists (SQLite)
            if "sqlite" in DATABASE_URL:
                result = conn.execute(text("PRAGMA table_info(projects)"))
                columns = [row[1] for row in result]
                
                if "status" not in columns:
                    print("✅ Adding status column...")
                    conn.execute(text(
                        "ALTER TABLE projects ADD COLUMN status VARCHAR(50) DEFAULT 'TODO' NOT NULL"
                    ))
                    conn.commit()
                    print("✅ Migration completed successfully!")
                else:
                    print("✅ Status column already exists. No migration needed.")
            else:
                # PostgreSQL
                print("✅ Adding status column...")
                conn.execute(text(
                    "ALTER TABLE projects ADD COLUMN IF NOT EXISTS status VARCHAR(50) DEFAULT 'TODO' NOT NULL"
                ))
                conn.commit()
                print("✅ Migration completed successfully!")
                
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        raise
    finally:
        engine.dispose()

if __name__ == "__main__":
    migrate()

