"""
Question-Answer Format Converter (Spider/WikiSQL Style)

Converts to simple question-answer format.
"""

from typing import Dict, List


class QuestionAnswerFormat:
    """Convert to question-answer format (Spider/WikiSQL style)"""
    
    def convert(
        self, 
        question: str, 
        sql: str, 
        schema: Dict
    ) -> Dict:
        """
        Convert question and SQL to question-answer format
        
        Args:
            question: Natural language question
            sql: SQL query
            schema: Database schema
            
        Returns:
            Dictionary with question, query, and schema
        """
        return {
            "db_id": schema.get('database_name', 'database'),
            "question": question,
            "query": sql,
            "schema": self._format_schema(schema)
        }
    
    def convert_batch(
        self, 
        questions: List[str], 
        sql_queries: List[str], 
        schema: Dict
    ) -> List[Dict]:
        """
        Convert multiple question-SQL pairs to question-answer format
        
        Args:
            questions: List of natural language questions
            sql_queries: List of SQL queries
            schema: Database schema
            
        Returns:
            List of question-answer format dictionaries
        """
        results = []
        
        for question, sql in zip(questions, sql_queries):
            result = self.convert(question, sql, schema)
            results.append(result)
        
        return results
    
    def _format_schema(self, schema: Dict) -> Dict:
        """Format schema as structured dictionary"""
        return {
            "database_name": schema.get('database_name', 'database'),
            "tables": [
                {
                    "table_name": table['name'],
                    "columns": [
                        {
                            "name": col['name'],
                            "type": col['type'],
                            "nullable": col.get('nullable', True),
                            "primary_key": col.get('primary_key', False),
                            "unique": col.get('unique', False)
                        }
                        for col in table.get('columns', [])
                    ]
                }
                for table in schema.get('tables', [])
            ]
        }
