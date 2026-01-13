import json
from transformers import pipeline

# ======================
# CONFIG
# ======================
QA_FILE = "output/qa_dataset/qa_pairs.json"
OUTPUT_FILE = "output/qa_dataset/qa_with_answers.json"

MODEL_NAME = "google/flan-t5-small"  # fast + reliable on CPU
MAX_NEW_TOKENS = 64

# ======================
# LOAD DATA
# ======================
with open(QA_FILE, "r", encoding="utf-8") as f:
    qa_pairs = json.load(f)

print(f"[✓] Loaded {len(qa_pairs)} QA pairs")

# ======================
# LOAD MODEL
# ======================
qa_pipeline = pipeline(
    "text2text-generation",
    model=MODEL_NAME,
    tokenizer=MODEL_NAME,
    device=-1  # CPU
)

# ======================
# ANSWER GENERATION
# ======================
final_data = []

for i, item in enumerate(qa_pairs, 1):
    context = item["context"]
    question = item["question"]

    prompt = (
        "Answer the question using ONLY the given context.\n\n"
        f"Context:\n{context}\n\n"
        f"Question:\n{question}\n\n"
        "Answer:"
    )

    try:
        result = qa_pipeline(
            prompt,
            max_new_tokens=MAX_NEW_TOKENS,
            do_sample=False
        )[0]["generated_text"].strip()

        # Safety check: skip empty / hallucinated answers
        if len(result) < 3:
            continue

        final_data.append({
            "id": item["id"],
            "source_pdf": item.get("source_pdf"),
            "context": context,
            "question": question,
            "answer": result
        })

        print(f"[✓] Answered {i}/{len(qa_pairs)}")

    except Exception as e:
        print(f"[!] Skipped {i}: {e}")

# ======================
# SAVE
# ======================
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(final_data, f, indent=2, ensure_ascii=False)

print("=" * 50)
print(f"[✓] Final QA dataset size: {len(final_data)}")
print(f"[✓] Saved to {OUTPUT_FILE}")
print("=" * 50)
