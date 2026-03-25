"""
Aggregative Question Generator - Generates questions that aggregate entities.
"""

from typing import List, Dict, Optional
from groq import Groq


class AggregativeQuestionGenerator:
    """Generate questions that aggregate information about entities across contexts."""
    
    def __init__(self, api_key: str, model: str = "llama-3.1-8b-instant"):
        """
        Initialize Aggregative Question Generator.
        
        Args:
            api_key: Groq API key
            model: Model to use for generation
        """
        self.client = Groq(api_key=api_key)
        self.model = model
        self.persona = "default"  # Default persona
        self.genre = "general"  # Default genre
        self.audience = "intermediate"  # Default audience
    
    def generate_entity_aggregation_question(
        self,
        entity_type: str,
        entities: List[str],
        contexts: List[Dict],
        answer_style: str = "short"
    ) -> Optional[Dict]:
        """
        Generate question that aggregates entities of a specific type.
        
        Example: Entities: ["Solomon", "Ezekiel", "Daniel"], Type: "PERSON"
        → Question: "Who are the three kings mentioned?" 
        → Answer: "Solomon, Ezekiel, and Daniel" (or detailed answer)
        
        Args:
            entity_type: Type of entities (PERSON, ORG, GPE, etc.)
            entities: List of entity names
            contexts: List of contexts where entities appear
            answer_style: "short", "long", "list", or "paragraph"
            
        Returns:
            Dictionary with question, answer, and metadata, or None if generation fails
        """
        if not entities or len(entities) < 2:
            return None
        
        # Get relevant context snippets
        entity_mentions = []
        for entity in entities:
            for ctx in contexts:
                context_text = ctx.get("context", "")
                if entity.lower() in context_text.lower():
                    entity_mentions.append(f"{entity} is mentioned: {context_text[:200]}...")
                    break
        
        combined_context = "\n\n".join(entity_mentions[:5])  # Limit to 5 mentions
        
        # Answer style instructions (strengthened)
        style_instructions = {
            "short": "CRITICAL: Provide a VERY BRIEF answer (maximum 50 words, 1-2 short sentences). Just the names or key points. Do NOT provide detailed explanations. Keep it short and direct.",
            "long": "Provide a detailed answer with explanations about each entity.",
            "list": "CRITICAL: Provide the answer as a list format (e.g., 'Solomon, Ezekiel, Daniel'). Use commas to separate items.",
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
        
        prompt = f"""Given the following information about {entity_type} entities mentioned across different parts of a document, generate a question that asks about all of these entities together, and provide the answer.

Entities: {', '.join(entities)}

Context information:
{combined_context}

{persona_instruction}

{genre_instruction}

{audience_instruction}

Generate a question that asks about all these {entity_type} entities together (e.g., "Who are the X mentioned?", "What are the Y?", "List the Z"). 

IMPORTANT: {style_instruction} Follow the answer style requirement strictly.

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
                # Post-process answer based on style
                if answer_style == "short":
                    answer = self._make_answer_short(answer, entities)
                elif answer_style == "list":
                    answer = self._make_answer_list(answer, entities)
                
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
                    "type": "aggregative",
                    "entity_type": entity_type,
                    "entities": entities,
                    "context_ids": [ctx.get("id") for ctx in contexts],
                    "answer_style": answer_style
                }
        except Exception as e:
            print(f"[!] Error generating aggregative question: {e}")
        
        return None
    
    def _make_answer_short(self, answer: str, entities: List[str]) -> str:
        """
        Post-process answer to make it short for 'short' answer style.
        Ensures answer is complete and preserves meaning while enforcing word/character limits.
        
        Args:
            answer: Generated answer
            entities: List of entities that should be in the answer
            
        Returns:
            Shortened but complete answer (max 50-75 words, preserves core meaning)
        """
        if not answer:
            return answer
        
        # Word count limit for short answers
        MAX_WORDS = 50
        MAX_CHARACTERS = 300
        
        # For aggregative questions, try to extract just entity names first
        found_entities = []
        answer_lower = answer.lower()
        for entity in entities:
            if entity.lower() in answer_lower:
                found_entities.append(entity)
        
        # If we found entities and answer is long, return just entity list (preserves meaning)
        if found_entities and len(answer) > 150:
            entity_list = ", ".join(found_entities)
            # Check if entity list is within limits
            if len(entity_list.split()) <= MAX_WORDS:
                return entity_list
        
        # Count words
        words = answer.split()
        word_count = len(words)
        
        # If already short enough, return as-is
        if word_count <= MAX_WORDS and len(answer) <= MAX_CHARACTERS:
            return answer
        
        # Split into complete sentences
        import re
        sentences = re.split(r'[.!?]+\s+', answer)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if not sentences:
            return answer
        
        # Strategy 1: If first sentence is within limit, use it
        first_sentence = sentences[0]
        first_words = len(first_sentence.split())
        if first_words <= MAX_WORDS and len(first_sentence) <= MAX_CHARACTERS:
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
                break
        
        # If we have a short answer, ensure proper punctuation
        if short_answer:
            if not short_answer[-1] in '.!?':
                short_answer += "."
            return short_answer
        
        # Strategy 3: Intelligently truncate first sentence at natural break points
        first_sentence = sentences[0]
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
            if truncated and not truncated[-1] in '.!?':
                truncated += "."
            return truncated
        
        # Fallback: return first sentence as-is
        if not first_sentence[-1] in '.!?':
            return first_sentence + "."
        return first_sentence
    
    def _make_answer_list(self, answer: str, entities: List[str]) -> str:
        """
        Post-process answer to make it a list format.
        
        Args:
            answer: Generated answer
            entities: List of entities that should be in the answer
            
        Returns:
            List-formatted answer
        """
        # Try to extract entity names from answer
        found_entities = []
        answer_lower = answer.lower()
        for entity in entities:
            if entity.lower() in answer_lower:
                found_entities.append(entity)
        
        # If we found entities, return as comma-separated list
        if found_entities:
            return ", ".join(found_entities)
        
        # Otherwise, try to extract list items from answer
        # Look for patterns like "X, Y, and Z" or "X, Y, Z"
        import re
        # Pattern: word, word, and word OR word, word, word
        list_pattern = r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)(?:\s*,\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?))*(?:\s+and\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?))?'
        matches = re.findall(list_pattern, answer)
        if matches:
            items = []
            for match in matches:
                items.extend([m for m in match if m])
            if items:
                return ", ".join(items[:10])  # Limit to 10 items
        
        return answer
    
    def generate_list_question(
        self,
        entities: List[str],
        entity_type: str,
        contexts: List[Dict],
        answer_style: str = "list"
    ) -> Optional[Dict]:
        """
        Generate a list-style question (e.g., "List all the X mentioned").
        
        Args:
            entities: List of entity names
            entity_type: Type of entities
            contexts: List of contexts
            answer_style: Answer format preference
            
        Returns:
            Dictionary with question, answer, and metadata, or None if generation fails
        """
        if not entities:
            return None
        
        # Create question directly
        entity_type_lower = entity_type.lower()
        if entity_type == "PERSON":
            question = f"Who are all the {entity_type_lower}s mentioned in the document?"
        elif entity_type == "ORG":
            question = f"What are all the {entity_type_lower}anizations mentioned?"
        else:
            question = f"What are all the {entity_type_lower}s mentioned in the document?"
        
        # Generate answer based on style
        if answer_style == "list":
            answer = ", ".join(entities)
        elif answer_style == "short":
            answer = ", ".join(entities)
        elif answer_style == "long":
            answer = f"The {entity_type_lower}s mentioned are: {', '.join(entities)}. " + \
                    "Each appears in different contexts throughout the document."
        else:  # paragraph
            answer = f"The document mentions several {entity_type_lower}s: {', '.join(entities)}. " + \
                    "These entities appear across different sections of the document, " + \
                    "each contributing to the overall narrative or information."
        
        return {
            "question": question,
            "answer": answer,
            "type": "aggregative",
            "entity_type": entity_type,
            "entities": entities,
            "context_ids": [ctx.get("id") for ctx in contexts],
            "answer_style": answer_style
        }
