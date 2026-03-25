"""
JSON Exporter

Exports data to JSON format.
"""

import json
from typing import List, Dict
from pathlib import Path


class JSONExporter:
    """Export data to JSON format"""
    
    def export(
        self, 
        data: List[Dict], 
        output_path: str,
        metadata: Dict = None
    ) -> str:
        """
        Export data to JSON file
        
        Args:
            data: List of data items to export
            output_path: Output file path
            metadata: Optional metadata to include
            
        Returns:
            Path to exported file
        """
        output = {
            "metadata": metadata or {},
            "data": data
        }
        
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)
        
        return str(output_file)
