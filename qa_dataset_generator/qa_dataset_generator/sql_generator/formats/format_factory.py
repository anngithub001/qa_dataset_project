"""
Format Factory

Factory to create format converters.
"""

from typing import Dict
from .conversation_format import ConversationFormat
from .question_answer_format import QuestionAnswerFormat
from .alpaca_format import AlpacaFormat
from .sharegpt_format import ShareGPTFormat
from .oasst_format import OASSTFormat


class FormatFactory:
    """Factory for creating format converters"""
    
    _formats = {
        'conversation': ConversationFormat,
        'question_answer': QuestionAnswerFormat,
        'alpaca': AlpacaFormat,
        'sharegpt': ShareGPTFormat,
        'oasst': OASSTFormat
    }
    
    @classmethod
    def create(cls, format_name: str):
        """
        Create a format converter
        
        Args:
            format_name: Name of the format ('conversation', 'question_answer', etc.)
            
        Returns:
            Format converter instance
            
        Raises:
            ValueError: If format is not supported
        """
        format_name_lower = format_name.lower()
        
        if format_name_lower not in cls._formats:
            raise ValueError(
                f"Unsupported format: {format_name}. "
                f"Supported formats: {', '.join(cls._formats.keys())}"
            )
        
        return cls._formats[format_name_lower]()
