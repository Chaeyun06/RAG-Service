"""
Migration script to add source_restrictions table
"""
from database import init_db, check_db_connection

def migrate():
    """Run the migration"""
    print("🔄 Starting migration: Adding source_restrictions table...")
    
    try:
        # Check database connection
        if not check_db_connection():
            print("❌ Database connection failed")
            return False
        
        # Initialize database (will create new tables if they don't exist)
        init_db()
        
        print("✅ Migration completed successfully")
        print("✅ source_restrictions table created")
        return True
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    migrate()

