"""
Cross-Context Question Generator - Generates questions requiring multiple contexts.
"""

from typing import List, Dict, Optional, Tuple
from groq import Groq


class CrossContextQuestionGenerator:
    """Generate questions that require information from multiple contexts."""
    
    def __init__(self, api_key: str, model: str = "llama-3.1-8b-instant"):
        """
        Initialize Cross-Context Question Generator.
        
        Args:
            api_key: Groq API key
            model: Model to use for generation
        """
        self.client = Groq(api_key=api_key)
        self.model = model
        self.persona = "default"  # Default persona
        self.genre = "general"  # Default genre
        self.audience = "intermediate"  # Default audience
    
    def generate_inferential_question(
        self, 
        context_chain: List[Dict],
        relationship: Optional[str] = None,
        answer_style: str = "short"
    ) -> Optional[Dict]:
        """
        Generate inferential question from a chain of related contexts.
        
        Example: Context 1: "x is y", Context 2: "y is z"
        → Question: "What is x?" → Answer: "z"
        
        Args:
            context_chain: List of related contexts
            relationship: Optional relationship description
            answer_style: Answer style - "short", "long", "list", or "paragraph"
            
        Returns:
            Dictionary with question, answer, and metadata, or None if generation fails
        """
        if len(context_chain) < 2:
            return None
        
        # Combine contexts
        combined_context = "\n\n".join([
            f"Context {i+1}: {ctx.get('context', '')}"
            for i, ctx in enumerate(context_chain)
        ])
        
        # Answer style instructions
        style_instructions = {
            "short": "Provide a VERY BRIEF answer (maximum 50 words, 1-2 short sentences). Be concise and direct. Include only the essential information without explanations or context.",
            "long": "Provide a detailed answer with explanations and context.",
            "list": "Provide the answer as a list format if applicable.",
            "paragraph": "Provide a full paragraph explanation."
        }
        style_instruction = style_instructions.get(answer_style, style_instructions["short"])
        
        # Persona instructions
        persona_instructions = {
            "default": "",
            "teacher": "Write as a TEACHER: Use clear, explanatory language. Make questions educational and answers informative with context. Help the reader understand concepts thoroughly.",
            "student": "Write as a STUDENT: Use simpler, learning-focused language. Ask questions that show you're trying to understand. Answers should be clear and easy to grasp.",
            "examiner": "Write as an EXAMINER: Create challenging, assessment-style questions that test understanding. Answers should be precise and demonstrate knowledge.",
            "researcher": "Write as a RESEARCHER: Use analytical, detailed language. Ask in-depth questions that explore nuances. Answers should be comprehensive and well-reasoned."
        }
        persona_instruction = persona_instructions.get(self.persona, "")
        
        # Genre instructions
        genre_instructions = {
            "academic": "Write in ACADEMIC style: Use formal, scholarly language. Include theoretical foundations, research-oriented terminology, and formal structure. Suitable for research papers and academic publications.",
            "technical": "Write in TECHNICAL style: Use industry-specific terminology and professional language. Focus on practical applications, implementation details, and technical accuracy. Suitable for technical documentation and professional contexts.",
            "general": "Write in GENERAL style: Use accessible, everyday language that is clear to a broad audience. Avoid excessive jargon and explain technical terms when necessary. Suitable for general readers and educational materials."
        }
        genre_instruction = genre_instructions.get(self.genre, genre_instructions["general"])
        
        # Audience instructions
        audience_instructions = {
            "beginner": "Target BEGINNER audience: Use simple, basic language. Explain fundamental concepts clearly. Avoid advanced terminology or assume prior knowledge. Questions should test basic understanding.",
            "intermediate": "Target INTERMEDIATE audience: Use moderate complexity language. Include some technical terms with context. Questions should test understanding of concepts and their applications.",
            "advanced": "Target ADVANCED audience: Use complex language and technical terminology. Assume familiarity with domain concepts. Questions should test deep understanding and analytical thinking.",
            "expert": "Target EXPERT audience: Use advanced terminology and assume extensive domain knowledge. Questions should test expert-level understanding, critical analysis, and synthesis of complex ideas."
        }
        audience_instruction = audience_instructions.get(self.audience, audience_instructions["intermediate"])
        
        prompt = f"""Given the following related contexts, generate a question that requires understanding information from multiple contexts together, and provide the answer.

{combined_context}

{persona_instruction}

{genre_instruction}

{audience_instruction}

Generate a question that requires combining information from these contexts. The question should not be answerable from just one context alone - it must require information from multiple contexts.

IMPORTANT: {style_instruction} Keep your answer focused and direct.

Format your response EXACTLY as follows:
Question: [your question here]
Answer: [your answer here]

Question:"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.9,
                max_tokens=800  # Increased to ensure complete answers
            )
            
            result_text = response.choices[0].message.content.strip()
            
            # Parse question and answer
            question = None
            answer = None
            
            if "Question:" in result_text:
                parts = result_text.split("Question:", 1)[1]
                if "Answer:" in parts:
                    question = parts.split("Answer:")[0].strip()
                    answer = parts.split("Answer:")[1].strip()
                else:
                    question = parts.strip()
            
            if question and answer and len(question) > 10 and "?" in question:
                # Post-process answer based on style (only if short, don't truncate long answers)
                if answer_style == "short":
                    answer = self._make_answer_short(answer)
                
                # Combine contexts for context field
                combined_context_text = "\n\n".join([
                    ctx.get('context', '') for ctx in context_chain
                ])
                
                # Get source_pdf from first context (all should be from same PDF)
                source_pdf = context_chain[0].get('source_pdf', '') if context_chain else ''
                
                return {
                    "question": question,
                    "answer": answer,
                    "context": combined_context_text,
                    "source_pdf": source_pdf,
                    "type": "inferential",
                    "context_ids": [ctx.get("id") for ctx in context_chain],
                    "relationship": relationship,
                    "answer_style": answer_style
                }
        except Exception as e:
            print(f"[!] Error generating inferential question: {e}")
        
        return None
    
    def generate_comparative_question(
        self,
        contexts: List[Dict],
        entity: Optional[str] = None,
        answer_style: str = "short"
    ) -> Optional[Dict]:
        """
        Generate comparative question comparing information across contexts.
        
        Args:
            contexts: List of contexts to compare
            entity: Optional entity to focus comparison on
            answer_style: Answer style - "short", "long", "list", or "paragraph"
            
        Returns:
            Dictionary with question, answer, and metadata, or None if generation fails
        """
        if len(contexts) < 2:
            return None
        
        combined_context = "\n\n".join([
            f"Context {i+1}: {ctx.get('context', '')}"
            for i, ctx in enumerate(contexts)
        ])
        
        # Answer style instructions
        style_instructions = {
            "short": "Provide a VERY BRIEF answer (maximum 50 words, 1-2 short sentences). Be concise and direct. Include only the key differences/similarities without explanations.",
            "long": "Provide a detailed answer with explanations and context.",
            "list": "Provide the answer as a list format if applicable.",
            "paragraph": "Provide a full paragraph explanation."
        }
        style_instruction = style_instructions.get(answer_style, style_instructions["short"])
        
        # Persona instructions
        persona_instructions = {
            "default": "",
            "teacher": "Write as a TEACHER: Use clear, explanatory language. Make questions educational and answers informative with context. Help the reader understand concepts thoroughly.",
            "student": "Write as a STUDENT: Use simpler, learning-focused language. Ask questions that show you're trying to understand. Answers should be clear and easy to grasp.",
            "examiner": "Write as an EXAMINER: Create challenging, assessment-style questions that test understanding. Answers should be precise and demonstrate knowledge.",
            "researcher": "Write as a RESEARCHER: Use analytical, detailed language. Ask in-depth questions that explore nuances. Answers should be comprehensive and well-reasoned."
        }
        persona_instruction = persona_instructions.get(self.persona, "")
        
        # Genre instructions
        genre_instructions = {
            "academic": "Write in ACADEMIC style: Use formal, scholarly language. Include theoretical foundations, research-oriented terminology, and formal structure. Suitable for research papers and academic publications.",
            "technical": "Write in TECHNICAL style: Use industry-specific terminology and professional language. Focus on practical applications, implementation details, and technical accuracy. Suitable for technical documentation and professional contexts.",
            "general": "Write in GENERAL style: Use accessible, everyday language that is clear to a broad audience. Avoid excessive jargon and explain technical terms when necessary. Suitable for general readers and educational materials."
        }
        genre_instruction = genre_instructions.get(self.genre, genre_instructions["general"])
        
        # Audience instructions
        audience_instructions = {
            "beginner": "Target BEGINNER audience: Use simple, basic language. Explain fundamental concepts clearly. Avoid advanced terminology or assume prior knowledge. Questions should test basic understanding.",
            "intermediate": "Target INTERMEDIATE audience: Use moderate complexity language. Include some technical terms with context. Questions should test understanding of concepts and their applications.",
            "advanced": "Target ADVANCED audience: Use complex language and technical terminology. Assume familiarity with domain concepts. Questions should test deep understanding and analytical thinking.",
            "expert": "Target EXPERT audience: Use advanced terminology and assume extensive domain knowledge. Questions should test expert-level understanding, critical analysis, and synthesis of complex ideas."
        }
        audience_instruction = audience_instructions.get(self.audience, audience_instructions["intermediate"])
        
        entity_prompt = f" Focus on {entity}." if entity else ""
        
        prompt = f"""Given the following contexts, generate a comparative question that asks about differences, similarities, or relationships between information in these contexts.{entity_prompt}

