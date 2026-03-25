"""
Improved Bonito QA Generation with Answer Verification and Enhanced Diversity
- Multiple diverse QA pairs per context
- Answer verification using semantic similarity
- Better question diversity through prompt variations
- Quality scoring for QA pairs
"""

import json
import os
import argparse
import torch
from transformers import pipeline, AutoTokenizer
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# ======================
# CONFIG
# ======================
CONTEXT_FILE = "output/contexts/contexts.json"
OUTPUT_DIR = "output/bonito_dataset"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "bonito_qa_pairs_improved.json")

# Model configuration
BONITO_MODELS = [
    "BatsResearch/bonito",
    "alexandreteles/bonito-v1-awq",
]
FALLBACK_MODEL = "google/flan-t5-large"
MAX_NEW_TOKENS = 256
# Auto-detect GPU: use GPU (0) if available, otherwise CPU (-1)
DEVICE = 0 if torch.cuda.is_available() else -1  # CPU: -1, GPU: 0
MAX_CONTEXT_TOKENS = 300  # Increased: shorter prompts allow more context

# 🔥 QA GENERATION CONFIGURATION - YOU CAN CHANGE THIS!
# Default value (can be overridden by command-line argument)
QA_PAIRS_PER_CONTEXT = 3  # 🔥 CHANGE THIS NUMBER: 1, 2, 3, 4, 5, etc.
USE_SAMPLING_FOR_MULTIPLE = True
TEMPERATURE = 0.9  # Higher temperature for more diversity (increased from 0.8 to reduce duplicates)
TOP_P = 0.95  # Increased from 0.9 for more token diversity

# Answer verification
USE_ANSWER_VERIFICATION = True  # Enable semantic similarity check
MIN_ANSWER_SIMILARITY = 0.35  # Minimum similarity between answer and context (increased for better quality)
VERIFICATION_MODEL = 'all-MiniLM-L6-v2'  # Lightweight model for verification

# Duplicate detection
USE_SEMANTIC_DEDUPLICATION = True  # Use semantic similarity for duplicate detection
DUPLICATE_SIMILARITY_THRESHOLD = 0.88  # Questions with similarity > 0.88 are considered duplicates (less strict)

# Question diversity prompts
QUESTION_ASPECTS = [
    "focus on a specific fact or detail",
    "ask about a process or mechanism",
    "inquire about a comparison or relationship",
    "request an example or case study",
    "ask about a cause or reason",
    "inquire about a definition or explanation"
]

# ======================
# LOAD MODELS
# ======================
def load_qa_model():
    """Load QA generation model and tokenizer."""
    print(f"[*] Attempting to load Bonito model...")
    
    tokenizer = None
    model_name_used = None
    
    for model_name in BONITO_MODELS:
        try:
            print(f"[*] Trying: {model_name}")
            tokenizer = AutoTokenizer.from_pretrained(model_name)
            generator = pipeline(
                "text2text-generation",
                model=model_name,
                tokenizer=tokenizer,
                device=DEVICE,
                model_kwargs={"trust_remote_code": True} if "mistral" in model_name.lower() else {}
            )
            print(f"[✓] Successfully loaded Bonito model: {model_name}")
            model_name_used = model_name
            return generator, model_name_used, tokenizer
        except Exception as e:
            print(f"[!] Could not load {model_name}: {str(e)[:100]}")
            continue
    
    print(f"\n[!] Could not load any Bonito model")
    print(f"[*] Using fallback model: {FALLBACK_MODEL}")
    
    try:
        tokenizer = AutoTokenizer.from_pretrained(FALLBACK_MODEL)
        generator = pipeline(
            "text2text-generation",
            model=FALLBACK_MODEL,
            tokenizer=tokenizer,
            device=DEVICE
        )
        print(f"[✓] Loaded fallback model: {FALLBACK_MODEL}")
        model_name_used = FALLBACK_MODEL
        return generator, model_name_used, tokenizer
    except Exception as e:
        print(f"[✗] Failed to load fallback model: {e}")
        raise

