"""
SQL Schema Parser

Parses SQL DDL files to extract database schema information.
"""

import re
from typing import Dict, List, Optional
from dataclasses import dataclass, field


@dataclass
class Column:
    """Represents a database column"""
    name: str
    type: str
    nullable: bool = True
    primary_key: bool = False
    unique: bool = False
    default: Optional[str] = None
    foreign_key: Optional[Dict] = None


@dataclass
class Table:
    """Represents a database table"""
    name: str
    columns: List[Column] = field(default_factory=list)
    indexes: List[Dict] = field(default_factory=list)


@dataclass
class Schema:
    """Represents a complete database schema"""
    database_name: str
    tables: List[Table] = field(default_factory=list)
    relationships: List[Dict] = field(default_factory=list)


class SchemaParser:
    """Parse SQL DDL files to extract schema information"""
    
    def __init__(self):
        self.table_pattern = re.compile(
            r'CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?`?(\w+)`?\s*\(', 
            re.IGNORECASE
        )
        self.column_pattern = re.compile(
            r'`?(\w+)`?\s+(\w+(?:\([^)]+\))?)\s*(.*?)(?:,|\))',
            re.IGNORECASE
        )
    
    def parse_file(self, file_path: str) -> Schema:
        """
        Parse SQL schema file
        
        Args:
            file_path: Path to SQL file
            
        Returns:
            Schema object
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return self.parse(content)
    
    def parse(self, sql_content: str) -> Schema:
        """
        Parse SQL content string
        
        Args:
            sql_content: SQL DDL content
            
        Returns:
            Schema object
        """
        # Extract database name if present
        db_match = re.search(r'CREATE\s+DATABASE\s+(?:IF\s+NOT\s+EXISTS\s+)?`?(\w+)`?', 
                           sql_content, re.IGNORECASE)
        database_name = db_match.group(1) if db_match else "database"
        
        # Find all table definitions
        tables = []
        table_matches = list(self.table_pattern.finditer(sql_content))
        
        for i, match in enumerate(table_matches):
            table_name = match.group(1)
            start_pos = match.end()
            
            # Find end of table definition
            if i < len(table_matches) - 1:
                end_pos = table_matches[i + 1].start()
            else:
                # Find closing parenthesis
                paren_count = 1
                end_pos = start_pos
                while end_pos < len(sql_content) and paren_count > 0:
                    if sql_content[end_pos] == '(':
                        paren_count += 1
                    elif sql_content[end_pos] == ')':
                        paren_count -= 1
                    end_pos += 1
            
            table_def = sql_content[start_pos:end_pos]
            columns = self._parse_columns(table_def)
            
            table = Table(name=table_name, columns=columns)
            tables.append(table)
        
        return Schema(database_name=database_name, tables=tables)
    
    def _parse_columns(self, table_def: str) -> List[Column]:
        """Parse column definitions from table definition"""
        columns = []
        lines = table_def.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line or line.startswith('--') or line.startswith('PRIMARY KEY') or line.startswith('FOREIGN KEY'):
                continue
            
            # Remove trailing comma
            line = line.rstrip(',').strip()
            if not line:
                continue
            
            # Match column definition
            match = re.match(
                r'`?(\w+)`?\s+(\w+(?:\([^)]+\))?)\s*(.*)',
                line,
                re.IGNORECASE
            )
            
            if not match:
                continue
            
            col_name = match.group(1)
            col_type = match.group(2)
            col_attrs = match.group(3).upper() if match.group(3) else ""
            
            # Parse attributes
            nullable = 'NOT NULL' not in col_attrs
            primary_key = 'PRIMARY KEY' in col_attrs
            unique = 'UNIQUE' in col_attrs
            
            # Extract default value
            default_match = re.search(r'DEFAULT\s+([^\s,]+)', col_attrs, re.IGNORECASE)
            default = default_match.group(1) if default_match else None
            
            column = Column(
                name=col_name,
                type=col_type,
                nullable=nullable,
                primary_key=primary_key,
                unique=unique,
                default=default
            )
            columns.append(column)
        
        return columns
    
    def to_dict(self, schema: Schema) -> Dict:
        """Convert Schema object to dictionary"""
        return {
            "database_name": schema.database_name,
            "tables": [
                {
                    "name": table.name,
                    "columns": [
                        {
                            "name": col.name,
                            "type": col.type,
                            "nullable": col.nullable,
                            "primary_key": col.primary_key,
                            "unique": col.unique,
                            "default": col.default
                        }
                        for col in table.columns
                    ]
                }
                for table in schema.tables
            ]
        }
