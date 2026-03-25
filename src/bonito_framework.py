"""
Bonito Framework Integration
Uses the official Bonito model for conditional task generation.
Generates instruction-tuning datasets from unannotated text following Bonito methodology.
"""

import json
import os
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM, pipeline
import torch

# ======================
# CONFIG
# ======================
CONTEXT_FILE = "output/contexts/contexts.json"
OUTPUT_DIR = "output/bonito_dataset"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "bonito_instruction_pairs.json")

# Bonito model configuration - Try multiple Bonito model variants
BONITO_MODELS = [
    "BatsResearch/bonito",           # Official Bonito model
    "alexandreteles/bonito-v1-awq",  # Quantized version (faster)
    # "BatsResearch/bonito-v1",      # REMOVED: Too slow, takes too long to download/load
    # "mistralai/Mistral-7B-Instruct-v0.2",  # REMOVED: Very large, slow on CPU
]
FALLBACK_MODEL = "google/flan-t5-base"  # Fallback if no Bonito model available
MAX_NEW_TOKENS = 256  # Increased to allow longer, more complete answers
DEVICE = -1  # CPU: -1, GPU: 0

# Task types supported by Bonito
TASK_TYPES = {
    "exqa": "extractive question answering",
    "ynqa": "yes-no question answering",
    "nli": "natural language inference"
}

# ======================
# BONITO META-TEMPLATES
# ======================
def get_bonito_template(task_type, context):
    """
    Generate Bonito-style meta-templates for conditional task generation.
    These templates follow Bonito's training methodology.
    """
    templates = {
        "exqa": {
            "input": f"Text: {context}\nTask: extractive question answering",
            "instruction_template": (
                "Given the following text, generate a question that can be answered "
                "by extracting information directly from the text. The answer should "
                "be a specific fact or detail mentioned in the text.\n\n"
                f"Text:\n{context}\n\n"
                "Question:"
            ),
            "response_template": (
                "Answer the following question using ONLY information from the given text. "
                "Extract the answer directly from the text. "
                "IMPORTANT: If the question asks for an EXAMPLE, extract a concrete example or specific instance, NOT a general definition. "
                "If the question asks 'what is/are', extract the specific information. "
                "If the question asks HOW, extract the process or method. "
                "If the question asks WHY, extract the reason or cause. "
                "The answer should be a complete phrase or sentence that directly answers the question. "
                "Do NOT extract topic names, titles, or section headers. "
                "Extract the actual information that answers the question.\n\n"
                f"Text:\n{context}\n\n"
                f"Question:\n{{instruction}}\n\n"
                "Answer:"
            )
        },
        "ynqa": {
            "input": f"Text: {context}\nTask: yes-no question answering",
            "instruction_template": (
                "Given the following text, generate a yes-no question that can be "
                "answered with 'yes' or 'no' based on the information in the text.\n\n"
                f"Text:\n{context}\n\n"
                "Question:"
            ),
            "response_template": (
                "Answer the following yes-no question using ONLY the given text. "
                "Respond with 'yes' or 'no'.\n\n"
                f"Text:\n{context}\n\n"
                f"Question:\n{{instruction}}\n\n"
                "Answer:"
            )
        },
        "nli": {
            "input": f"Text: {context}\nTask: natural language inference",
            "instruction_template": (
                "Given the following text, generate a hypothesis statement and determine "
                "if it can be inferred from the text (entailment, contradiction, or neutral).\n\n"
                f"Text:\n{context}\n\n"
                "Hypothesis:"
            ),
            "response_template": (
                "Determine if the hypothesis can be inferred from the text. "
                "Respond with 'entailment', 'contradiction', or 'neutral'.\n\n"
                f"Text:\n{context}\n\n"
                f"Hypothesis:\n{{instruction}}\n\n"
                "Answer:"
            )
        }
    }
    return templates.get(task_type, templates["exqa"])

# ======================
# LOAD BONITO MODEL
# ======================
def load_bonito_model():
    """
    Load Bonito model. Tries multiple Bonito variants, falls back if none available.
    """
    print(f"[*] Attempting to load Bonito model...")
    
    # Try each Bonito model variant
    for model_name in BONITO_MODELS:
        try:
            print(f"[*] Trying: {model_name}")
            
            # Try loading as Seq2Seq first (for T5-based models)
            try:
                tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
                model = AutoModelForSeq2SeqLM.from_pretrained(model_name, trust_remote_code=True)
            except:
                # If Seq2Seq fails, try AutoModel (for Mistral-based models)
                from transformers import AutoModelForCausalLM
                tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
                model = AutoModelForCausalLM.from_pretrained(model_name, trust_remote_code=True)
            
            if DEVICE >= 0 and torch.cuda.is_available():
                model = model.to(f"cuda:{DEVICE}")
            
            generator = pipeline(
                "text2text-generation",
                model=model,
                tokenizer=tokenizer,
                device=DEVICE
            )
            
            print(f"[✓] Successfully loaded Bonito model: {model_name}")
            return generator
            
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
        return generator
    except Exception as e:
        print(f"[✗] Failed to load fallback model: {e}")
        raise

