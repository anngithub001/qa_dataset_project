"""
QA Generation using AWS Bedrock Nova API with Answer Verification and Enhanced Diversity
- Multiple diverse QA pairs per context
- Answer verification using semantic similarity
- Better question diversity through prompt variations
- Quality scoring for QA pairs
- Rate limiting for AWS Bedrock
"""

import json
import os
import argparse
import time
import boto3
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# ======================
# CONFIG
# ======================
CONTEXT_FILE = "output/contexts/contexts.json"
OUTPUT_DIR = "output/bonito_dataset"
OUTPUT_FILE = os.path.join(OUTPUT_DIR, "bonito_qa_pairs_bedrock.json")

# AWS Bedrock Configuration
# Credentials should be set via environment variables or AWS credentials file
AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
BEDROCK_MODEL = "amazon.nova-lite-v1:0"  # Fast and cost-effective
# Fallback models if main model doesn't work
FALLBACK_MODELS = [
    "amazon.nova-lite-v1:0",
    "amazon.nova-2-lite-v1:0",
    "amazon.nova-pro-v1:0",
    "amazon.nova-micro-v1:0"
]

# Rate limiting for Bedrock (adjust based on your tier)
RATE_LIMIT_REQUESTS = 30  # Conservative limit
RATE_LIMIT_WINDOW = 60  # 60 seconds
RATE_LIMIT_DAILY = 10000  # Daily limit (adjust as needed)

# QA Generation Configuration
QA_PAIRS_PER_CONTEXT = 2  # Number of QA pairs per context
TEMPERATURE = 0.9  # For diversity
MAX_OUTPUT_TOKENS = 400  # For single-call QA generation (question + answer)

# Answer verification
USE_ANSWER_VERIFICATION = True
MIN_ANSWER_SIMILARITY = 0.35
VERIFICATION_MODEL = 'all-MiniLM-L6-v2'

# Duplicate detection
USE_SEMANTIC_DEDUPLICATION = True
DUPLICATE_SIMILARITY_THRESHOLD = 0.88

# Question diversity prompts
QUESTION_ASPECTS = [
    "focus on a specific fact or detail",
    "ask about a process or mechanism",
    "inquire about a comparison or relationship",
    "request an example or case study",
    "ask about a cause or reason",
    "inquire about a definition or explanation"
]

# Rate limiting tracking
request_times = []
daily_request_count = 0
current_model = None  # Track which model is currently working

# ======================
# RATE LIMITING
# ======================
def wait_for_rate_limit():
    """Wait if rate limit is approaching."""
    global request_times
    
    current_time = time.time()
    
    # Remove requests older than 1 minute
    request_times = [t for t in request_times if current_time - t < RATE_LIMIT_WINDOW]
    
    # If we're at the limit, wait until we can make another request
    if len(request_times) >= RATE_LIMIT_REQUESTS:
        # Wait until the oldest request is more than 1 minute old
        oldest_request = request_times[0]
        wait_time = RATE_LIMIT_WINDOW - (current_time - oldest_request) + 2  # Add 2 seconds buffer
        if wait_time > 0:
            print(f"[*] Approaching rate limit ({len(request_times)}/{RATE_LIMIT_REQUESTS}). Waiting {wait_time:.1f} seconds...")
            time.sleep(wait_time)
            # Clean up again after waiting
            current_time = time.time()
            request_times = [t for t in request_times if current_time - t < RATE_LIMIT_WINDOW]
    
    # Add small delay between requests to avoid hitting limit
    if len(request_times) > 0:
        time_since_last = current_time - request_times[-1] if request_times else 0
        min_delay = 0.2  # Minimum 0.2 seconds between requests
        if time_since_last < min_delay:
            time.sleep(min_delay - time_since_last)
    
    # Track this request
    request_times.append(time.time())

def check_daily_limit():
    """Check if daily limit is reached."""
    global daily_request_count
    if daily_request_count >= RATE_LIMIT_DAILY:
        print(f"[!] Daily limit reached ({RATE_LIMIT_DAILY} requests). Please wait or increase limit.")
        return True
    return False

