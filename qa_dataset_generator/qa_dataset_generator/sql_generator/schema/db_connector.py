"""
Database Connector - Abstract Base Class

Defines the interface for database connectors.
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional


class DatabaseConnector(ABC):
    """Abstract base class for database connectors"""
    
    def __init__(self):
        self.connection = None
        self.connected = False
    
    @abstractmethod
    def connect(self, connection_params: Dict) -> bool:
        """
        Establish database connection
        
        Args:
            connection_params: Dictionary with connection parameters
                - For MySQL/PostgreSQL: host, port, username, password, database
                - For SQLite: database (file path)
        
        Returns:
            True if connection successful, False otherwise
        """
        pass
    
    @abstractmethod
    def extract_schema(self, database_name: Optional[str] = None) -> Dict:
        """
        Extract schema from database
        
        Args:
            database_name: Optional database name (for multi-database systems)
        
        Returns:
            Schema dictionary in internal format
        """
        pass
    
    @abstractmethod
    def test_connection(self) -> bool:
        """
        Test if connection is valid
        
        Returns:
            True if connection is active, False otherwise
        """
        pass
    
    @abstractmethod
    def close(self):
        """Close database connection"""
        pass
    
    def __enter__(self):
        """Context manager entry"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