# ======================
# BONITO TASK GENERATION
# ======================
def generate_bonito_task(context, task_type, generator):
    """
    Generate instruction-response pair using Bonito methodology.
    
    Args:
        context: Input text context
        task_type: Type of task (exqa, ynqa, nli)
        generator: Bonito model pipeline
    
    Returns:
        Dictionary with instruction and response, or None if generation fails
    """
    template = get_bonito_template(task_type, context)
    
    try:
        # Step 1: Generate instruction using Bonito meta-template
        instruction_result = generator(
            template["instruction_template"],
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False,
            num_return_sequences=1
        )[0]["generated_text"].strip()
        
        # Validate instruction
        if len(instruction_result) < 10:
            return None
        
        if task_type == "exqa" and "?" not in instruction_result:
            return None
        
        # Step 2: Generate response using Bonito template
        response_template = template["response_template"].format(instruction=instruction_result)
        response_result = generator(
            response_template,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False,
            num_return_sequences=1
        )[0]["generated_text"].strip()
        
        # Enhanced validation
        if len(response_result) < 3:
            return None
        
        # 🔥 FIX: Validate answer quality
        # Check if answer is too short (likely wrong extraction)
        if len(response_result.split()) < 2 and len(response_result) < 10:
            # Single word answers might be topic names - skip if question asks for more
            question_lower = instruction_result.lower()
            if any(word in question_lower for word in ["when", "how", "why", "what", "where", "which"]):
                # Question asks for explanation, but got single word - likely wrong
                return None
        
        # Check if answer is just a topic/title (starts with number)
        if response_result.strip().startswith(("1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.", "0.")):
            return None
        
        # Check if answer matches question type (for "when" questions)
        question_lower = instruction_result.lower()
        answer_lower = response_result.lower()
        if "when" in question_lower:
            time_words = ["when", "after", "before", "during", "while", "once", "if", "can"]
            if not any(word in answer_lower for word in time_words):
                if len(answer_lower.split()) < 3:  # Too short to be a proper answer
                    return None
        
        # 🔥 FIX: Validate answer matches question type (example vs definition)
        if "example" in question_lower or "instance" in question_lower or "case" in question_lower:
            # Question asks for example - check if answer is actually an example
            example_indicators = ["such as", "for example", "e.g.", "including", "like", "in sectors", "in areas", "in fields"]
            answer_has_example = any(indicator in answer_lower for indicator in example_indicators)
            
            if not answer_has_example:
                # Check if answer is too general (definition-like)
                definition_words = ["is", "are", "means", "refers to", "enhances", "allows", "enables"]
                if any(word in answer_lower for word in definition_words) and len(answer_lower.split()) > 8:
                    # Answer looks like a definition, not an example - likely wrong
                    context_lower = context.lower()
                    if "such as" in context_lower or "for example" in context_lower:
                        # Context has example but answer doesn't - skip this pair
                        return None
        
        return {
            "instruction": instruction_result,
            "response": response_result
        }
        
    except Exception as e:
        print(f"[!] Generation error: {e}")
        return None

# ======================
# MAIN PIPELINE
# ======================
def main():
    # Create output directory
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Load contexts
    print("[*] Loading contexts...")
    with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
        contexts = json.load(f)
    
    print(f"[✓] Loaded {len(contexts)} contexts")
    
    # Load Bonito model
    print("\n[*] Loading Bonito model...")
    generator = load_bonito_model()
    
    # Generate instruction-response pairs
    print("\n[*] Generating instruction-response pairs using Bonito framework...")
    print("="*60)
    
    all_pairs = []
    
    # Generate for each task type
    for task_type, task_name in TASK_TYPES.items():
        print(f"\n[→] Generating {task_name.upper()} tasks...")
        task_pairs = []
        
        for i, item in enumerate(contexts, 1):
            context = item["context"]
            
            # Generate using Bonito
            result = generate_bonito_task(context, task_type, generator)
            
            if result:
                pair = {
                    "id": f"{item['id']}_{task_type}",
                    "source_pdf": item.get("source_pdf"),
                    "task_type": task_type,
                    "task_name": task_name,
                    "input": context,  # Bonito format: input = unannotated text
                    "instruction": result["instruction"],
                    "response": result["response"],
                    "metadata": {
                        "original_context_id": item["id"],
                        "task_category": task_type
                    }
                }
                
                task_pairs.append(pair)
                all_pairs.append(pair)
            
            if i % 10 == 0:
                print(f"  [✓] Processed {i}/{len(contexts)} contexts ({len(task_pairs)} pairs generated)")
        
        print(f"  [✓] Completed {task_name}: {len(task_pairs)} pairs")
    
    # Save results
    print("\n[*] Saving results...")
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(all_pairs, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print("\n" + "="*60)
    print("BONITO FRAMEWORK GENERATION COMPLETE")
    print("="*60)
    print(f"[✓] Total instruction-response pairs: {len(all_pairs)}")
    print(f"[✓] Task breakdown:")
    for task_type in TASK_TYPES.keys():
        count = sum(1 for p in all_pairs if p["task_type"] == task_type)
        print(f"   - {TASK_TYPES[task_type]}: {count} pairs")
    print(f"[✓] Saved to: {OUTPUT_FILE}")
    print(f"[✓] Format: Bonito instruction-tuning ready")
    print("="*60)

if __name__ == "__main__":
    main()