def load_verification_model():
    """Load model for answer verification and duplicate detection."""
    if not USE_ANSWER_VERIFICATION and not USE_SEMANTIC_DEDUPLICATION:
        return None
    
    try:
        print(f"[*] Loading embedding model: {VERIFICATION_MODEL}")
        model = SentenceTransformer(VERIFICATION_MODEL)
        print(f"[✓] Embedding model loaded (for verification and deduplication)")
        return model
    except Exception as e:
        print(f"[!] Could not load embedding model: {e}")
        print(f"[!] Answer verification and semantic deduplication disabled")
        return None

# ======================
# ANSWER VERIFICATION
# ======================
def verify_answer(question, answer, context, verification_model):
    """
    Verify that the answer is semantically related to the context.
    
    Returns:
        tuple: (is_valid, similarity_score)
    """
    if not verification_model:
        return True, 1.0  # No verification, assume valid
    
    try:
        # Get embeddings
        context_emb = verification_model.encode([context], show_progress_bar=False)[0]
        answer_emb = verification_model.encode([answer], show_progress_bar=False)[0]
        
        # Calculate similarity
        similarity = cosine_similarity([context_emb], [answer_emb])[0][0]
        
        # Check if answer is too generic (low similarity with context)
        is_valid = similarity >= MIN_ANSWER_SIMILARITY
        
        return is_valid, float(similarity)
    except Exception as e:
        print(f"[!] Verification error: {e}")
        return True, 0.5  # Assume valid on error

# ======================
# QUALITY SCORING
# ======================
def score_qa_pair(question, answer, context, verification_score, embedding_model=None):
    """
    Score QA pair quality (0-1) with semantic checks.
    
    Returns:
        float: Quality score
    """
    score = 0.0
    
    # Question quality (30%)
    if len(question) >= 15 and "?" in question:
        score += 0.15
    if len(question.split()) >= 5:  # Not too short
        score += 0.15
    
    # Answer quality (30%)
    if len(answer) >= 10:
        score += 0.15
    if len(answer.split()) >= 3:  # Not too short
        score += 0.15
    
    # Verification score (30%)
    score += verification_score * 0.3
    
    # Semantic quality check (10%) - check if answer is semantically related to question
    if embedding_model:
        try:
            question_emb = embedding_model.encode([question], show_progress_bar=False)[0]
            answer_emb = embedding_model.encode([answer], show_progress_bar=False)[0]
            qa_similarity = cosine_similarity([question_emb], [answer_emb])[0][0]
            # Good QA pairs should have reasonable semantic relationship (not too low, not too high)
            if 0.3 <= qa_similarity <= 0.9:  # Reasonable range
                score += 0.1
        except Exception:
            pass  # Skip semantic check on error
    
    return min(1.0, score)

