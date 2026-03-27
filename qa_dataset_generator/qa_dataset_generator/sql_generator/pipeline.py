"""
SQL Dataset Generation Pipeline

Orchestrates the entire SQL dataset generation process.
"""

from typing import Dict, List, Optional
import os
from datetime import datetime

from .schema.schema_parser import SchemaParser
from .schema.connector_factory import ConnectorFactory
from .generators.nl_question_generator import NLQuestionGenerator
from .generators.sql_generator import SQLGenerator
from .validators.sql_validator import SQLValidator
from .formats.format_factory import FormatFactory
from .exporters.json_exporter import JSONExporter
from .exporters.jsonl_exporter import JSONLExporter
from .exporters.excel_exporter import ExcelExporter


class SQLDatasetPipeline:
    """Main pipeline for SQL dataset generation"""
    
    def __init__(
        self,
        groq_api_key: str = "",
        model: str = "llama-3.1-8b-instant",
        enable_reasoning: bool = True,
        llm_provider: str = "groq",
        api_key: Optional[str] = None,
    ):
        """
        Args:
            groq_api_key: API key (legacy parameter name; used if api_key is None)
            model: Model id for the selected provider
            enable_reasoning: Enable reasoning mode for SQL generation
            llm_provider: groq | openai | gemini
            api_key: Optional override for the key (same secret as groq_api_key when only Groq)
        """
        key = (api_key if api_key is not None else groq_api_key) or ""
        self.api_key = key.strip()
        self.model = model
        self.enable_reasoning = enable_reasoning
        self.llm_provider = (llm_provider or "groq").lower()

        self.schema_parser = SchemaParser()
        self.nl_generator = NLQuestionGenerator(
            api_key=self.api_key, model=model, provider=self.llm_provider
        )
        self.sql_generator = SQLGenerator(
            api_key=self.api_key,
            model=model,
            enable_reasoning=enable_reasoning,
            provider=self.llm_provider,
        )
        self.validator = SQLValidator()

        self.json_exporter = JSONExporter()
        self.jsonl_exporter = JSONLExporter()
        self.excel_exporter = ExcelExporter()
    
    def generate_dataset(
        self,
        schema: Dict,
        training_format: str = "conversation",
        num_questions: int = 50,
        output_formats: List[str] = None,
        output_dir: str = "output/sql_datasets",
        validate_sql: bool = True,
        strict_validation: bool = False
    ) -> Dict:
        """
        Generate SQL training dataset
        
        Args:
            schema: Database schema dictionary
            training_format: Training format ('conversation', 'question_answer')
            num_questions: Number of questions to generate
            output_formats: List of output formats ['json', 'jsonl']
            output_dir: Output directory
            validate_sql: Whether to validate SQL queries
            strict_validation: Whether to use strict validation
            
        Returns:
            Dictionary with results and statistics
        """
        if output_formats is None:
            output_formats = ['json', 'jsonl']
        
        print(f"\n{'='*60}")
        print("SQL DATASET GENERATION")
        print(f"{'='*60}")
        print(f"Schema: {schema.get('database_name', 'database')}")
        print(f"Tables: {len(schema.get('tables', []))}")
        print(f"Training Format: {training_format}")
        print(f"Number of Questions: {num_questions}")
        print(f"Output Formats: {', '.join(output_formats)}")
        print(f"{'='*60}\n")
        
        # Step 1: Generate natural language questions
        print("[*] Generating natural language questions...")
        questions = self.nl_generator.generate_questions(
            schema=schema,
            num_questions=num_questions
        )
        print(f"[✓] Generated {len(questions)} questions")
        
        if not questions:
            return {
                "success": False,
                "error": "Failed to generate questions"
            }
        
        # Step 2: Generate SQL queries
        print(f"\n[*] Generating SQL queries...")
        sql_queries = []
        valid_queries = []
        invalid_queries = []
        
        for i, question in enumerate(questions, 1):
            print(f"[*] Generating SQL for question {i}/{len(questions)}: {question[:50]}...")
            sql = self.sql_generator.generate_sql(question, schema)
            
            if sql:
                # Validate SQL if enabled
                if validate_sql:
                    is_valid, errors = self.validator.validate(sql, schema, strict=strict_validation)
                    if is_valid:
                        valid_queries.append((question, sql))
                        sql_queries.append(sql)
                        print(f"[✓] Valid SQL generated")
                    else:
                        invalid_queries.append((question, sql, errors))
                        print(f"[!] Invalid SQL: {', '.join(errors)}")
                else:
                    valid_queries.append((question, sql))
                    sql_queries.append(sql)
                    print(f"[✓] SQL generated (not validated)")
            else:
                invalid_queries.append((question, None, ["Failed to generate SQL"]))
                print(f"[!] Failed to generate SQL")
        
        print(f"\n[✓] Generated {len(valid_queries)} valid SQL queries")
        if invalid_queries:
            print(f"[!] {len(invalid_queries)} invalid/failed queries")
        
        if not valid_queries:
            return {
                "success": False,
                "error": "No valid SQL queries generated"
            }
        
        # Step 3: Convert to training format
        print(f"\n[*] Converting to {training_format} format...")
        format_converter = FormatFactory.create(training_format)
        
        questions_only = [q for q, _ in valid_queries]
        sqls_only = [s for _, s in valid_queries]
        
        formatted_data = format_converter.convert_batch(
            questions=questions_only,
            sql_queries=sqls_only,
            schema=schema
        )
        print(f"[✓] Converted {len(formatted_data)} items to {training_format} format")
        
        # Step 4: Export to files
        print(f"\n[*] Exporting to files...")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        db_name = schema.get('database_name', 'database').replace(' ', '_')
        base_filename = f"{db_name}_{training_format}_{timestamp}"
        
        output_files = []
        metadata = {
            "database_name": schema.get('database_name', 'database'),
            "training_format": training_format,
            "num_questions": len(questions),
            "valid_queries": len(valid_queries),
            "invalid_queries": len(invalid_queries),
            "generated_at": datetime.now().isoformat()
        }
        
        if 'json' in output_formats:
            json_path = os.path.join(output_dir, f"{base_filename}.json")
            json_file = self.json_exporter.export(formatted_data, json_path, metadata)
            output_files.append(json_file)
            print(f"[✓] Exported JSON: {json_file}")
        
        if 'jsonl' in output_formats:
            jsonl_path = os.path.join(output_dir, f"{base_filename}.jsonl")
            jsonl_file = self.jsonl_exporter.export(formatted_data, jsonl_path)
            output_files.append(jsonl_file)
            print(f"[✓] Exported JSONL: {jsonl_file}")
        
        if 'excel' in output_formats:
            excel_path = os.path.join(output_dir, f"{base_filename}.xlsx")
            excel_file = self.excel_exporter.export(
                formatted_data,
                excel_path,
                metadata=metadata,
                format_type=training_format,
                include_schema=False
            )
            output_files.append(excel_file)
            print(f"[✓] Exported Excel: {excel_file}")
        
        print(f"\n{'='*60}")
        print("GENERATION COMPLETE")
        print(f"{'='*60}")
        print(f"Total Questions: {len(questions)}")
        print(f"Valid SQL Queries: {len(valid_queries)}")
        print(f"Invalid/Failed: {len(invalid_queries)}")
        print(f"Output Files: {len(output_files)}")
        print(f"{'='*60}\n")
        
        return {
            "success": True,
            "dataset": formatted_data,
            "statistics": {
                "total_questions": len(questions),
                "valid_queries": len(valid_queries),
                "invalid_queries": len(invalid_queries),
                "validation_rate": len(valid_queries) / len(questions) * 100 if questions else 0
            },
            "output_files": output_files,
            "metadata": metadata
        }
    
    def parse_schema_file(self, file_path: str) -> Dict:
        """
        Parse SQL schema file
        
        Args:
            file_path: Path to SQL schema file
            
        Returns:
            Schema dictionary
        """
        schema_obj = self.schema_parser.parse_file(file_path)
        return self.schema_parser.to_dict(schema_obj)
    
    def extract_schema_from_database(self, connection_params: Dict) -> Dict:
        """
        Extract schema from a live database connection
        
        Args:
            connection_params: Dictionary with connection parameters
                {
                    'db_type': 'mysql'|'postgresql'|'sqlite',
                    'host': '...' (for MySQL/PostgreSQL),
                    'port': 3306 (for MySQL/PostgreSQL),
                    'username': '...' (for MySQL/PostgreSQL),
                    'password': '...' (for MySQL/PostgreSQL),
                    'database': '...' (database name or SQLite file path)
                }
            
        Returns:
            Schema dictionary in the same format as parse_schema_file()
        """
        db_type = connection_params.get('db_type', 'mysql').lower()
        
        # Create appropriate connector using factory
        connector = ConnectorFactory.create(db_type)
        
        try:
            # Connect to database
            connector.connect(connection_params)
            
            # Extract schema
            schema = connector.extract_schema()
            
            return schema
            
        finally:
            # Always close connection
            connector.close()
