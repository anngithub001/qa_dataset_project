"""
MySQL Database Connector

Connects to MySQL database and extracts schema.
"""

import pymysql
from typing import Dict, Optional, List
from .db_connector import DatabaseConnector


class MySQLConnector(DatabaseConnector):
    """MySQL database connector"""
    
    def __init__(self):
        super().__init__()
        self.host = None
        self.port = None
        self.user = None
        self.password = None
        self.database = None
    
    def connect(self, connection_params: Dict) -> bool:
        """
        Connect to MySQL database
        
        Args:
            connection_params: {
                'host': 'localhost',
                'port': 3306,
                'username': 'user',
                'password': 'pass',
                'database': 'dbname'
            }
        
        Returns:
            True if connection successful
        """
        try:
            self.host = connection_params.get('host', 'localhost')
            self.port = connection_params.get('port', 3306)
            self.user = connection_params.get('username') or connection_params.get('user')
            self.password = connection_params.get('password')
            self.database = connection_params.get('database') or connection_params.get('dbname')
            
            if not all([self.host, self.user, self.database]):
                raise ValueError("Missing required connection parameters")
            
            self.connection = pymysql.connect(
                host=self.host,
                port=int(self.port),
                user=self.user,
                password=self.password,
                database=self.database,
                charset='utf8mb4',
                cursorclass=pymysql.cursors.DictCursor,
                connect_timeout=10
            )
            
            self.connected = True
            return True
            
        except Exception as e:
            self.connected = False
            raise ConnectionError(f"Failed to connect to MySQL: {str(e)}")
    
    def test_connection(self) -> bool:
        """Test if connection is valid"""
        if not self.connection:
            return False
        
        try:
            with self.connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            return True
        except:
            return False
    
    def extract_schema(self, database_name: Optional[str] = None) -> Dict:
        """
        Extract schema from MySQL database
        
        Args:
            database_name: Database name (uses connection database if not provided)
        
        Returns:
            Schema dictionary
        """
        if not self.connected:
            raise ConnectionError("Not connected to database")
        
        db_name = database_name or self.database
        
        schema = {
            "database_name": db_name,
            "tables": []
        }
        
        try:
            with self.connection.cursor() as cursor:
                # Get all tables
                cursor.execute("""
                    SELECT TABLE_NAME 
                    FROM INFORMATION_SCHEMA.TABLES 
                    WHERE TABLE_SCHEMA = %s
                    AND TABLE_TYPE = 'BASE TABLE'
                    ORDER BY TABLE_NAME
                """, (db_name,))
                
                tables = [row['TABLE_NAME'] for row in cursor.fetchall()]
                
                for table_name in tables:
                    table_info = self._extract_table_info(cursor, db_name, table_name)
                    schema["tables"].append(table_info)
                
                # Extract relationships (foreign keys)
                schema["relationships"] = self._extract_relationships(cursor, db_name)
        
        except Exception as e:
            raise RuntimeError(f"Failed to extract schema: {str(e)}")
        
        return schema
    
    def _extract_table_info(self, cursor, db_name: str, table_name: str) -> Dict:
        """Extract information for a single table"""
        cursor.execute("""
            SELECT 
                COLUMN_NAME,
                DATA_TYPE,
                COLUMN_TYPE,
                IS_NULLABLE,
                COLUMN_KEY,
                COLUMN_DEFAULT,
                EXTRA
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s
            ORDER BY ORDINAL_POSITION
        """, (db_name, table_name))
        
        columns = []
        for row in cursor.fetchall():
            col_type = row['COLUMN_TYPE'] or row['DATA_TYPE']
            is_nullable = row['IS_NULLABLE'] == 'YES'
            is_pk = 'PRI' in row['COLUMN_KEY']
            is_unique = 'UNI' in row['COLUMN_KEY']
            
            column = {
                "name": row['COLUMN_NAME'],
                "type": col_type,
                "nullable": is_nullable,
                "primary_key": is_pk,
                "unique": is_unique,
                "default": str(row['COLUMN_DEFAULT']) if row['COLUMN_DEFAULT'] is not None else None
            }
            columns.append(column)
        
        return {
            "name": table_name,
            "columns": columns
        }
    
    def _extract_relationships(self, cursor, db_name: str) -> List[Dict]:
        """Extract foreign key relationships"""
        cursor.execute("""
            SELECT 
                TABLE_NAME,
                COLUMN_NAME,
                REFERENCED_TABLE_NAME,
                REFERENCED_COLUMN_NAME,
                CONSTRAINT_NAME
            FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = %s
            AND REFERENCED_TABLE_NAME IS NOT NULL
        """, (db_name,))
        
        relationships = []
        for row in cursor.fetchall():
            relationships.append({
                "from_table": row['TABLE_NAME'],
                "from_column": row['COLUMN_NAME'],
                "to_table": row['REFERENCED_TABLE_NAME'],
                "to_column": row['REFERENCED_COLUMN_NAME'],
                "constraint_name": row['CONSTRAINT_NAME']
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
