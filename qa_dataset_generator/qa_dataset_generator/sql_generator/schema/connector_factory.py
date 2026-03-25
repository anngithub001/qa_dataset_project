"""
Database Connector Factory

Factory to create appropriate database connector based on database type.
"""

from typing import Dict
from .mysql_connector import MySQLConnector
from .postgresql_connector import PostgreSQLConnector
from .sqlite_connector import SQLiteConnector
from .db_connector import DatabaseConnector


class ConnectorFactory:
    """Factory for creating database connectors"""
    
    _connectors = {
        'mysql': MySQLConnector,
        'postgresql': PostgreSQLConnector,
        'postgres': PostgreSQLConnector,  # Alias
        'sqlite': SQLiteConnector,
        'sqlite3': SQLiteConnector  # Alias
    }
    
    @classmethod
    def create(cls, db_type: str) -> DatabaseConnector:
        """
        Create a database connector
        
        Args:
            db_type: Database type ('mysql', 'postgresql', 'sqlite')
            
        Returns:
            Database connector instance
            
        Raises:
            ValueError: If database type is not supported
        """
        db_type_lower = db_type.lower()
        
        if db_type_lower not in cls._connectors:
            raise ValueError(
                f"Unsupported database type: {db_type}. "
                f"Supported types: {', '.join(cls._connectors.keys())}"
            )
        
        return cls._connectors[db_type_lower]()
    
    @classmethod
    def get_supported_types(cls) -> list:
        """Get list of supported database types"""
        return list(set(cls._connectors.keys()))