# ======================
# LOAD MODELS
# ======================
def setup_bedrock():
    """Setup AWS Bedrock Runtime client."""
    try:
        client = boto3.client('bedrock-runtime', region_name=AWS_REGION)
        print(f"[✓] AWS Bedrock Runtime client configured: {AWS_REGION}")
        return client
    except Exception as e:
        print(f"[✗] Failed to setup Bedrock client: {e}")
        print("[!] Make sure AWS credentials are set (environment variables or ~/.aws/credentials)")
        raise

def load_verification_model():
    """Load model for answer verification and duplicate detection."""
    if not USE_ANSWER_VERIFICATION and not USE_SEMANTIC_DEDUPLICATION:
        return None
    
    try:
        print(f"[*] Loading embedding model: {VERIFICATION_MODEL}")
        model = SentenceTransformer(VERIFICATION_MODEL)
        print(f"[✓] Embedding model loaded")
        return model
    except Exception as e:
        print(f"[!] Could not load embedding model: {e}")
        return None

# ======================
# BEDROCK API CALLS
# ======================
def call_bedrock(client, prompt, max_retries=3):
    """Call Bedrock API with retry logic and fallback models."""
    global daily_request_count, current_model
    
    if check_daily_limit():
        return None
    
    wait_for_rate_limit()
    
    # Use current working model, or try models in order
    if current_model is None:
        models_to_try = [BEDROCK_MODEL] + [m for m in FALLBACK_MODELS if m != BEDROCK_MODEL]
    else:
        models_to_try = [current_model]
    
    for model_name in models_to_try:
        for attempt in range(max_retries):
            try:
                # Bedrock request format for Nova models
                request_body = {
                    "messages": [
                        {
                            "role": "user",
                            "content": [{"text": prompt}]
                        }
                    ],
                    "inferenceConfig": {
                        "temperature": TEMPERATURE,
                        "maxTokens": MAX_OUTPUT_TOKENS
                    }
                }
                
                response = client.invoke_model(
                    modelId=model_name,
                    contentType="application/json",
                    accept="application/json",
                    body=json.dumps(request_body)
                )
                
                # Parse response
                response_body = json.loads(response['body'].read())
                
                # Extract text from response (Nova format)
                if 'output' in response_body and 'message' in response_body['output']:
                    content = response_body['output']['message']['content']
                    if isinstance(content, list) and len(content) > 0:
                        text = content[0].get('text', '')
                    else:
                        text = str(content)
                elif 'content' in response_body:
                    # Alternative response format
                    if isinstance(response_body['content'], list):
                        text = response_body['content'][0].get('text', '')
                    else:
                        text = str(response_body['content'])
                else:
                    # Fallback: try to extract from any text field
                    text = response_body.get('text', response_body.get('completion', ''))
                
                daily_request_count += 1
                
                # Set current working model
                if current_model != model_name:
                    current_model = model_name
                    if model_name != BEDROCK_MODEL:
                        print(f"[*] Using fallback model: {model_name}")
                
                return text.strip()
                
            except Exception as e:
                error_str = str(e)
                if "ValidationException" in error_str or "model not found" in error_str.lower():
                    # Model doesn't exist, try next model
                    print(f"[!] Model {model_name} not available, trying next...")
                    break
                elif "429" in error_str or "ThrottlingException" in error_str or "rate limit" in error_str.lower():
                    # Rate limit error
                    global request_times
                    request_times = []  # Clear tracking
                    wait_time = 65  # Wait 65 seconds to be safe
                    print(f"[!] Rate limit error. Clearing tracking and waiting {wait_time} seconds...")
                    time.sleep(wait_time)
                    continue
                elif attempt < max_retries - 1:
                    print(f"[!] API error (attempt {attempt + 1}/{max_retries}): {e}")
                    time.sleep(2)
                    continue
                else:
                    # Last attempt for this model, try next model
                    break
    
    print(f"[✗] Failed with all models")
    return None