# ======================
# IMPROVED QA GENERATION
# ======================
def generate_diverse_question(context, generator, aspect_index, pair_num, tokenizer=None, previous_questions=None):
    """
    Generate a question focusing on a specific aspect with improved diversity.
    """
    aspect = QUESTION_ASPECTS[aspect_index % len(QUESTION_ASPECTS)]
    
    # Question templates for variation
    question_patterns = [
        "What are the [specific number] [aspects/components] of [topic]?",
        "How does [topic] differ from [related topic]?",
        "Why is [specific detail] important for [context]?",
        "What is an example of [concept] in [domain]?",
        "What causes [phenomenon] to [outcome]?",
        "When does [event] occur in [context]?",
        "Where is [concept] applied in [domain]?",
        "What is the relationship between [X] and [Y]?",
        "What are the benefits of [concept]?",
        "What are the limitations of [concept]?"
    ]
    
    # Select pattern based on pair number for variation
    pattern_hint = question_patterns[pair_num % len(question_patterns)]
    
    # Build diversity constraints
    diversity_constraints = []
    if pair_num > 0:
        diversity_constraints.append("Use a DIFFERENT question word (What/How/Why/When/Where) than previous questions")
        diversity_constraints.append("Focus on DIFFERENT keywords or details from the text")
        diversity_constraints.append("Use DIFFERENT sentence structure")
        diversity_constraints.append("Ask about a DIFFERENT aspect or topic")
    
    constraints_text = "\n".join([f"- {c}" for c in diversity_constraints]) if diversity_constraints else ""
    
    # Optimized prompt: Short, clear, effective
    if pair_num == 0:
        # First question: Simple and clear
        variation_prompt = f"Generate a specific question that {aspect}. "
    else:
        # Subsequent questions: Emphasize diversity but keep it short
        question_words = ["What", "How", "Why", "When", "Where", "Which"]
        suggested_word = question_words[pair_num % len(question_words)]
        variation_prompt = f"Generate a DIFFERENT question using '{suggested_word}' that {aspect}. Focus on different details. "
    
    # Optimized base prompt: Shorter, more direct
    base_prompt = (
        "Text: {context}\n\n"
        "{variation}"
        "Generate a question answerable from the text. The answer must be a specific fact from the text.\n\n"
        "Text:\n{context}\n\n"
        "Question:"
    )
    
    # Estimate prompt tokens using actual tokenizer (T5 tokenizer)
    if tokenizer:
        prompt_without_context = base_prompt.format(context="", variation=variation_prompt)
        prompt_tokens = len(tokenizer.encode(prompt_without_context, add_special_tokens=False))
        # Context appears twice in prompt, so we need to account for that
        max_context_tokens = (512 - prompt_tokens) // 2  # Divide by 2 because context appears twice
        context_tokens = tokenizer.encode(context, add_special_tokens=False)
        if len(context_tokens) > max_context_tokens:
            # Truncate context to fit
            truncated_tokens = context_tokens[:max_context_tokens]
            context = tokenizer.decode(truncated_tokens, skip_special_tokens=True)
    
    instruction_prompt = base_prompt.format(context=context, variation=variation_prompt)
    
    # Generate with sampling for diversity
    gen_kwargs = {
        "max_new_tokens": MAX_NEW_TOKENS,
        "do_sample": USE_SAMPLING_FOR_MULTIPLE and pair_num > 0
    }
    
    if gen_kwargs["do_sample"]:
        gen_kwargs["temperature"] = TEMPERATURE
        gen_kwargs["top_p"] = TOP_P
    
    try:
        instruction = generator(instruction_prompt, **gen_kwargs)[0]["generated_text"].strip()
        return instruction
    except Exception as e:
        print(f"[!] Question generation error: {e}")
        return None

def generate_answer(context, question, generator, is_list_question=False, tokenizer=None):
    """
    Generate answer with improved prompts.
    """
    question_lower = question.lower()
    
    # Detect question type
    question_type_hint = ""
    if "example" in question_lower or "instance" in question_lower:
        question_type_hint = "The question asks for an EXAMPLE. Extract a concrete example, NOT a general definition. "
    elif "what is" in question_lower or "what are" in question_lower:
        if "definition" in question_lower:
            question_type_hint = "The question asks for a DEFINITION. Extract the definition. "
    elif "how" in question_lower:
        question_type_hint = "The question asks HOW. Extract the process or method. "
    elif "why" in question_lower:
        question_type_hint = "The question asks WHY. Extract the reason or cause. "
    
    # List detection
    list_hint = ""
    if is_list_question:
        import re
        number_match = re.search(r'\b(three|two|four|five|six|seven|eight|nine|ten)\b', question_lower)
        if number_match:
            number_text = f" The question asks for {number_match.group(1)} items - extract ALL {number_match.group(1)} items. "
        else:
            number_text = ""
        list_hint = f"CRITICAL: Extract ALL items/components mentioned.{number_text}Do not stop early. "
    
    # Optimized answer prompt: Shorter, clearer
    base_prompt = (
        "Answer using the text below. Extract the answer directly from the text. "
        "If exact answer not found, provide a related answer. "
        "Answer must be a complete phrase or sentence with actual information.\n"
        "{question_type_hint}"
        "{list_hint}"
        "Text:\n{context}\n\n"
        "Question:\n{question}\n\n"
        "Answer:"
    )
    
    if tokenizer:
        # Estimate prompt tokens using actual tokenizer (T5 tokenizer)
        prompt_without_context = base_prompt.format(
            question_type_hint=question_type_hint,
            list_hint=list_hint,
            context="",
            question=question
        )
        prompt_tokens = len(tokenizer.encode(prompt_without_context, add_special_tokens=False))
        max_context_tokens = 512 - prompt_tokens - 50  # Leave 50 tokens buffer
        context_tokens = tokenizer.encode(context, add_special_tokens=False)
        if len(context_tokens) > max_context_tokens:
            # Truncate context to fit
            truncated_tokens = context_tokens[:max_context_tokens]
            context = tokenizer.decode(truncated_tokens, skip_special_tokens=True)
    
    response_prompt = base_prompt.format(
        question_type_hint=question_type_hint,
        list_hint=list_hint,
        context=context,
        question=question
    )
    
    # Use more tokens for list questions
    response_tokens = MAX_NEW_TOKENS * 2 if is_list_question else MAX_NEW_TOKENS
    
    try:
        response = generator(
            response_prompt,
            max_new_tokens=response_tokens,
            do_sample=False
        )[0]["generated_text"].strip()
        return response
    except Exception as e:
        print(f"[!] Answer generation error: {e}")
        return None

