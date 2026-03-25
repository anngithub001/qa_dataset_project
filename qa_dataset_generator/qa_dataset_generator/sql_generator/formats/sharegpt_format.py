"""
ShareGPT Format Converter

Converts to ShareGPT conversation format.
"""

from typing import Dict, List


class ShareGPTFormat:
    """Convert to ShareGPT conversation format"""
    
    def __init__(self, system_prompt: str = None):
        """
        Initialize ShareGPT format converter
        
        Args:
            system_prompt: Custom system prompt (optional)
        """
        self.system_prompt = system_prompt or (
            "You are a SQL query generator."
        )
    
    def convert(
        self, 
        question: str, 
        sql: str, 
        schema: Dict
    ) -> Dict:
        """
        Convert question and SQL to ShareGPT format
        
        Args:
            question: Natural language question
            sql: SQL query
            schema: Database schema
            
        Returns:
            Dictionary with conversations array
        """
        schema_text = self._format_schema(schema)
        
        user_content = f"Database Schema:\n{schema_text}\n\nQuestion: {question}"
        
        return {
            "conversations": [
                {
                    "from": "system",
                    "value": self.system_prompt
                },
                {
                    "from": "human",
                    "value": user_content
                },
                {
                    "from": "gpt",
                    "value": sql
                }
            ]
        }
    
    def convert_batch(
        self, 
        questions: List[str], 
        sql_queries: List[str], 
        schema: Dict
    ) -> List[Dict]:
        """
        Convert multiple question-SQL pairs to ShareGPT format
        
        Args:
            questions: List of natural language questions
            sql_queries: List of SQL queries
            schema: Database schema
            
        Returns:
            List of ShareGPT format dictionaries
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
