"""
Bonito Framework - QA Only
Simplified version focusing on extractive question answering.
Uses Bonito methodology for generating QA instruction-response pairs.
"""

import json
import os
from transformers import pipeline
import tiktoken

# ======================
# CONFIG
# ======================
CONTEXT_FILE = "output/contexts/contexts.json"
OUTPUT_DIR = "output/bonito_dataset"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "bonito_qa_pairs.json")

# Model configuration - Try multiple Bonito model variants
BONITO_MODELS = [
    "BatsResearch/bonito",           # Official Bonito model
    "alexandreteles/bonito-v1-awq",  # Quantized version (faster)
    # "BatsResearch/bonito-v1",      # REMOVED: Too slow, takes too long to download/load
    # "mistralai/Mistral-7B-Instruct-v0.2",  # REMOVED: Very large, slow on CPU
]
FALLBACK_MODEL = "google/flan-t5-base"  # Fallback if no Bonito model available
MAX_NEW_TOKENS = 256  # Increased to allow longer, more complete answers
DEVICE = -1  # CPU: -1, GPU: 0
MAX_CONTEXT_TOKENS = 400  # Max tokens for context (models have ~512 limit, leave room for prompt)

# 🔥 QA GENERATION CONFIGURATION
QA_PAIRS_PER_CONTEXT = 1  # Number of QA pairs to generate per context (1 = current behavior, 2-3 = more pairs)
USE_SAMPLING_FOR_MULTIPLE = True  # Use sampling (temperature) when generating multiple pairs to avoid repetition
TEMPERATURE = 0.7  # Temperature for sampling (higher = more diverse, lower = more deterministic)

# ======================
# LOAD MODEL
# ======================
def load_model():
    """Load Bonito model with multiple fallback options."""
    print(f"[*] Attempting to load Bonito model...")
    
    # Try each Bonito model variant
    for model_name in BONITO_MODELS:
        try:
            print(f"[*] Trying: {model_name}")
            generator = pipeline(
                "text2text-generation",
                model=model_name,
                tokenizer=model_name,
                device=DEVICE,
                model_kwargs={"trust_remote_code": True} if "mistral" in model_name.lower() else {}
            )
            print(f"[✓] Successfully loaded Bonito model: {model_name}")
            return generator, model_name  # Return both generator and model name
        except Exception as e:
            print(f"[!] Could not load {model_name}: {str(e)[:100]}")
            continue
    
    # If all Bonito models fail, use fallback
    print(f"\n[!] Could not load any Bonito model")
    print(f"[*] Using fallback model: {FALLBACK_MODEL}")
    print(f"[*] Note: Fallback uses Bonito methodology but not the official Bonito model")
    
    try:
        generator = pipeline(
            "text2text-generation",
            model=FALLBACK_MODEL,
            tokenizer=FALLBACK_MODEL,
            device=DEVICE
        )
        print(f"[✓] Loaded fallback model: {FALLBACK_MODEL}")
        return generator, FALLBACK_MODEL  # Return both generator and model name
    except Exception as e:
        print(f"[✗] Failed to load fallback model: {e}")
        raise