# ======================
# ANSWER VERIFICATION
# ======================
def verify_answer(question, answer, context, verification_model):
    """Verify that the answer is semantically related to the context."""
    if not verification_model:
        return True, 1.0
    
    try:
        context_emb = verification_model.encode([context], show_progress_bar=False)[0]
        answer_emb = verification_model.encode([answer], show_progress_bar=False)[0]
        similarity = cosine_similarity([context_emb], [answer_emb])[0][0]
        is_valid = similarity >= MIN_ANSWER_SIMILARITY
        return is_valid, float(similarity)
    except Exception as e:
        print(f"[!] Verification error: {e}")
        return True, 0.5

# ======================
# QUALITY SCORING
# ======================
def score_qa_pair(question, answer, context, verification_score, embedding_model=None):
    """Score QA pair quality (0-1)."""
    score = 0.0
    
    # Question quality (30%)
    if len(question) >= 15 and "?" in question:
        score += 0.15
    if len(question.split()) >= 5:
        score += 0.15
    
    # Answer quality (30%)
    if len(answer) >= 10:
        score += 0.15
    if len(answer.split()) >= 3:
        score += 0.15
    
    # Verification score (30%)
    score += verification_score * 0.3
    
    # Semantic quality check (10%)
    if embedding_model:
        try:
            question_emb = embedding_model.encode([question], show_progress_bar=False)[0]
            answer_emb = embedding_model.encode([answer], show_progress_bar=False)[0]
            qa_similarity = cosine_similarity([question_emb], [answer_emb])[0][0]
            if 0.3 <= qa_similarity <= 0.9:
                score += 0.1
        except Exception:
            pass
    
    return min(1.0, score)

# ======================
# QA GENERATION (SINGLE API CALL)
# ======================
def generate_qa_pair_single_call(context, client, aspect_index, pair_num, previous_questions=None):
    """Generate both question and answer in a single API call."""
    aspect = QUESTION_ASPECTS[aspect_index % len(QUESTION_ASPECTS)]
    
    if pair_num == 0:
        variation_prompt = f"Generate a specific question that {aspect}. "
    else:
        question_words = ["What", "How", "Why", "When", "Where", "Which"]
        suggested_word = question_words[pair_num % len(question_words)]
        variation_prompt = f"Generate a DIFFERENT question using '{suggested_word}' that {aspect}. Focus on different details. "
    
    prompt = f"""Text: {context}

{variation_prompt}Generate a question-answer pair from the text above.

Requirements:
1. Generate a question that is answerable from the text. The answer must be a specific fact from the text.
2. Generate an answer that directly extracts information from the text. The answer must be a complete phrase or sentence with actual information.
3. Format your response EXACTLY as follows:
Question: [your question here]
Answer: [your answer here]

Question:"""
    
    response = call_bedrock(client, prompt)
    
    if not response:
        return None, None
    
    # Parse the response to extract question and answer
    question = None
    answer = None
    
    # Try to find "Question:" and "Answer:" markers
    if "Question:" in response and "Answer:" in response:
        parts = response.split("Answer:")
        if len(parts) >= 2:
            question_part = parts[0].replace("Question:", "").strip()
            answer = parts[1].strip()
            # Clean up question part
            question = question_part.split("\n")[0].strip()
    elif "Question:" in response:
        # Only question found, try to extract
        question_part = response.split("Question:")[-1]
        question = question_part.split("\n")[0].strip()
        # Try to find answer after question
        if "\n" in question_part:
            answer_part = "\n".join(question_part.split("\n")[1:])
            if "Answer:" in answer_part:
                answer = answer_part.split("Answer:")[-1].strip()
    else:
        # Try to split by newline and assume first line is question
        lines = [l.strip() for l in response.split("\n") if l.strip()]
        if len(lines) >= 2:
            question = lines[0]
            answer = " ".join(lines[1:])
        elif len(lines) == 1:
            # Single line response, try to extract question
            question = lines[0]
    
    # Validate question
    if question and len(question) >= 10 and "?" in question:
        # Validate answer
        if answer and len(answer) >= 3:
            return question, answer
        # If no answer found, return question only (can generate answer separately if needed)
        return question, None
    
    return None, None

