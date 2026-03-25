"""
OASST Format Converter (OpenAssistant)

Converts to OASST tree-structured conversation format.
"""

from typing import Dict, List


class OASSTFormat:
    """Convert to OASST (OpenAssistant) format"""
    
    def __init__(self, lang: str = "en"):
        """
        Initialize OASST format converter
        
        Args:
            lang: Language code (default: "en")
        """
        self.lang = lang
    
    def convert(
        self, 
        question: str, 
        sql: str, 
        schema: Dict
    ) -> Dict:
        """
        Convert question and SQL to OASST format
        
        Args:
            question: Natural language question
            sql: SQL query
            schema: Database schema
            
        Returns:
            Dictionary with text, role, lang, and replies
        """
        schema_text = self._format_schema(schema)
        
        prompt_text = f"Database Schema:\n{schema_text}\n\nQuestion: {question}"
        
        return {
            "text": prompt_text,
            "role": "prompter",
            "lang": self.lang,
            "replies": [
                {
                    "text": sql,
                    "role": "assistant",
                    "lang": self.lang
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
        Convert multiple question-SQL pairs to OASST format
        
        Args:
            questions: List of natural language questions
            sql_queries: List of SQL queries
            schema: Database schema
            
        Returns:
            List of OASST format dictionaries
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
