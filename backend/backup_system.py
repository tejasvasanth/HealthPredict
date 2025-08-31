#!/usr/bin/env python3
"""
Automated Backup System for Healthcare ML Platform
Provides automated backup functionality for critical patient data
"""

import asyncio
import asyncpg
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
import logging
import gzip
import shutil
from typing import Dict, List, Any
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class BackupSystem:
    def __init__(self):
        self.db_url = os.getenv("DATABASE_URL")
        self.backup_dir = Path("backups")
        self.backup_dir.mkdir(exist_ok=True)
        
        # Backup retention settings
        self.daily_retention_days = 30
        self.weekly_retention_weeks = 12
        self.monthly_retention_months = 12
    
    async def get_db_connection(self):
        """Get database connection"""
        return await asyncpg.connect(self.db_url)
    
    async def backup_table(self, conn: asyncpg.Connection, table_name: str) -> List[Dict[str, Any]]:
        """Backup a specific table"""
        try:
            query = f"SELECT * FROM {table_name}"
            rows = await conn.fetch(query)
            return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"Failed to backup table {table_name}: {e}")
            return []
    
    async def create_full_backup(self) -> str:
        """Create a full backup of all critical tables"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"full_backup_{timestamp}.json.gz"
        backup_path = self.backup_dir / backup_filename
        
        conn = await self.get_db_connection()
        try:
            backup_data = {
                "timestamp": timestamp,
                "backup_type": "full",
                "tables": {}
            }
            
            # Critical tables to backup
            tables = ["patients", "vitals", "labs", "medications", "risk_scores", "recommendations"]
            
            for table in tables:
                logger.info(f"Backing up table: {table}")
                backup_data["tables"][table] = await self.backup_table(conn, table)
            
            # Compress and save backup
            with gzip.open(backup_path, 'wt', encoding='utf-8') as f:
                json.dump(backup_data, f, indent=2, default=str)
            
            logger.info(f"Full backup created: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            logger.error(f"Failed to create full backup: {e}")
            raise
        finally:
            await conn.close()
    
    async def create_incremental_backup(self, since_date: datetime = None) -> str:
        """Create an incremental backup since the specified date"""
        if since_date is None:
            since_date = datetime.now() - timedelta(days=1)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_filename = f"incremental_backup_{timestamp}.json.gz"
        backup_path = self.backup_dir / backup_filename
        
        conn = await self.get_db_connection()
        try:
            backup_data = {
                "timestamp": timestamp,
                "backup_type": "incremental",
                "since_date": since_date.isoformat(),
                "tables": {}
            }
            
            # Tables with date columns for incremental backup
            date_tables = {
                "vitals": "date",
                "labs": "date", 
                "medications": "date",
                "risk_scores": "date",
                "recommendations": "date"
            }
            
            for table, date_column in date_tables.items():
                logger.info(f"Creating incremental backup for table: {table}")
                query = f"SELECT * FROM {table} WHERE {date_column} >= $1"
                rows = await conn.fetch(query, since_date.date())
                backup_data["tables"][table] = [dict(row) for row in rows]
            
            # Compress and save backup
            with gzip.open(backup_path, 'wt', encoding='utf-8') as f:
                json.dump(backup_data, f, indent=2, default=str)
            
            logger.info(f"Incremental backup created: {backup_path}")
            return str(backup_path)
            
        except Exception as e:
            logger.error(f"Failed to create incremental backup: {e}")
            raise
        finally:
            await conn.close()
    
    def cleanup_old_backups(self):
        """Clean up old backup files based on retention policy"""
        now = datetime.now()
        
        for backup_file in self.backup_dir.glob("*.json.gz"):
            try:
                # Extract timestamp from filename
                timestamp_str = backup_file.stem.split('_')[-2] + '_' + backup_file.stem.split('_')[-1]
                file_date = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                
                age_days = (now - file_date).days
                
                # Determine if file should be kept based on retention policy
                should_keep = False
                
                if "full_backup" in backup_file.name:
                    # Keep daily backups for 30 days
                    if age_days <= self.daily_retention_days:
                        should_keep = True
                    # Keep weekly backups (Sunday) for 12 weeks
                    elif age_days <= self.weekly_retention_weeks * 7 and file_date.weekday() == 6:
                        should_keep = True
                    # Keep monthly backups (1st of month) for 12 months
                    elif age_days <= self.monthly_retention_months * 30 and file_date.day == 1:
                        should_keep = True
                
                elif "incremental_backup" in backup_file.name:
                    # Keep incremental backups for 7 days only
                    if age_days <= 7:
                        should_keep = True
                
                if not should_keep:
                    backup_file.unlink()
                    logger.info(f"Deleted old backup: {backup_file}")
                    
            except Exception as e:
                logger.error(f"Error processing backup file {backup_file}: {e}")
    
    async def restore_from_backup(self, backup_path: str, tables: List[str] = None):
        """Restore data from a backup file"""
        backup_file = Path(backup_path)
        if not backup_file.exists():
            raise FileNotFoundError(f"Backup file not found: {backup_path}")
        
        conn = await self.get_db_connection()
        try:
            # Load backup data
            with gzip.open(backup_file, 'rt', encoding='utf-8') as f:
                backup_data = json.load(f)
            
            logger.info(f"Restoring from backup: {backup_path}")
            
            # Restore specified tables or all tables
            tables_to_restore = tables or backup_data["tables"].keys()
            
            for table_name in tables_to_restore:
                if table_name not in backup_data["tables"]:
                    logger.warning(f"Table {table_name} not found in backup")
                    continue
                
                table_data = backup_data["tables"][table_name]
                if not table_data:
                    logger.info(f"No data to restore for table {table_name}")
                    continue
                
                logger.info(f"Restoring {len(table_data)} records to table {table_name}")
                
                # This is a simplified restore - in production, you'd want more sophisticated
                # conflict resolution and data validation
                for record in table_data:
                    columns = list(record.keys())
                    values = list(record.values())
                    placeholders = ', '.join([f'${i+1}' for i in range(len(values))])
                    
                    insert_query = f"""
                        INSERT INTO {table_name} ({', '.join(columns)})
                        VALUES ({placeholders})
                        ON CONFLICT DO NOTHING
                    """
                    
                    try:
                        await conn.execute(insert_query, *values)
                    except Exception as e:
                        logger.error(f"Failed to restore record in {table_name}: {e}")
            
            logger.info("Restore completed successfully")
            
        except Exception as e:
            logger.error(f"Failed to restore from backup: {e}")
            raise
        finally:
            await conn.close()
    
    def get_backup_info(self) -> List[Dict[str, Any]]:
        """Get information about available backups"""
        backups = []
        
        for backup_file in sorted(self.backup_dir.glob("*.json.gz")):
            try:
                # Extract timestamp from filename
                timestamp_str = backup_file.stem.split('_')[-2] + '_' + backup_file.stem.split('_')[-1]
                file_date = datetime.strptime(timestamp_str, "%Y%m%d_%H%M%S")
                
                backup_type = "full" if "full_backup" in backup_file.name else "incremental"
                
                backups.append({
                    "filename": backup_file.name,
                    "path": str(backup_file),
                    "type": backup_type,
                    "date": file_date.isoformat(),
                    "size_mb": round(backup_file.stat().st_size / (1024 * 1024), 2)
                })
                
            except Exception as e:
                logger.error(f"Error reading backup file info {backup_file}: {e}")
        
        return backups

# CLI functions for manual backup operations
async def main():
    """Main function for CLI usage"""
    import sys
    
    backup_system = BackupSystem()
    
    if len(sys.argv) < 2:
        print("Usage: python backup_system.py [full|incremental|cleanup|list|restore]")
        return
    
    command = sys.argv[1].lower()
    
    if command == "full":
        backup_path = await backup_system.create_full_backup()
        print(f"Full backup created: {backup_path}")
    
    elif command == "incremental":
        backup_path = await backup_system.create_incremental_backup()
        print(f"Incremental backup created: {backup_path}")
    
    elif command == "cleanup":
        backup_system.cleanup_old_backups()
        print("Backup cleanup completed")
    
    elif command == "list":
        backups = backup_system.get_backup_info()
        print("Available backups:")
        for backup in backups:
            print(f"  {backup['filename']} ({backup['type']}) - {backup['date']} - {backup['size_mb']} MB")
    
    elif command == "restore":
        if len(sys.argv) < 3:
            print("Usage: python backup_system.py restore <backup_filename>")
            return
        
        backup_filename = sys.argv[2]
        backup_path = backup_system.backup_dir / backup_filename
        
        if not backup_path.exists():
            print(f"Backup file not found: {backup_filename}")
            return
        
        await backup_system.restore_from_backup(str(backup_path))
        print(f"Restore completed from: {backup_filename}")
    
    else:
        print(f"Unknown command: {command}")

if __name__ == "__main__":
    asyncio.run(main())