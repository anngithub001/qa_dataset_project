"""
PDF Text Extractor
Extracts text from PDF files using unstructured library.
"""

import os
from typing import List, Dict
from unstructured.partition.pdf import partition_pdf


class PDFExtractor:
    """Extract text from PDF files."""
    
    def __init__(self, extract_images: bool = False, infer_table_structure: bool = True):
        """
        Initialize PDF extractor.
        
        Args:
            extract_images: Whether to extract images from PDFs
            infer_table_structure: Whether to infer table structure
        """
        self.extract_images = extract_images
        self.infer_table_structure = infer_table_structure
    
    def extract_from_file(self, pdf_path: str) -> str:
        """
        Extract text from a single PDF file.
        
        Args:
            pdf_path: Path to PDF file
        
        Returns:
            Extracted text as string
        """
        try:
            elements = partition_pdf(
                filename=pdf_path,
                extract_images_in_pdf=self.extract_images,
                infer_table_structure=self.infer_table_structure
            )
            text = "\n".join([el.text for el in elements if el.text])
            return text
        except Exception as e:
            print(f"[!] Error extracting from {pdf_path}: {e}")
            return ""
    
    def extract_from_directory(
        self, 
        pdf_dir: str, 
        save_extracted_text: bool = False,
        output_text_dir: str = None
    ) -> Dict[str, str]:
        """
        Extract text from all PDFs in a directory.
        
        Args:
            pdf_dir: Directory containing PDF files
            save_extracted_text: Whether to save extracted text to .txt files
            output_text_dir: Directory to save .txt files (default: pdf_dir/extracted_text)
        
        Returns:
            Dictionary mapping PDF filename to extracted text
        """
        extracted_texts = {}
        
        if not os.path.exists(pdf_dir):
            print(f"[!] Directory not found: {pdf_dir}")
            return extracted_texts
        
        pdf_files = [f for f in os.listdir(pdf_dir) if f.endswith(".pdf")]
        
        if not pdf_files:
            print(f"[!] No PDF files found in {pdf_dir}")
            return extracted_texts
        
        print(f"[*] Found {len(pdf_files)} PDF files")
        
        # Setup output directory for saving extracted text
        if save_extracted_text:
            if output_text_dir is None:
                output_text_dir = os.path.join(pdf_dir, "extracted_text")
            os.makedirs(output_text_dir, exist_ok=True)
            print(f"[*] Extracted text will be saved to: {output_text_dir}")
        
        for pdf_file in pdf_files:
            pdf_path = os.path.join(pdf_dir, pdf_file)
            print(f"[*] Extracting text from {pdf_file}...")
            text = self.extract_from_file(pdf_path)
            
            if text:
                extracted_texts[pdf_file] = text
                print(f"[✓] Extracted {len(text)} characters from {pdf_file}")
                
                # Save to .txt file if requested
                if save_extracted_text:
                    txt_filename = pdf_file.replace(".pdf", ".txt")
                    txt_path = os.path.join(output_text_dir, txt_filename)
                    with open(txt_path, "w", encoding="utf-8") as f:
                        f.write(text)
                    print(f"[✓] Saved extracted text to: {txt_path}")
            else:
                print(f"[!] Failed to extract text from {pdf_file}")
        
        return extracted_texts
