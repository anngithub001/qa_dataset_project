"""
Excel Exporter

Exports data to Excel (.xlsx) format.
"""

import pandas as pd
from typing import List, Dict, Optional
from pathlib import Path


def _flatten_message_text(value):
    """Conversation export may use list[str] for readable JSON; Excel needs one string."""
    if isinstance(value, list):
        return "".join(value)
    return value if value is not None else ""


class ExcelExporter:
    """Export data to Excel format"""
    
    def export(
        self,
        data: List[Dict],
        output_path: str,
        metadata: Dict = None,
        format_type: str = "conversation",
        include_schema: bool = False
    ) -> str:
        """
        Export data to Excel file
        
        Args:
            data: List of formatted data items
            output_path: Output file path
            metadata: Optional metadata to include
            format_type: Training format type (for extracting question/SQL)
            include_schema: Whether to include schema column
        
        Returns:
            Path to exported file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Extract question and SQL from each data item
        rows = []
        for item in data:
            question, sql, schema_text = self._extract_data(item, format_type)
            
            row = {
                "Question": question,
                "SQL Query": sql
            }
            
            if include_schema:
                row["Schema"] = schema_text
            
            rows.append(row)
        
        # Create DataFrame
        df = pd.DataFrame(rows)
        
        # Write to Excel with metadata sheet if provided
        with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
            # Write data sheet
            df.to_excel(writer, sheet_name='Dataset', index=False)
            
            # Write metadata sheet if provided
            if metadata:
                metadata_df = pd.DataFrame([metadata])
                metadata_df.to_excel(writer, sheet_name='Metadata', index=False)
        
        return str(output_file)
    
    def _extract_data(self, data_item: Dict, format_type: str) -> tuple:
        """
        Extract question, SQL, and schema from formatted data item
        
        Args:
            data_item: Formatted data item (varies by format)
            format_type: Format type ('conversation', 'alpaca', etc.)
        
        Returns:
            Tuple of (question, sql, schema_text)
        """
        question = ""
        sql = ""
        schema_text = ""
        
        if format_type == 'conversation':
            # Extract from messages array
            user_msg = next((m for m in data_item['messages'] if m['role'] == 'user'), None)
            assistant_msg = next((m for m in data_item['messages'] if m['role'] == 'assistant'), None)
            
            if user_msg:
                content = _flatten_message_text(user_msg.get('content'))
                # Extract schema and question
                if 'Database Schema:' in content and 'Question:' in content:
                    parts = content.split('Question:')
                    schema_text = parts[0].replace('Database Schema:', '').strip()
                    question = parts[1].strip() if len(parts) > 1 else ""
                else:
                    question = content
            
            if assistant_msg:
                sql = _flatten_message_text(assistant_msg.get('content'))
        
        elif format_type == 'alpaca':
            question = data_item.get('input', '')
            if 'Question:' in question:
                question = question.split('Question:')[-1].strip()
            if 'Database Schema:' in question:
                parts = question.split('Question:')
                schema_text = parts[0].replace('Database Schema:', '').strip()
                question = parts[1].strip() if len(parts) > 1 else ""
            
            sql = data_item.get('output', '')
        
        elif format_type == 'sharegpt':
            # Extract from conversations array
            human_msg = next((c for c in data_item['conversations'] if c['from'] == 'human'), None)
            gpt_msg = next((c for c in data_item['conversations'] if c['from'] == 'gpt'), None)
            
            if human_msg:
                content = human_msg['value']
                if 'Database Schema:' in content and 'Question:' in content:
                    parts = content.split('Question:')
                    schema_text = parts[0].replace('Database Schema:', '').strip()
                    question = parts[1].strip() if len(parts) > 1 else ""
                else:
                    question = content
            
            if gpt_msg:
                sql = gpt_msg['value']
        
        elif format_type == 'oasst':
            text = data_item.get('text', '')
            if 'Database Schema:' in text and 'Question:' in text:
                parts = text.split('Question:')
                schema_text = parts[0].replace('Database Schema:', '').strip()
                question = parts[1].strip() if len(parts) > 1 else ""
            else:
                question = text
            
            if data_item.get('replies') and len(data_item['replies']) > 0:
                sql = data_item['replies'][0].get('text', '')
        
        elif format_type == 'question_answer':
            question = data_item.get('question', '')
            sql = data_item.get('query', '')
            # Extract schema from structured format
            schema_data = data_item.get('schema', {})
            if isinstance(schema_data, dict):
                schema_lines = []
                for table in schema_data.get('tables', []):
                    table_name = table.get('table_name', '')
                    columns = []
                    for col in table.get('columns', []):
                        col_str = f"{col.get('name', '')}({col.get('type', '')})"
                        columns.append(col_str)
                    schema_lines.append(f"{table_name}({', '.join(columns)})")
                schema_text = "\n".join(schema_lines)
        
        return question, sql, schema_text
