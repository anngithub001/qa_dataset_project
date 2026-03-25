"""
JSONL Exporter

Exports data to JSONL format (one JSON object per line).
"""

import json
from typing import List, Dict
from pathlib import Path


class JSONLExporter:
    """Export data to JSONL format"""
    
    def export(
        self, 
        data: List[Dict], 
        output_path: str
    ) -> str:
        """
        Export data to JSONL file
        
        Args:
            data: List of data items to export
            output_path: Output file path
            
        Returns:
            Path to exported file
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            for item in data:
                json_line = json.dumps(item, ensure_ascii=False)
                f.write(json_line + '\n')
        
        return str(output_file)
