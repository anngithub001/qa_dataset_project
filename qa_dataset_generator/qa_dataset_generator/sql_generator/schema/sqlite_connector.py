"""
SQLite Database Connector

Connects to SQLite database and extracts schema.
"""

import sqlite3
from typing import Dict, Optional, List
from .db_connector import DatabaseConnector
import os


class SQLiteConnector(DatabaseConnector):
    """SQLite database connector"""
    
    def __init__(self):
        super().__init__()
        self.db_path = None
    
    def connect(self, connection_params: Dict) -> bool:
        """
        Connect to SQLite database
        
        Args:
            connection_params: {
                'database': '/path/to/database.db'
                OR
                'host': None,
                'database': '/path/to/database.db'
            }
        
        Returns:
            True if connection successful
        """
        try:
            # SQLite uses file path instead of host/port
            self.db_path = connection_params.get('database') or connection_params.get('dbname')
            
            if not self.db_path:
                raise ValueError("SQLite database path is required")
            
            # Check if file exists
            if not os.path.exists(self.db_path):
                raise FileNotFoundError(f"SQLite database file not found: {self.db_path}")
            
            self.connection = sqlite3.connect(self.db_path, timeout=10.0)
            self.connection.row_factory = sqlite3.Row  # Return rows as dictionaries
            
            self.connected = True
            return True
            
        except Exception as e:
            self.connected = False
            raise ConnectionError(f"Failed to connect to SQLite: {str(e)}")
    
    def test_connection(self) -> bool:
        """Test if connection is valid"""
        if not self.connection:
            return False
        
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            return True
        except:
            return False
    
    def extract_schema(self, database_name: Optional[str] = None) -> Dict:
        """
        Extract schema from SQLite database
        
        Args:
            database_name: Not used for SQLite
        
        Returns:
            Schema dictionary
        """
        if not self.connected:
            raise ConnectionError("Not connected to database")
        
        # Extract database name from file path
        db_name = os.path.splitext(os.path.basename(self.db_path))[0]
        
        schema = {
            "database_name": db_name,
            "tables": []
        }
        
        try:
            cursor = self.connection.cursor()
            
            # Get all tables
            cursor.execute("""
                SELECT name 
                FROM sqlite_master 
                WHERE type='table' AND name NOT LIKE 'sqlite_%'
                ORDER BY name
            """)
            
            tables = [row[0] for row in cursor.fetchall()]
            
            for table_name in tables:
                table_info = self._extract_table_info(cursor, table_name)
                schema["tables"].append(table_info)
            
            # Extract relationships (foreign keys)
            schema["relationships"] = self._extract_relationships(cursor, tables)
            
            cursor.close()
        
        except Exception as e:
            raise RuntimeError(f"Failed to extract schema: {str(e)}")
        
        return schema
    
    def _extract_table_info(self, cursor, table_name: str) -> Dict:
        """Extract information for a single table"""
        # Get table schema using PRAGMA
        cursor.execute(f"PRAGMA table_info({table_name})")
        
        columns = []
        for row in cursor.fetchall():
            # PRAGMA table_info returns:
            # cid, name, type, notnull, dflt_value, pk
            col_name = row[1]
            col_type = row[2] or 'TEXT'
            is_nullable = row[3] == 0
            default_value = row[4]
            is_pk = row[5] == 1
            
            # Check for unique constraint (SQLite doesn't expose this in table_info)
            # We'll check the CREATE TABLE statement
            cursor.execute(f"SELECT sql FROM sqlite_master WHERE type='table' AND name='{table_name}'")
            create_sql = cursor.fetchone()
            is_unique = False
            if create_sql and create_sql[0]:
                # Simple check for UNIQUE in CREATE statement
                if f"UNIQUE({col_name})" in create_sql[0] or f"{col_name} UNIQUE" in create_sql[0]:
                    is_unique = True
            
            column = {
                "name": col_name,
                "type": col_type.upper(),
                "nullable": is_nullable,
                "primary_key": is_pk,
                "unique": is_unique,
                "default": str(default_value) if default_value is not None else None
            }
            columns.append(column)
        
        return {
            "name": table_name,
            "columns": columns
        }
    
    def _extract_relationships(self, cursor, tables: List[str]) -> List[Dict]:
        """Extract foreign key relationships"""
        relationships = []
        
        # Enable foreign key support
        cursor.execute("PRAGMA foreign_keys")
        fk_enabled = cursor.fetchone()[0]
        
        if not fk_enabled:
            # Foreign keys might not be enabled, but we can still try to extract
            pass
        
        for table_name in tables:
            cursor.execute(f"PRAGMA foreign_key_list({table_name})")
            
            for row in cursor.fetchall():
                # PRAGMA foreign_key_list returns:
                # id, seq, table, from, to, on_update, on_delete, match
                relationships.append({
                    "from_table": table_name,
                    "from_column": row[3],  # 'from' column
                    "to_table": row[2],     # 'table' (referenced table)
                    "to_column": row[4],    # 'to' column
                    "constraint_name": f"fk_{table_name}_{row[3]}"
                })
        
        return relationships
    
    def close(self):
        """Close database connection"""
        if self.connection:
            try:
                self.connection.close()
            except:
                pass
        self.connected = False