# ======================
# DUPLICATE DETECTION
# ======================
def is_duplicate_question(new_question, previous_questions, embedding_model=None):
    """
    Check if a question is a duplicate using semantic similarity.
    
    Returns:
        bool: True if duplicate, False otherwise
    """
    if not previous_questions:
        return False
    
    # Simple exact match first (fast)
    new_question_lower = new_question.lower().strip()
    if new_question_lower in previous_questions:
        return True
    
    # Semantic similarity check if enabled
    if USE_SEMANTIC_DEDUPLICATION and embedding_model:
        try:
            # Get embedding for new question
            new_emb = embedding_model.encode([new_question], show_progress_bar=False)[0]
            
            # Compare with previous questions (batch for efficiency)
            prev_questions_list = list(previous_questions)
            prev_embs = embedding_model.encode(prev_questions_list, show_progress_bar=False)
            
            # Calculate similarities
            similarities = cosine_similarity([new_emb], prev_embs)[0]
            
            # Check if any similarity exceeds threshold
            if np.max(similarities) > DUPLICATE_SIMILARITY_THRESHOLD:
                return True
        except Exception as e:
            # Fallback to exact match on error
            pass
    
    return False

# ======================
# MAIN PIPELINE
# ======================
def main(qa_pairs_per_context=None):
    """
    Main function to generate QA pairs.
    
    Args:
        qa_pairs_per_context: Number of QA pairs to generate per context.
                             If None, uses QA_PAIRS_PER_CONTEXT from config.
    """
    # Use command-line argument or config default
    if qa_pairs_per_context is None:
        qa_pairs_per_context = QA_PAIRS_PER_CONTEXT
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Load contexts
    print("[*] Loading contexts...")
    with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
        contexts = json.load(f)
    
    print(f"[✓] Loaded {len(contexts)} contexts")
    
    # Load models
    generator, model_used, tokenizer = load_qa_model()
    verification_model = load_verification_model()
    
    print(f"\n[ℹ] Using QA model: {model_used}")
    print(f"[ℹ] Device: {'GPU' if DEVICE == 0 else 'CPU'} (device={DEVICE})")
    print(f"[ℹ] Answer verification: {'Enabled' if verification_model else 'Disabled'}")
    print(f"[ℹ] Semantic deduplication: {'Enabled' if USE_SEMANTIC_DEDUPLICATION and verification_model else 'Disabled'}")
    print(f"[ℹ] QA pairs per context: {qa_pairs_per_context}")
    print(f"[ℹ] Expected total QA pairs: ~{len(contexts) * qa_pairs_per_context} (before filtering)")
    
    print("\n[*] Generating QA instruction-response pairs...")
    print("="*60)
    
    qa_pairs = []
    stats = {
        "total_attempted": 0,
        "verified": 0,
        "rejected": 0,
        "duplicates": 0
    }
    
    # Track all questions across contexts for global deduplication
    all_previous_questions = set()
    
    for i, item in enumerate(contexts, 1):
        try:
            context = item["context"]
            
            # Truncate if needed using actual tokenizer
            context_tokens = tokenizer.encode(context, add_special_tokens=False)
            if len(context_tokens) > MAX_CONTEXT_TOKENS:
                # Truncate to ensure total input (prompt + context) stays under 512
                truncated_tokens = context_tokens[:MAX_CONTEXT_TOKENS]
                context = tokenizer.decode(truncated_tokens, skip_special_tokens=True)
                if i <= 3:  # Debug first few
                    print(f"[DEBUG] Context {i} truncated from {len(context_tokens)} to {MAX_CONTEXT_TOKENS} tokens")
            
            context_pairs = []
            generated_questions = set()  # Track for local deduplication (within context)
            
            # Generate multiple QA pairs per context
            for pair_num in range(qa_pairs_per_context):
                stats["total_attempted"] += 1
                
                # Generate question with aspect variation and previous questions context
                aspect_index = (i * qa_pairs_per_context + pair_num) % len(QUESTION_ASPECTS)
                question = generate_diverse_question(
                    context, 
                    generator, 
                    aspect_index, 
                    pair_num, 
                    tokenizer=tokenizer,
                    previous_questions=list(generated_questions)
                )
                
                if not question or len(question) < 10 or "?" not in question:
                    continue
                
                # Check for duplicates using semantic similarity
                question_lower = question.lower().strip()
                
                # Check local duplicates (within context)
                if is_duplicate_question(question, generated_questions, verification_model):
                    stats["duplicates"] += 1
                    continue
                
                # Check global duplicates (across all contexts)
                if is_duplicate_question(question, all_previous_questions, verification_model):
                    stats["duplicates"] += 1
                    continue
                
                # Add to both sets
                generated_questions.add(question_lower)
                all_previous_questions.add(question_lower)
                
                # Detect list question
                list_indicators = ["three", "two", "four", "five", "multiple", "several", "list", "components"]
                is_list_question = any(ind in question.lower() for ind in list_indicators)
                
                # Generate answer
                answer = generate_answer(context, question, generator, is_list_question, tokenizer=tokenizer)
                
                if not answer or len(answer) < 3:
                    continue
                
                # Verify answer
                is_valid, similarity = verify_answer(question, answer, context, verification_model)
                
                if not is_valid:
                    stats["rejected"] += 1
                    if i <= 3:  # Debug
                        print(f"[DEBUG] Context {i}: Answer rejected (similarity={similarity:.3f})")
                    continue
                
                stats["verified"] += 1
                
                # Score quality with semantic checks
                quality_score = score_qa_pair(question, answer, context, similarity, verification_model)
                
                # Filter out low-quality pairs
                MIN_QUALITY_SCORE = 0.6  # Minimum quality score to accept
                if quality_score < MIN_QUALITY_SCORE:
                    stats["rejected"] += 1
                    if i <= 3:  # Debug
                        print(f"[DEBUG] Context {i}: Low quality score ({quality_score:.3f}), rejected")
                    continue
                
                # Reject answers that are just numbers/titles (table of contents)
                answer_words = answer.split()
                if len(answer_words) > 0:
                    # Check if answer is mostly numbers/section markers
                    number_ratio = sum(1 for w in answer_words if w.replace('.', '').replace('-', '').isdigit()) / len(answer_words)
                    if number_ratio > 0.5:  # More than 50% numbers
                        stats["rejected"] += 1
                        if i <= 3:  # Debug
                            print(f"[DEBUG] Context {i}: Answer is mostly numbers/titles, rejected")
                        continue
                
                # Create pair
                pair = {
                    "id": f"{item['id']}_{pair_num}" if qa_pairs_per_context > 1 else item["id"],
                    "source_pdf": item.get("source_pdf"),
                    "input": context,
                    "instruction": question,
                    "response": answer,
                    "task_type": "extractive_qa",
                    "quality_score": round(quality_score, 3),
                    "verification_similarity": round(similarity, 3),
                    "is_list_question": is_list_question
                }
                
                context_pairs.append(pair)
            
            qa_pairs.extend(context_pairs)
            
            if i % 10 == 0:
                print(f"[✓] Generated {len(qa_pairs)} pairs from {i}/{len(contexts)} contexts")
        
        except Exception as e:
            print(f"[!] Skipped context {i}: {e}")
            continue
    
    # Save results
    print("\n[*] Saving results...")
    output_data = {
        "metadata": {
            "model_used": model_used,
            "qa_pairs_per_context": qa_pairs_per_context,
            "answer_verification": USE_ANSWER_VERIFICATION and verification_model is not None,
            "total_pairs": len(qa_pairs),
            "stats": stats
        },
        "data": qa_pairs
    }
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print("\n" + "="*60)
    print("IMPROVED BONITO QA GENERATION COMPLETE")
    print("="*60)
    print(f"[✓] Model used: {model_used}")
    print(f"[✓] QA pairs per context: {qa_pairs_per_context}")
    print(f"[✓] Answer verification: {'Enabled' if verification_model else 'Disabled'}")
    print(f"[✓] Semantic deduplication: {'Enabled' if USE_SEMANTIC_DEDUPLICATION and verification_model else 'Disabled'}")
    print(f"[✓] Generated {len(qa_pairs)} instruction-response pairs")
    
    if len(qa_pairs) > 0:
        print(f"[✓] Quality scores: Min={min([p['quality_score'] for p in qa_pairs]):.3f}, "
              f"Max={max([p['quality_score'] for p in qa_pairs]):.3f}, "
              f"Avg={np.mean([p['quality_score'] for p in qa_pairs]):.3f}")
    
    print(f"[✓] Stats: {stats['verified']} verified, {stats['rejected']} rejected, {stats['duplicates']} duplicates")
    print(f"[✓] Success rate: {(stats['verified']/stats['total_attempted']*100):.1f}%")
    print(f"[✓] Saved to: {OUTPUT_FILE}")
    print("="*60)

