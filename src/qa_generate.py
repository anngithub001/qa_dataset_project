import json
from transformers import pipeline

# ======================
# CONFIG
# ======================
CONTEXT_FILE = "output/contexts/contexts.json"
OUTPUT_FILE = "output/qa_dataset/qa_pairs.json"

MODEL_NAME = "google/flan-t5-small"
MAX_NEW_TOKENS = 64

# ======================
# LOAD CONTEXTS
# ======================
with open(CONTEXT_FILE, "r", encoding="utf-8") as f:
    contexts = json.load(f)

print(f"[✓] Loaded {len(contexts)} contexts")

# ======================
# LOAD MODEL
# ======================
qg = pipeline(
    "text2text-generation",
    model=MODEL_NAME,
    tokenizer=MODEL_NAME,
    device=-1
)

# ======================
# GENERATE 1 QUESTION PER CONTEXT
# ======================
qa_pairs = []

for i, item in enumerate(contexts, 1):
    context = item["context"]

    prompt = (
        "Generate ONE clear factual question that can be answered "
        "ONLY using the following context.\n\n"
        f"Context:\n{context}\n\n"
        "Question:"
    )

    try:
        result = qg(
            prompt,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False
        )[0]["generated_text"].strip()

        # Skip junk
        if len(result) < 10 or "?" not in result:
            continue

        qa_pairs.append({
            "id": item["id"],
            "source_pdf": item.get("source_pdf"),
            "context": context,
            "question": result
        })

        print(f"[✓] Generated QA {len(qa_pairs)}/{len(contexts)}")

    except Exception as e:
        print(f"[!] Skipped context {i}: {e}")

# ======================
# SAVE
# ======================
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(qa_pairs, f, indent=2, ensure_ascii=False)

print("=" * 60)
print(f"[✓] Final QA pairs: {len(qa_pairs)}")
print(f"[✓] Saved to {OUTPUT_FILE}")
print("=" * 60)