# ======================
# BONITO QA GENERATION
# ======================
def main():
    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Load contexts
    print("[*] Loading contexts...")
    with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
        contexts = json.load(f)
    
    print(f"[✓] Loaded {len(contexts)} contexts")
    
    # Load model
    generator, model_used = load_model()
    print(f"\n[ℹ] Using model: {model_used}")
    
    # Generate QA pairs using Bonito methodology
    print("\n[*] Generating QA instruction-response pairs...")
    print("="*60)
    
    qa_pairs = []
    
    # Initialize tokenizer for context length checking
    tokenizer = tiktoken.get_encoding("cl100k_base")
    
    for i, item in enumerate(contexts, 1):
        try:
            context = item["context"]
            
            # Truncate context if too long (to avoid token limit errors)
            context_tokens = tokenizer.encode(context)
            if len(context_tokens) > MAX_CONTEXT_TOKENS:
                # Truncate to max tokens
                truncated_tokens = context_tokens[:MAX_CONTEXT_TOKENS]
                context = tokenizer.decode(truncated_tokens)
                if i <= 3:
                    print(f"[DEBUG] Context {i} truncated from {len(context_tokens)} to {MAX_CONTEXT_TOKENS} tokens")
            
            context_pairs = []  # Store pairs for this context
            
            # Debug: Show progress for first few contexts
            if i <= 3:
                print(f"[DEBUG] Processing context {i}: {context[:100]}...")
            
            # Generate multiple QA pairs per context (if configured)
            for pair_num in range(QA_PAIRS_PER_CONTEXT):
                # Bonito-style instruction generation template
                # Add variation prompt for multiple pairs
                variation_prompt = ""
                if QA_PAIRS_PER_CONTEXT > 1 and pair_num > 0:
                    variation_prompt = "Generate a DIFFERENT question from a different aspect of the text. "
                
                instruction_prompt = (
                    "Text: {context}\nTask: extractive question answering\n\n"
                    "Given the following text, {variation}generate a question that can be answered "
                    "by extracting information directly from the text. The answer should "
                    "be a specific fact or detail mentioned in the text.\n\n"
                    "Text:\n{context}\n\n"
                    "Question:"
                ).format(context=context, variation=variation_prompt)
                
                try:
                    # Generate instruction (question) with optional sampling
                    gen_kwargs = {
                        "max_new_tokens": MAX_NEW_TOKENS,
                        "do_sample": USE_SAMPLING_FOR_MULTIPLE and QA_PAIRS_PER_CONTEXT > 1 and pair_num > 0
                    }
                    if gen_kwargs["do_sample"]:
                        gen_kwargs["temperature"] = TEMPERATURE
                        gen_kwargs["top_p"] = 0.9
                    
                    instruction = generator(
                        instruction_prompt,
                        **gen_kwargs
                    )[0]["generated_text"].strip()
                    
                    # Validate
                    if len(instruction) < 10 or "?" not in instruction:
                        if i <= 5:  # Debug first few
                            print(f"[DEBUG] Context {i}: Skipped instruction (len={len(instruction)}, has_?={'?' in instruction}): '{instruction[:80]}'")
                        continue
                    
                    # Check for duplicate questions in this context
                    if any(existing["instruction"].lower() == instruction.lower() for existing in context_pairs):
                        continue  # Skip duplicate question
                    
                    # Bonito-style response generation template (IMPROVED)
                    # Detect question type for better answer extraction
                    question_lower = instruction.lower()
                    question_type_hint = ""
                    
                    if "example" in question_lower or "instance" in question_lower or "case" in question_lower:
                        question_type_hint = "The question asks for an EXAMPLE or specific instance. Extract a concrete example, case study, or specific instance mentioned in the text, NOT a general definition or explanation. "
                    elif "what is" in question_lower or "what are" in question_lower:
                        if "definition" in question_lower or "meaning" in question_lower:
                            question_type_hint = "The question asks for a DEFINITION. Extract the definition or explanation. "
                        else:
                            question_type_hint = "The question asks 'what is/are'. Extract the specific information that directly answers this. "
                    elif "how" in question_lower:
                        question_type_hint = "The question asks HOW something works or happens. Extract the process, method, or mechanism. "
                    elif "why" in question_lower:
                        question_type_hint = "The question asks WHY. Extract the reason, cause, or explanation. "
                    
                    # Detect if question asks for a list/multiple items
                    list_indicators = ["three", "two", "four", "five", "multiple", "several", "list", "components", "factors", "elements", "items"]
                    is_list_question = any(indicator in instruction.lower() for indicator in list_indicators)
                    list_hint = ""
                    if is_list_question:
                        # Extract the number from question if present
                        import re
                        number_match = re.search(r'\b(three|two|four|five|six|seven|eight|nine|ten)\b', instruction.lower())
                        number_text = ""
                        if number_match:
                            number_text = f" The question specifically asks for {number_match.group(1)} items - make sure you extract ALL {number_match.group(1)} items. "
                        list_hint = f"CRITICAL: The question asks for multiple items/components.{number_text}Extract ALL items mentioned in the text, not just some. Include the complete list with every single item. Do not stop early - extract the full answer. "
                    
                    response_prompt = (
                        "Answer the following question using ONLY information from the given text. "
                        "Extract the answer directly from the text. "
                        "{question_type_hint}"
                        "{list_hint}"
                        "The answer should be a complete phrase or sentence that directly answers the question. "
                        "If the question asks for multiple items, include ALL items, not just some. "
                        "Do NOT extract topic names, titles, or section headers. "
                        "Extract the actual information that answers the question completely.\n\n"
                        "Text:\n{context}\n\n"
                        "Question:\n{instruction}\n\n"
                        "Answer:"
                    ).format(question_type_hint=question_type_hint, list_hint=list_hint, context=context, instruction=instruction)
                    
                    # Detect if question asks for a list/multiple items
                    list_indicators = ["three", "two", "four", "five", "multiple", "several", "list", "components", "factors", "elements", "items"]
                    is_list_question = any(indicator in instruction.lower() for indicator in list_indicators)
                    
                    # Generate response (answer)
                    # Use more tokens for list-type questions to ensure complete extraction
                    response_tokens = MAX_NEW_TOKENS * 2 if is_list_question else MAX_NEW_TOKENS
                    response = generator(
                        response_prompt,
                        max_new_tokens=response_tokens,
                        do_sample=False
                    )[0]["generated_text"].strip()
                    
                    # Enhanced validation
                    if len(response) < 3:
                        if i <= 5:  # Debug first few
                            print(f"[DEBUG] Context {i}: Skipped response (too short, len={len(response)}): '{response}'")
                        continue
                    
                    # 🔥 FIX: Validate answer quality
                    # Check if answer is too short (likely wrong extraction)
                    if len(response.split()) < 2 and len(response) < 10:
                        # Single word answers might be topic names - skip if question asks for more
                        question_lower = instruction.lower()
                        if any(word in question_lower for word in ["when", "how", "why", "what", "where", "which"]):
                            # Question asks for explanation, but got single word - likely wrong
                            continue
                    
                    # Check if answer is just a topic/title (starts with number or is too short)
                    if response.strip().startswith(("1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.", "0.")):
                        continue
                    
                    # 🔥 FIX: Validate list-type questions have complete answers
                    if is_list_question:
                        import re
                        # Count items in answer (rough estimate: count commas + "and" + "or")
                        answer_lower = response.lower()
                        item_count = answer_lower.count(",") + answer_lower.count(" and ") + answer_lower.count(" or ") + 1
                        
                        # Check if question mentions a specific number
                        number_match = re.search(r'\b(three|two|four|five|six|seven|eight|nine|ten)\b', instruction.lower())
                        if number_match:
                            number_word = number_match.group(1)
                            number_map = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
                            expected_count = number_map.get(number_word, 0)
                            
                            # If answer has significantly fewer items than expected, it's likely incomplete
                            if item_count < expected_count - 1:  # Allow some flexibility
                                if i <= 5:  # Debug
                                    print(f"[DEBUG] Context {i}: Answer seems incomplete (expected ~{expected_count} items, got ~{item_count}): '{response[:100]}'")
                                # Try to find the complete answer in context
                                context_lower = context.lower()
                                # Look for the phrase that contains all items
                                if number_word in context_lower:
                                    # Context mentions the number - answer might be incomplete
                                    # Don't skip, but note it might need regeneration
                                    pass
                    
                    # Check if answer matches question type
                    question_lower = instruction.lower()
                    answer_lower = response.lower()
                    
                    # If question asks "when" but answer doesn't contain time/condition words
                    if "when" in question_lower:
                        time_words = ["when", "after", "before", "during", "while", "once", "if", "can"]
                        if not any(word in answer_lower for word in time_words):
                            # Answer doesn't seem to answer "when" - might be wrong
                            if len(answer_lower.split()) < 3:  # Too short to be a proper answer
                                continue
                    
                    # 🔥 FIX: Validate answer matches question type (example vs definition)
                    # TEMPORARILY RELAXED - Only filter if very obvious mismatch
                    if "example" in question_lower or "instance" in question_lower or "case" in question_lower:
                        # Question asks for example - check if answer is actually an example
                        # Examples usually contain: "such as", "for example", "like", "in", specific instances
                        example_indicators = ["such as", "for example", "e.g.", "including", "like", "in sectors", "in areas", "in fields", "healthcare", "sectors"]
                        answer_has_example = any(indicator in answer_lower for indicator in example_indicators)
                        
                        # Only filter if answer is clearly wrong (definition-like AND context has examples)
                        if not answer_has_example:
                            context_lower = context.lower()
                            # Only skip if context clearly has examples but answer doesn't
                            if ("such as" in context_lower or "for example" in context_lower) and len(answer_lower.split()) > 10:
                                # Very strict check - only skip if answer is clearly a definition (>10 words) and context has examples
                                definition_words = ["enhances", "allows", "enables", "improves"]
                                if any(word in answer_lower for word in definition_words):
                                    # Context has example but answer doesn't - skip this pair
                                    if i <= 3:  # Debug
                                        print(f"[DEBUG] Skipped: Question asks for example but got definition-like answer")
                                    continue
                    
                    # Create Bonito-style pair
                    pair = {
                        "id": f"{item['id']}_{pair_num}" if QA_PAIRS_PER_CONTEXT > 1 else item["id"],
                        "source_pdf": item.get("source_pdf"),
                        "input": context,  # Bonito format
                        "instruction": instruction,
                        "response": response,
                        "task_type": "extractive_qa"
                    }
                    
                    context_pairs.append(pair)
                
                except Exception as e:
                    if i <= 5:  # Debug first few
                        print(f"[DEBUG] Context {i}: Exception in pair generation: {type(e).__name__}: {e}")
                        import traceback
                        traceback.print_exc()
                    continue  # Skip this pair, try next
            
            # Add all pairs from this context
            qa_pairs.extend(context_pairs)
            
            if i % 10 == 0:
                print(f"[✓] Generated {len(qa_pairs)} pairs from {i}/{len(contexts)} contexts")
        
        except Exception as e:
            print(f"[!] Skipped context {i}: {e}")
            continue
    
    # Save results with metadata
    print("\n[*] Saving results...")
    output_data = {
        "metadata": {
            "model_used": model_used,
            "is_bonito_model": model_used not in [FALLBACK_MODEL],
            "total_pairs": len(qa_pairs),
            "task_type": "extractive_qa"
        },
        "data": qa_pairs
    }
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print("\n" + "="*60)
    print("BONITO QA GENERATION COMPLETE")
    print("="*60)
    print(f"[✓] Model used: {model_used}")
    print(f"[✓] Is Bonito model: {model_used not in [FALLBACK_MODEL]}")
    print(f"[✓] Generated {len(qa_pairs)} instruction-response pairs")
    print(f"[✓] Saved to: {OUTPUT_FILE}")
    print(f"[✓] Format: Bonito instruction-tuning ready")
    print("="*60)

if __name__ == "__main__":
    main()
