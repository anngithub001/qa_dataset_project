import json
import hashlib

INPUT_FILE = "output/qa_dataset/qa_with_answers.json"
OUTPUT_FILE = "output/qa_dataset/final_qa_dataset.json"

with open(INPUT_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

seen = set()
final_data = []

for item in data:
    # Normalize
    context = item["context"].strip().lower()
    answer = item["answer"].strip().lower()

    # Create stable hash
    key = hashlib.md5((context + "||" + answer).encode()).hexdigest()

    if key in seen:
        continue

    seen.add(key)
    final_data.append(item)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(final_data, f, indent=2, ensure_ascii=False)

print("=" * 50)
print(f"Original QA pairs : {len(data)}")
print(f"After deduplication: {len(final_data)}")
print(f"Saved to {OUTPUT_FILE}")
print("=" * 50)