# ======================
# DUPLICATE DETECTION
# ======================
def is_duplicate_question(new_question, previous_questions, embedding_model=None):
    """Check if a question is a duplicate."""
    if not previous_questions:
        return False
    
    new_question_lower = new_question.lower().strip()
    if new_question_lower in previous_questions:
        return True
    
    if USE_SEMANTIC_DEDUPLICATION and embedding_model:
        try:
            new_emb = embedding_model.encode([new_question], show_progress_bar=False)[0]
            prev_questions_list = list(previous_questions)
            prev_embs = embedding_model.encode(prev_questions_list, show_progress_bar=False)
            similarities = cosine_similarity([new_emb], prev_embs)[0]
            if np.max(similarities) > DUPLICATE_SIMILARITY_THRESHOLD:
                return True
        except Exception:
            pass
    
    return False

# ======================
# MAIN PIPELINE
# ======================
def main(qa_pairs_per_context=None):
    """Main function to generate QA pairs using AWS Bedrock API."""
    global daily_request_count
    
    if qa_pairs_per_context is None:
        qa_pairs_per_context = QA_PAIRS_PER_CONTEXT
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Load contexts
    print("[*] Loading contexts...")
    with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
        contexts = json.load(f)
    
    print(f"[✓] Loaded {len(contexts)} contexts")
    
    # Setup models
    bedrock_client = setup_bedrock()
    verification_model = load_verification_model()
    
    print(f"\n[ℹ] Using AWS Bedrock: {BEDROCK_MODEL}")
    print(f"[ℹ] Region: {AWS_REGION}")
    print(f"[ℹ] API call mode: SINGLE CALL (question + answer in one call)")
    print(f"[ℹ] Answer verification: {'Enabled' if verification_model else 'Disabled'}")
    print(f"[ℹ] Semantic deduplication: {'Enabled' if USE_SEMANTIC_DEDUPLICATION and verification_model else 'Disabled'}")
    print(f"[ℹ] QA pairs per context: {qa_pairs_per_context}")
    print(f"[ℹ] Expected total QA pairs: ~{len(contexts) * qa_pairs_per_context} (before filtering)")
    print(f"[ℹ] Expected API calls: ~{len(contexts) * qa_pairs_per_context} (1 call per QA pair)")
    print(f"[ℹ] Rate limit: {RATE_LIMIT_REQUESTS} requests/minute, {RATE_LIMIT_DAILY} requests/day")
    
    print("\n[*] Generating QA instruction-response pairs...")
    print("="*60)
    
    qa_pairs = []
    stats = {
        "total_attempted": 0,
        "verified": 0,
        "rejected": 0,
        "duplicates": 0,
        "api_errors": 0
    }
    
    all_previous_questions = set()
    
    for i, item in enumerate(contexts, 1):
        try:
            context = item["context"]
            context_pairs = []
            generated_questions = set()
            
            for pair_num in range(qa_pairs_per_context):
                stats["total_attempted"] += 1
                
                # Generate question and answer in single API call
                aspect_index = (i * qa_pairs_per_context + pair_num) % len(QUESTION_ASPECTS)
                question, answer = generate_qa_pair_single_call(
                    context, 
                    bedrock_client, 
                    aspect_index, 
                    pair_num,
                    previous_questions=list(generated_questions)
                )
                
                if not question or len(question) < 10 or "?" not in question:
                    stats["api_errors"] += 1
                    continue
                
                if not answer or len(answer) < 3:
                    stats["api_errors"] += 1
                    continue
                
                question_lower = question.lower().strip()
                
                # Check duplicates
                if is_duplicate_question(question, generated_questions, verification_model):
                    stats["duplicates"] += 1
                    continue
                
                if is_duplicate_question(question, all_previous_questions, verification_model):
                    stats["duplicates"] += 1
                    continue
                
                generated_questions.add(question_lower)
                all_previous_questions.add(question_lower)
                
                # Detect list question
                list_indicators = ["three", "two", "four", "five", "multiple", "several", "list", "components"]
                is_list_question = any(ind in question.lower() for ind in list_indicators)
                
                # Verify answer
                is_valid, similarity = verify_answer(question, answer, context, verification_model)
                
                if not is_valid:
                    stats["rejected"] += 1
                    continue
                
                stats["verified"] += 1
                
                # Score quality
                quality_score = score_qa_pair(question, answer, context, similarity, verification_model)
                
                MIN_QUALITY_SCORE = 0.6
                if quality_score < MIN_QUALITY_SCORE:
                    stats["rejected"] += 1
                    continue
                
                # Reject answers that are mostly numbers/titles
                answer_words = answer.split()
                if len(answer_words) > 0:
                    number_ratio = sum(1 for w in answer_words if w.replace('.', '').replace('-', '').isdigit()) / len(answer_words)
                    if number_ratio > 0.5:
                        stats["rejected"] += 1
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
                print(f"[✓] Generated {len(qa_pairs)} pairs from {i}/{len(contexts)} contexts (API calls: {daily_request_count})")
        
        except Exception as e:
            print(f"[!] Skipped context {i}: {e}")
            continue
    
    # Save results
    print("\n[*] Saving results...")
    output_data = {
        "metadata": {
            "model_used": f"AWS Bedrock ({BEDROCK_MODEL})",
            "region": AWS_REGION,
            "qa_pairs_per_context": qa_pairs_per_context,
            "answer_verification": USE_ANSWER_VERIFICATION and verification_model is not None,
            "total_pairs": len(qa_pairs),
            "total_api_calls": daily_request_count,
            "stats": stats
        },
        "data": qa_pairs
    }
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print("\n" + "="*60)
    print("AWS BEDROCK QA GENERATION COMPLETE (SINGLE API CALL MODE)")
    print("="*60)
    print(f"[✓] Model used: AWS Bedrock ({BEDROCK_MODEL})")
    print(f"[✓] Region: {AWS_REGION}")
    print(f"[✓] API mode: Single call (question + answer)")
    print(f"[✓] QA pairs per context: {qa_pairs_per_context}")
    print(f"[✓] Generated {len(qa_pairs)} instruction-response pairs")
    print(f"[✓] Total API calls: {daily_request_count}")
    print(f"[✓] Stats: {stats['verified']} verified, {stats['rejected']} rejected, {stats['duplicates']} duplicates, {stats['api_errors']} API errors")
    if stats['total_attempted'] > 0:
        print(f"[✓] Success rate: {(stats['verified']/stats['total_attempted']*100):.1f}%")
    print(f"[✓] Saved to: {OUTPUT_FILE}")
    print("="*60)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate QA pairs using AWS Bedrock API")
    parser.add_argument('--total', type=int, default=None, help='TOTAL number of QA pairs you want to generate')
    parser.add_argument('--pairs', type=int, default=None, help='Number of QA pairs per context')
    
    args = parser.parse_args()
    
    if args.total is not None:
        try:
            with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
                contexts = json.load(f)
            num_contexts = len(contexts)
            
            if num_contexts == 0:
                print("[!] No contexts found!")
                exit(1)
            
            pairs_per_context = int((args.total * 1.4) / num_contexts) + 1
            
            print(f"\n{'='*60}")
            print(f"TARGET: Generate {args.total} total QA pairs")
            print(f"Contexts available: {num_contexts}")
            print(f"Calculated: {pairs_per_context} QA pairs per context")
            print(f"{'='*60}\n")
            
            main(qa_pairs_per_context=pairs_per_context)
        except FileNotFoundError:
            print(f"[!] Error: Could not find {CONTEXT_FILE}")
            exit(1)
    else:
        main(qa_pairs_per_context=args.pairs)
