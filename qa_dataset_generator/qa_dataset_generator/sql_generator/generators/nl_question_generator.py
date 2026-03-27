"""
Natural Language Question Generator

Generates natural language questions from database schema.
"""

import re
from typing import List, Dict

from ..llm_client import complete_user_message


class NLQuestionGenerator:
    """Generate natural language questions from schema"""
    
    def __init__(
        self,
        api_key: str,
        model: str = "llama-3.1-8b-instant",
        provider: str = "groq",
    ):
        """
        Args:
            api_key: API key for the selected provider
            model: Model id for that provider
            provider: groq | openai | gemini
        """
        self.api_key = api_key or ""
        self.model = model
        self.provider = (provider or "groq").lower()
    
    def generate_questions(
        self, 
        schema: Dict, 
        num_questions: int = 50,
        question_types: List[str] = None
    ) -> List[str]:
        """
        Generate natural language questions from schema
        
        Args:
            schema: Database schema dictionary
            num_questions: Number of questions to generate
            question_types: Types of questions (SELECT, INSERT, UPDATE, DELETE, etc.)
            
        Returns:
            List of natural language questions
        """
        if question_types is None:
            question_types = ["SELECT", "COUNT", "AGGREGATE", "JOIN", "FILTER", "SORT"]
        
        # Build schema description
        schema_text = self._format_schema(schema)
        
        # Generate questions in batches
        questions = []
        batch_size = 10
        remaining = num_questions
        
        while remaining > 0:
            current_batch = min(batch_size, remaining)
            batch_questions = self._generate_batch(
                schema_text, 
                current_batch, 
                question_types,
                len(questions)  # Already generated count
            )
            questions.extend(batch_questions)
            remaining -= len(batch_questions)
            
            if len(batch_questions) == 0:
                break  # Stop if no questions generated
        
        return questions[:num_questions]
    
    def _format_schema(self, schema: Dict) -> str:
        """Format schema as text for prompt"""
        lines = [f"Database: {schema.get('database_name', 'database')}\n"]
        lines.append("Tables and Columns:\n")
        
        for table in schema.get('tables', []):
            lines.append(f"\nTable: {table['name']}")
            for col in table.get('columns', []):
                col_info = f"  - {col['name']} ({col['type']})"
                if col.get('primary_key'):
                    col_info += " [PRIMARY KEY]"
                if col.get('unique'):
                    col_info += " [UNIQUE]"
                if not col.get('nullable'):
                    col_info += " [NOT NULL]"
                lines.append(col_info)
        
        return "\n".join(lines)
    
    def _generate_batch(
        self, 
        schema_text: str, 
        num_questions: int,
        question_types: List[str],
        existing_count: int
    ) -> List[str]:
        """Generate a batch of questions"""
        prompt = f"""Given the following database schema, generate {num_questions} diverse natural language questions that users might ask to query this database.

{schema_text}

Requirements:
1. Generate questions that can be answered with SQL queries
2. Include different question types: {', '.join(question_types)}
3. Questions should be clear and specific
4. Use natural, conversational language
5. Each question should be on a new line
6. Number each question (e.g., "1. What are...")

Generate exactly {num_questions} questions:"""

        try:
            content = complete_user_message(
                provider=self.provider,
                api_key=self.api_key,
                model=self.model,
                user_content=prompt,
                temperature=0.8,
                max_tokens=2000,
            )
            if not content:
                return []
            questions = self._parse_questions(content)
            return questions

        except Exception as e:
            print(f"[!] Error generating questions: {e}")
            return []
    
    def _parse_questions(self, content: str) -> List[str]:
        """Parse questions from LLM response"""
        questions = []
        lines = content.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Remove numbering (1., 2., etc.)
            line = re.sub(r'^\d+[\.\)]\s*', '', line)
            
            # Check if it looks like a question
            if '?' in line or line.lower().startswith(('what', 'how', 'which', 'who', 'when', 'where', 'show', 'list', 'get', 'find', 'count')):
                questions.append(line.rstrip('?'))
        
        return questions
