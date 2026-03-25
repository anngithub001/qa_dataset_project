"""
PostgreSQL Database Connector

Connects to PostgreSQL database and extracts schema.
"""

import psycopg2
from psycopg2.extras import RealDictCursor
from typing import Dict, Optional, List
from .db_connector import DatabaseConnector


class PostgreSQLConnector(DatabaseConnector):
    """PostgreSQL database connector"""
    
    def __init__(self):
        super().__init__()
        self.host = None
        self.port = None
        self.user = None
        self.password = None
        self.database = None
    
    def connect(self, connection_params: Dict) -> bool:
        """
        Connect to PostgreSQL database
        
        Args:
            connection_params: {
                'host': 'localhost',
                'port': 5432,
                'username': 'user',
                'password': 'pass',
                'database': 'dbname'
            }
        
        Returns:
            True if connection successful
        """
        try:
            self.host = connection_params.get('host', 'localhost')
            self.port = connection_params.get('port', 5432)
            self.user = connection_params.get('username') or connection_params.get('user')
            self.password = connection_params.get('password')
            self.database = connection_params.get('database') or connection_params.get('dbname')
            
            if not all([self.host, self.user, self.database]):
                raise ValueError("Missing required connection parameters")
            
            self.connection = psycopg2.connect(
                host=self.host,
                port=int(self.port),
                user=self.user,
                password=self.password,
                database=self.database,
                connect_timeout=10
            )
            
            self.connected = True
            return True
            
        except Exception as e:
            self.connected = False
            raise ConnectionError(f"Failed to connect to PostgreSQL: {str(e)}")
    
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
        Extract schema from PostgreSQL database
        
        Args:
            database_name: Not used (PostgreSQL uses connection database)
        
        Returns:
            Schema dictionary
        """
        if not self.connected:
            raise ConnectionError("Not connected to database")
        
        schema = {
            "database_name": self.database,
            "tables": []
        }
        
        try:
            with self.connection.cursor(cursor_factory=RealDictCursor) as cursor:
                # Get all tables from public schema
                cursor.execute("""
                    SELECT table_name 
                    FROM information_schema.tables 
                    WHERE table_schema = 'public'
                    AND table_type = 'BASE TABLE'
                    ORDER BY table_name
                """)
                
                tables = [row['table_name'] for row in cursor.fetchall()]
                
                for table_name in tables:
                    table_info = self._extract_table_info(cursor, table_name)
                    schema["tables"].append(table_info)
                
                # Extract relationships (foreign keys)
                schema["relationships"] = self._extract_relationships(cursor)
        
        except Exception as e:
            raise RuntimeError(f"Failed to extract schema: {str(e)}")
        
        return schema
    
    def _extract_table_info(self, cursor, table_name: str) -> Dict:
        """Extract information for a single table"""
        cursor.execute("""
            SELECT 
                column_name,
                data_type,
                udt_name,
                character_maximum_length,
                is_nullable,
                column_default
            FROM information_schema.columns
            WHERE table_schema = 'public' AND table_name = %s
            ORDER BY ordinal_position
        """, (table_name,))
        
        columns = []
        for row in cursor.fetchall():
            # Build column type
            col_type = row['data_type']
            if row['character_maximum_length']:
                col_type = f"{row['udt_name']}({row['character_maximum_length']})"
            elif row['udt_name'] and row['udt_name'] != row['data_type']:
                col_type = row['udt_name']
            
            is_nullable = row['is_nullable'] == 'YES'
            
            # Check for primary key
            cursor.execute("""
                SELECT column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                WHERE tc.table_name = %s
                AND tc.constraint_type = 'PRIMARY KEY'
                AND kcu.column_name = %s
            """, (table_name, row['column_name']))
            is_pk = cursor.fetchone() is not None
            
            # Check for unique
            cursor.execute("""
                SELECT column_name
                FROM information_schema.table_constraints tc
                JOIN information_schema.key_column_usage kcu
                    ON tc.constraint_name = kcu.constraint_name
                WHERE tc.table_name = %s
                AND tc.constraint_type = 'UNIQUE'
                AND kcu.column_name = %s
            """, (table_name, row['column_name']))
            is_unique = cursor.fetchone() is not None
            
            column = {
                "name": row['column_name'],
                "type": col_type.upper(),
                "nullable": is_nullable,
                "primary_key": is_pk,
                "unique": is_unique,
                "default": str(row['column_default']) if row['column_default'] else None
            }
            columns.append(column)
        
        return {
            "name": table_name,
            "columns": columns
        }
    
    def _extract_relationships(self, cursor) -> List[Dict]:
        """Extract foreign key relationships"""
        cursor.execute("""
            SELECT 
                tc.table_name,
                kcu.column_name,
                ccu.table_name AS foreign_table_name,
                ccu.column_name AS foreign_column_name,
                tc.constraint_name
            FROM information_schema.table_constraints AS tc
            JOIN information_schema.key_column_usage AS kcu
                ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage AS ccu
                ON ccu.constraint_name = tc.constraint_name
            WHERE tc.constraint_type = 'FOREIGN KEY'
            AND tc.table_schema = 'public'
        """)
        
        relationships = []
        for row in cursor.fetchall():
            relationships.append({
                "from_table": row['table_name'],
                "from_column": row['column_name'],
                "to_table": row['foreign_table_name'],
                "to_column": row['foreign_column_name'],
                "constraint_name": row['constraint_name']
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
