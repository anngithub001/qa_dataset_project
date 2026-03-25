"""
Alpaca Format Converter

Converts to Alpaca instruction-following format.
"""

from typing import Dict, List


class AlpacaFormat:
    """Convert to Alpaca instruction format"""
    
    def __init__(self, instruction: str = None):
        """
        Initialize Alpaca format converter
        
        Args:
            instruction: Custom instruction text (optional)
        """
        self.instruction = instruction or (
            "Convert the following natural language question into a SQL query."
        )
    
    def convert(
        self, 
        question: str, 
        sql: str, 
        schema: Dict
    ) -> Dict:
        """
        Convert question and SQL to Alpaca format
        
        Args:
            question: Natural language question
            sql: SQL query
            schema: Database schema
            
        Returns:
            Dictionary with instruction, input, and output
        """
        schema_text = self._format_schema(schema)
        
        input_text = f"Database Schema:\n{schema_text}\n\nQuestion: {question}"
        
        return {
            "instruction": self.instruction,
            "input": input_text,
            "output": sql
        }
    
    def convert_batch(
        self, 
        questions: List[str], 
        sql_queries: List[str], 
        schema: Dict
    ) -> List[Dict]:
        """
        Convert multiple question-SQL pairs to Alpaca format
        
        Args:
            questions: List of natural language questions
            sql_queries: List of SQL queries
            schema: Database schema
            
        Returns:
            List of Alpaca format dictionaries
        """
        results = []
        
        for question, sql in zip(questions, sql_queries):
            result = self.convert(question, sql, schema)
            results.append(result)
        
        return results
    
    def _format_schema(self, schema: Dict) -> str:
        """Format schema as text"""
        lines = []
        
        for table in schema.get('tables', []):
            table_name = table['name']
            columns = []
            for col in table.get('columns', []):
                col_str = f"{col['name']}({col['type']})"
                columns.append(col_str)
            lines.append(f"{table_name}({', '.join(columns)})")
        
        return "\n".join(lines)
