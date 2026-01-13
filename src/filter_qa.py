import json
from pathlib import Path

INPUT_FILE = "output/qa_with_answers.json"
OUTPUT_FILE = "output/final_qa_dataset.json"
CONFIDENCE_THRESHOLD = 0.4


def main():
    print("[*] Loading QA pairs...")
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        qa_pairs = json.load(f)

    print(f"[*] Total QA pairs before filtering: {len(qa_pairs)}")

    filtered = [
        qa for qa in qa_pairs
        if qa.get("confidence", 0) >= CONFIDENCE_THRESHOLD
    ]

    print(f"[✓] QA pairs after filtering: {len(filtered)}")

    Path("output").mkdir(exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(filtered, f, indent=2, ensure_ascii=False)

    print(f"[✓] Saved final dataset to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