if __name__ == "__main__":
    # Parse command-line arguments
    parser = argparse.ArgumentParser(
        description="Generate QA pairs using Bonito methodology",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Set TOTAL number of QA pairs you want:
  python src/bonito_qa_improved.py --total 1000       # Generate 1000 total QA pairs
  python src/bonito_qa_improved.py --total 2000       # Generate 2000 total QA pairs
  python src/bonito_qa_improved.py --total 5000       # Generate 5000 total QA pairs
  
  # Or set pairs per context (old method):
  python src/bonito_qa_improved.py --pairs 5          # Generate 5 QA pairs per context
  python src/bonito_qa_improved.py --pairs 10         # Generate 10 QA pairs per context
        """
    )
    parser.add_argument(
        '--total', 
        type=int, 
        default=None,
        help='TOTAL number of QA pairs you want to generate (e.g., 1000, 2000, 5000). '
             'The script will automatically calculate how many pairs per context are needed.'
    )
    parser.add_argument(
        '--pairs', 
        type=int, 
        default=None,
        help=f'Number of QA pairs to generate per context (default: {QA_PAIRS_PER_CONTEXT}). '
             f'Use --total instead if you want to specify total number of pairs.'
    )
    
    args = parser.parse_args()
    
    # Calculate pairs per context if total is specified
    if args.total is not None:
        # Load contexts to calculate
        try:
            with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
                contexts = json.load(f)
            num_contexts = len(contexts)
            
            if num_contexts == 0:
                print("[!] No contexts found! Run preprocessing first.")
                exit(1)
            
            # Calculate pairs per context needed
            # Account for ~30% rejection rate, so we need more
            pairs_per_context = int((args.total * 1.4) / num_contexts) + 1
            
            print(f"\n{'='*60}")
            print(f"TARGET: Generate {args.total} total QA pairs")
            print(f"Contexts available: {num_contexts}")
            print(f"Calculated: {pairs_per_context} QA pairs per context")
            print(f"Expected result: ~{num_contexts * pairs_per_context} pairs (before filtering)")
            print(f"{'='*60}\n")
            
            # Run with calculated pairs per context
            main(qa_pairs_per_context=pairs_per_context)
        except FileNotFoundError:
            print(f"[!] Error: Could not find {CONTEXT_FILE}")
            print("[!] Please run preprocessing first: python src/preprocess_improved.py")
            exit(1)
    else:
        # Use pairs per context (old method)
        main(qa_pairs_per_context=args.pairs)
