import os
import json
import re
import spacy
import tiktoken

# =========================
# CONFIG (YOU CONTROL SCALE HERE)
# =========================
INPUT_DIR = "output/extracted_text"
OUTPUT_DIR = "output/contexts"
OUTPUT_FILE = "contexts.json"

# 🔥 CONTEXT GRANULARITY CONTROLS
MAX_TOKENS = 300          # ↑ increased to preserve paragraph-level meaning
MAX_SENTENCES = 8         # ↑ increased to allow more sentences per chunk
OVERLAP_SENTENCES = 1     # 🔥 overlap (THIS increases context count)
PARAGRAPH_FIRST = True    # 🔥 NEW: Keep paragraphs whole when possible

# =========================
# LOAD NLP TOOLS
# =========================
nlp = spacy.load("en_core_web_sm")
tokenizer = tiktoken.get_encoding("cl100k_base")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# =========================
# CLEANING
# =========================
def clean_text(text):
    text = re.sub(r"\n{2,}", "\n", text)
    text = re.sub(r"\[[0-9,\-\s]+\]", "", text)   # remove citations
    text = re.sub(r"References.*", "", text, flags=re.I | re.S)
    return text.strip()

# =========================
# PARAGRAPH FILTER
# =========================
def is_reasonable_paragraph(p):
    if len(p) < 60:
        return False

    digit_ratio = sum(c.isdigit() for c in p) / max(len(p), 1)
    if digit_ratio > 0.35:
        return False

    return True

# =========================
# SENTENCE FILTER
# =========================
def is_valid_sentence(sent):
    doc = nlp(sent)
    return any(tok.pos_ == "VERB" for tok in doc)

# =========================
# TOKEN UTILS
# =========================
def token_len(text):
    return len(tokenizer.encode(text))

# =========================
# CHUNKING WITH OVERLAP (🔥 KEY PART)
# =========================
def build_chunks(sentences, paragraph_text=None):
    """
    Build chunks from sentences with semantic awareness.
    
    Args:
        sentences: List of sentences to chunk
        paragraph_text: Original paragraph text (for paragraph-first strategy)
    
    Returns:
        List of text chunks
    """
    chunks = []
    
    # 🔥 PARAGRAPH-FIRST STRATEGY: Keep whole paragraph if it fits
    if PARAGRAPH_FIRST and paragraph_text:
        para_tokens = token_len(paragraph_text)
        if para_tokens <= MAX_TOKENS:
            # Paragraph fits whole - preserve semantic meaning!
            chunks.append(paragraph_text)
            return chunks
        # Paragraph too large - need to split
    
    # Fall back to sentence-based chunking with overlap
    i = 0
    while i < len(sentences):
        current = []
        j = i

        while j < len(sentences):
            candidate = " ".join(current + [sentences[j]])

            if token_len(candidate) <= MAX_TOKENS and len(current) < MAX_SENTENCES:
                current.append(sentences[j])
                j += 1
            else:
                break

        if current:
            chunk_text = " ".join(current)
            # 🔥 FIX: Ensure chunk ends with complete sentence (not mid-sentence)
            # Check if last sentence is complete (ends with punctuation)
            if not chunk_text.rstrip().endswith(('.', '!', '?', ':', ';')):
                # If incomplete, try to include one more sentence if it fits
                if j < len(sentences):
                    next_candidate = chunk_text + " " + sentences[j]
                    if token_len(next_candidate) <= MAX_TOKENS * 1.2:  # Allow 20% overflow for complete sentences
                        chunk_text = next_candidate
                        j += 1
            
            chunks.append(chunk_text)

        # 🔥 OVERLAP LOGIC (THIS CONTROLS CONTEXT COUNT)
        i += max(1, len(current) - OVERLAP_SENTENCES)

    return chunks

# =========================
# MAIN PIPELINE
# =========================
def main():
    contexts = []
    ctx_id = 0

    for file in os.listdir(INPUT_DIR):
        if not file.endswith(".txt"):
            continue

        source_pdf = file.replace(".txt", ".pdf")

        with open(os.path.join(INPUT_DIR, file), "r", encoding="utf-8") as f:
            raw_text = f.read()

        cleaned = clean_text(raw_text)
        paragraphs = [p.strip() for p in cleaned.split("\n") if p.strip()]

        for para in paragraphs:
            if not is_reasonable_paragraph(para):
                continue

            doc = nlp(para)
            sentences = []

            for s in doc.sents:
                s = s.text.strip()
                if len(s) < 25:
                    continue
                if is_valid_sentence(s):
                    sentences.append(s)

            if not sentences:
                continue

            # 🔥 Pass paragraph text for paragraph-first strategy
            chunks = build_chunks(sentences, paragraph_text=para)

            for chunk in chunks:
                contexts.append({
                    "id": ctx_id,
                    "source_pdf": source_pdf,
                    "context": chunk
                })
                ctx_id += 1

    with open(os.path.join(OUTPUT_DIR, OUTPUT_FILE), "w", encoding="utf-8") as f:
        json.dump(contexts, f, indent=2, ensure_ascii=False)

    print("=" * 60)
    print(f"[✓] Contexts generated: {len(contexts)}")
    print(f"[✓] Saved to {OUTPUT_DIR}/{OUTPUT_FILE}")
    print("=" * 60)

# =========================
# ENTRY
# =========================
if __name__ == "__main__":
    main()
