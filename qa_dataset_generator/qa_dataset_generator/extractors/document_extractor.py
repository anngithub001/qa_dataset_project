"""
Document Text Extractor
Extracts text from multiple file formats using unstructured library.
"""

import os
from typing import Dict
from unstructured.partition.auto import partition


class DocumentExtractor:
    """Extract text from multiple document formats."""
    
    SUPPORTED_EXTENSIONS = {
        '.pdf', '.docx', '.doc', '.txt', '.html', '.htm', 
        '.xlsx', '.xls', '.pptx', '.ppt', '.rtf', '.xml'
    }
    
    def __init__(self):
        """Initialize document extractor."""
        pass
    
    def _get_file_extension(self, filepath: str) -> str:
        """Get file extension in lowercase."""
        return os.path.splitext(filepath)[1].lower()
    
    def _is_supported(self, filepath: str) -> bool:
        """Check if file format is supported."""
        ext = self._get_file_extension(filepath)
        return ext in self.SUPPORTED_EXTENSIONS
    
    def extract_from_file(self, file_path: str) -> str:
        """
        Extract text from a single file.
        
        Args:
            file_path: Path to file (PDF, DOCX, TXT, etc.)
        
        Returns:
            Extracted text as string
        """
        if not os.path.exists(file_path):
            print(f"[!] File not found: {file_path}")
            return ""
        
        if not self._is_supported(file_path):
            ext = self._get_file_extension(file_path)
            print(f"[!] Unsupported file format: {ext}")
            return ""
        
        try:
            # Use unstructured's auto partition to handle multiple formats
            elements = partition(filename=file_path)
            text = "\n".join([el.text for el in elements if el.text])
            return text
        except Exception as e:
            print(f"[!] Error extracting from {file_path}: {e}")
            return ""
    
    def extract_from_directory(
        self, 
        doc_dir: str, 
        save_extracted_text: bool = False,
        output_text_dir: str = None
    ) -> Dict[str, str]:
        """
        Extract text from all supported files in a directory.
        
        Args:
            doc_dir: Directory containing document files
            save_extracted_text: Whether to save extracted text to .txt files
            output_text_dir: Directory to save .txt files (default: doc_dir/extracted_text)
        
        Returns:
            Dictionary mapping filename to extracted text
        """
        extracted_texts = {}
        
        if not os.path.exists(doc_dir):
            print(f"[!] Directory not found: {doc_dir}")
            return extracted_texts
        
        # Find all supported files
        all_files = os.listdir(doc_dir)
        supported_files = [
            f for f in all_files 
            if self._is_supported(os.path.join(doc_dir, f))
        ]
        
        if not supported_files:
            print(f"[!] No supported files found in {doc_dir}")
            print(f"[*] Supported formats: {', '.join(self.SUPPORTED_EXTENSIONS)}")
            return extracted_texts
        
        print(f"[*] Found {len(supported_files)} supported files")
        
        # Setup output directory for saving extracted text
        if save_extracted_text:
            if output_text_dir is None:
                output_text_dir = os.path.join(doc_dir, "extracted_text")
            os.makedirs(output_text_dir, exist_ok=True)
            print(f"[*] Extracted text will be saved to: {output_text_dir}")
        
        for file_name in supported_files:
            file_path = os.path.join(doc_dir, file_name)
            print(f"[*] Extracting text from {file_name}...")
            text = self.extract_from_file(file_path)
            
            if text:
                extracted_texts[file_name] = text
                print(f"[✓] Extracted {len(text)} characters from {file_name}")
                
                # Save to .txt file if requested
                if save_extracted_text:
                    txt_filename = os.path.splitext(file_name)[0] + ".txt"
                    txt_path = os.path.join(output_text_dir, txt_filename)
                    with open(txt_path, "w", encoding="utf-8") as f:
                        f.write(text)
                    print(f"[✓] Saved extracted text to: {txt_path}")
            else:
                print(f"[!] Failed to extract text from {file_name}")
        
        return extracted_texts
