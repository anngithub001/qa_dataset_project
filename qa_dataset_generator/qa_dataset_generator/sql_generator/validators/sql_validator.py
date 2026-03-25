"""
SQL Validator

Validates SQL query syntax and structure.
"""

import re
from typing import Dict, List, Optional, Tuple


class SQLValidator:
    """Validate SQL queries"""
    
    def __init__(self):
        self.sql_keywords = [
            'SELECT', 'FROM', 'WHERE', 'JOIN', 'INNER JOIN', 'LEFT JOIN', 
            'RIGHT JOIN', 'FULL JOIN', 'ON', 'GROUP BY', 'ORDER BY', 
            'HAVING', 'LIMIT', 'OFFSET', 'INSERT', 'UPDATE', 'DELETE',
            'CREATE', 'ALTER', 'DROP', 'UNION', 'INTERSECT', 'EXCEPT'
        ]
    
    def validate(
        self, 
        sql: str, 
        schema: Dict,
        strict: bool = True
    ) -> Tuple[bool, List[str]]:
        """
        Validate SQL query
        
        Args:
            sql: SQL query to validate
            schema: Database schema
            strict: If True, perform strict validation
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        if not sql or not sql.strip():
            return False, ["SQL query is empty"]
        
        # Basic syntax checks
        syntax_errors = self._check_syntax(sql)
        errors.extend(syntax_errors)
        
        if strict:
            # Schema validation
            schema_errors = self._check_schema(sql, schema)
            errors.extend(schema_errors)
        
        is_valid = len(errors) == 0
        return is_valid, errors
    
    def _check_syntax(self, sql: str) -> List[str]:
        """Check basic SQL syntax"""
        errors = []
        sql_upper = sql.upper().strip()
        
        # Check for balanced parentheses
        if sql.count('(') != sql.count(')'):
            errors.append("Unbalanced parentheses")
        
        # Check for balanced quotes
        single_quotes = sql.count("'") - sql.count("\\'")
        if single_quotes % 2 != 0:
            errors.append("Unbalanced single quotes")
        
        double_quotes = sql.count('"') - sql.count('\\"')
        if double_quotes % 2 != 0:
            errors.append("Unbalanced double quotes")
        
        # Check for basic SQL structure
        if not any(sql_upper.startswith(kw) for kw in ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'ALTER', 'DROP']):
            errors.append("SQL query must start with a valid SQL keyword")
        
        # Check for common syntax errors
        if 'SELECT' in sql_upper and 'FROM' not in sql_upper:
            errors.append("SELECT statement must include FROM clause")
        
        return errors
    
    def _check_schema(self, sql: str, schema: Dict) -> List[str]:
        """Check if SQL uses valid table and column names from schema"""
        errors = []
        
        # Extract table names from schema
        valid_tables = {table['name'].lower() for table in schema.get('tables', [])}
        valid_columns = {}
        
        for table in schema.get('tables', []):
            table_name = table['name'].lower()
            valid_columns[table_name] = {col['name'].lower() for col in table.get('columns', [])}
        
        # Extract table names from SQL (simple extraction)
        sql_lower = sql.lower()
        
        # Find FROM and JOIN clauses
        from_match = re.search(r'\bfrom\s+(\w+)', sql_lower)
        if from_match:
            table_name = from_match.group(1)
            if table_name not in valid_tables:
                errors.append(f"Table '{table_name}' not found in schema")
        
        # Find JOIN clauses
        join_matches = re.findall(r'\bjoin\s+(\w+)', sql_lower)
        for table_name in join_matches:
            if table_name not in valid_tables:
                errors.append(f"Table '{table_name}' in JOIN not found in schema")
        
        # Note: Column validation is more complex and would require full SQL parsing
        # For Phase 1, we'll do basic validation
        
        return errors
