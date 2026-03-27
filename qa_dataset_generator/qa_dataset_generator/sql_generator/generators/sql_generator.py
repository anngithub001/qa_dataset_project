"""
SQL Query Generator

Generates SQL queries from natural language questions using LLM with reasoning.
"""

from typing import Dict, Optional
import time

from ..llm_client import complete_user_message


class SQLGenerator:
    """Generate SQL queries from natural language questions"""
    
    def __init__(
        self, 
        api_key: str, 
        model: str = "llama-3.1-8b-instant",
        enable_reasoning: bool = True,
        temperature: float = 0.3,
        provider: str = "groq",
    ):
        """
        Args:
            api_key: API key for the selected provider
            model: Model id for that provider
            enable_reasoning: Enable step-by-step reasoning
            temperature: Temperature for generation
            provider: groq | openai | gemini
        """
        self.api_key = api_key or ""
        self.model = model
        self.enable_reasoning = enable_reasoning
        self.temperature = temperature
        self.provider = (provider or "groq").lower()
    
    def generate_sql(
        self, 
        question: str, 
        schema: Dict,
        max_retries: int = 3
    ) -> Optional[str]:
        """
        Generate SQL query from natural language question
        
        Args:
            question: Natural language question
            schema: Database schema dictionary
            max_retries: Maximum retry attempts
            
        Returns:
            SQL query string or None if generation fails
        """
        prompt = self._build_prompt(question, schema)
        
        for attempt in range(max_retries):
            try:
                raw = complete_user_message(
                    provider=self.provider,
                    api_key=self.api_key,
                    model=self.model,
                    user_content=prompt,
                    temperature=self.temperature,
                    max_tokens=500,
                )
                if not raw:
                    return None
                sql = self._extract_sql(raw)
                return sql

            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"[!] SQL generation error (attempt {attempt + 1}/{max_retries}): {e}")
                    print(f"[*] Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    print(f"[!] Failed to generate SQL after {max_retries} attempts: {e}")
                    return None
        
        return None
    
    def _build_prompt(self, question: str, schema: Dict) -> str:
        """Build prompt for SQL generation"""
        schema_text = self._format_schema(schema)
        
        reasoning_instruction = ""
        if self.enable_reasoning:
            reasoning_instruction = """
IMPORTANT: Think step by step:
1. Identify which tables are needed
2. Identify which columns to select
3. Determine any filters (WHERE clauses)
4. Determine any joins needed
5. Determine any aggregations (COUNT, SUM, etc.)
6. Determine any sorting (ORDER BY)
7. Write the SQL query

Show your reasoning, then provide the SQL query."""
        
        prompt = f"""You are a SQL expert. Convert the following natural language question into a SQL query.

Database Schema:
{schema_text}

Question: {question}
{reasoning_instruction}

Requirements:
1. Generate ONLY valid SQL syntax
2. Use proper table and column names from the schema
3. Include proper WHERE, JOIN, GROUP BY, ORDER BY clauses as needed
4. Do not include any explanation or markdown formatting
5. Return ONLY the SQL query

SQL Query:"""
        
        return prompt
    
    def _format_schema(self, schema: Dict) -> str:
        """Format schema for prompt"""
        lines = []
        
        for table in schema.get('tables', []):
            lines.append(f"\nTable: {table['name']}")
            for col in table.get('columns', []):
                col_info = f"  - {col['name']} ({col['type']})"
                if col.get('primary_key'):
                    col_info += " [PRIMARY KEY]"
                if col.get('unique'):
                    col_info += " [UNIQUE]"
                lines.append(col_info)
        
        return "\n".join(lines)
    
    def _extract_sql(self, content: str) -> Optional[str]:
        """Extract SQL query from LLM response"""
        # Remove markdown code blocks if present
        content = content.strip()
        
        # Remove ```sql or ``` markers
        if content.startswith('```'):
            lines = content.split('\n')
            # Remove first line (```sql) and last line (```)
            if len(lines) > 2:
                content = '\n'.join(lines[1:-1])
            elif len(lines) > 1:
                content = lines[1] if lines[0].startswith('```') else content
        
        # Find SQL query (usually starts with SELECT, INSERT, UPDATE, DELETE)
        sql_keywords = ['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'CREATE', 'ALTER', 'DROP']
        lines = content.split('\n')
        
        sql_lines = []
        in_sql = False
        
        for line in lines:
            line_upper = line.strip().upper()
            # Check if line starts with SQL keyword
            if any(line_upper.startswith(kw) for kw in sql_keywords):
                in_sql = True
                sql_lines.append(line)
            elif in_sql:
                # Continue SQL until we hit non-SQL content
                if line.strip() and not line.strip().startswith('--'):
                    sql_lines.append(line)
                elif line.strip().startswith('--') and len(sql_lines) > 0:
                    # Comment in SQL is okay
                    sql_lines.append(line)
                else:
                    break
        
        if sql_lines:
            sql = '\n'.join(sql_lines).strip()
            # Remove trailing semicolon if present (we'll add it if needed)
            sql = sql.rstrip(';').strip()
            return sql
        
        # If no SQL found, try to extract from the entire content
        content_clean = content.strip()
        if any(content_clean.upper().startswith(kw) for kw in sql_keywords):
            return content_clean.rstrip(';').strip()
        
        return None