{combined_context}

{persona_instruction}

{genre_instruction}

{audience_instruction}

Generate a comparative question that requires understanding information from multiple contexts.

IMPORTANT: {style_instruction} Keep your answer focused and direct.

Format your response EXACTLY as follows:
Question: [your question here]
Answer: [your answer here]

Question:"""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.9,
                max_tokens=800  # Increased to ensure complete answers
            )
            
            result_text = response.choices[0].message.content.strip()
            
            question = None
            answer = None
            
            if "Question:" in result_text:
                parts = result_text.split("Question:", 1)[1]
                if "Answer:" in parts:
                    question = parts.split("Answer:")[0].strip()
                    answer = parts.split("Answer:")[1].strip()
                else:
                    question = parts.strip()
            
            if question and answer and len(question) > 10 and "?" in question:
                # Post-process answer based on style (only if short, don't truncate long answers)
                if answer_style == "short":
                    answer = self._make_answer_short(answer)
                
                # Combine contexts for context field
                combined_context_text = "\n\n".join([
                    ctx.get('context', '') for ctx in contexts
                ])
                
                # Get source_pdf from first context (all should be from same PDF)
                source_pdf = contexts[0].get('source_pdf', '') if contexts else ''
                
                return {
                    "question": question,
                    "answer": answer,
                    "context": combined_context_text,
                    "source_pdf": source_pdf,
                    "type": "comparative",
                    "context_ids": [ctx.get("id") for ctx in contexts],
                    "entity": entity,
                    "answer_style": answer_style
                }
        except Exception as e:
            print(f"[!] Error generating comparative question: {e}")
        
        return None
    
    def _make_answer_short(self, answer: str) -> str:
        """
        Post-process answer to make it short for 'short' answer style.
        Ensures answer is complete and preserves meaning while enforcing word/character limits.
        
        Args:
            answer: Generated answer
            
        Returns:
            Shortened but complete answer (max 50-75 words, preserves core meaning)
        """
        if not answer:
            return answer
        
        # Word count limit for short answers
        MAX_WORDS = 50
        MAX_CHARACTERS = 300
        
        # Count words
        words = answer.split()
        word_count = len(words)
        
        # If already short enough, return as-is
        if word_count <= MAX_WORDS and len(answer) <= MAX_CHARACTERS:
            return answer
        
        # Split into sentences (handle multiple sentence endings)
        import re
        sentences = re.split(r'[.!?]+\s+', answer)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return answer
        
        # Strategy 1: If first sentence is within limit, use it
        first_sentence = sentences[0]
        first_words = len(first_sentence.split())
        if first_words <= MAX_WORDS and len(first_sentence) <= MAX_CHARACTERS:
            # Ensure proper punctuation
            if not first_sentence[-1] in '.!?':
                return first_sentence + "."
            return first_sentence
        
        # Strategy 2: Take first 1-2 sentences that fit within word limit
        short_answer = ""
        current_words = 0
        
        for sentence in sentences:
            sentence_words = len(sentence.split())
            if current_words + sentence_words <= MAX_WORDS:
                if short_answer:
                    short_answer += ". " + sentence
                else:
                    short_answer = sentence
                current_words += sentence_words
                # Stop at 2 sentences max
                if short_answer.count('.') >= 1 and current_words >= MAX_WORDS * 0.7:
                    break
            else:
                # If adding this sentence would exceed limit, stop
                break
        
        # If we have a short answer, ensure proper punctuation
        if short_answer:
            if not short_answer[-1] in '.!?':
                short_answer += "."
            return short_answer
        
        # Strategy 3: If still too long, intelligently truncate first sentence
        # Try to find a natural break point (comma, semicolon, or clause)
        first_sentence = sentences[0]
        
        # Look for natural break points
        break_points = [',', ';', ' and ', ' or ', ' but ', ' which ', ' that ']
        for break_point in break_points:
            if break_point in first_sentence:
                parts = first_sentence.split(break_point, 1)
                if parts[0]:
                    truncated = parts[0].strip()
                    truncated_words = len(truncated.split())
                    if truncated_words <= MAX_WORDS and len(truncated) <= MAX_CHARACTERS:
                        if not truncated[-1] in '.!?':
                            truncated += "."
                        return truncated
        
        # Strategy 4: Last resort - truncate to first MAX_WORDS words
        words = first_sentence.split()
        if len(words) > MAX_WORDS:
            truncated = ' '.join(words[:MAX_WORDS])
            # Try to end at a complete word (remove partial words at end)
            if truncated and not truncated[-1] in '.!?':
                truncated += "."
            return truncated
        
        # Fallback: return first sentence as-is
        if not first_sentence[-1] in '.!?':
            return first_sentence + "."
        return first_sentence
