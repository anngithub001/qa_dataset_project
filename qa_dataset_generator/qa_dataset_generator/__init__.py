"""
QA Dataset Generator - A library for generating high-quality Question-Answer datasets from documents.
"""

__version__ = "0.1.0"

from .generators import GroqGenerator
from .extractors import PDFExtractor
from .processors import TextPreprocessor
from .pipeline import QADatasetPipeline

__all__ = [
    'GroqGenerator',
    'PDFExtractor',
    'TextPreprocessor',
    'QADatasetPipeline'
]
