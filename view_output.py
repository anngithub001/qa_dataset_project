"""
Quick script to view the generated QA pairs
"""
import json

# Load the output file
with open('output/bonito_dataset/bonito_qa_pairs_improved.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print("=" * 80)
print("QA GENERATION RESULTS")
print("=" * 80)
print(f"Total QA pairs: {data['metadata']['total_pairs']}")
print(f"Model used: {data['metadata']['model_used']}")
print(f"QA pairs per context: {data['metadata']['qa_pairs_per_context']}")
print(f"Answer verification: {'Enabled' if data['metadata']['answer_verification'] else 'Disabled'}")
print(f"\nStatistics:")
print(f"  - Verified: {data['metadata']['stats']['verified']}")
print(f"  - Rejected: {data['metadata']['stats']['rejected']}")
print(f"  - Duplicates: {data['metadata']['stats']['duplicates']}")
print(f"  - Total attempted: {data['metadata']['stats']['total_attempted']}")

# Calculate success rate
success_rate = (data['metadata']['stats']['verified'] / data['metadata']['stats']['total_attempted']) * 100
print(f"\nSuccess rate: {success_rate:.1f}%")

print("\n" + "=" * 80)
print("FIRST 10 QA PAIRS")
print("=" * 80)

for i, pair in enumerate(data['data'][:10], 1):
    print(f"\n[{i}] ID: {pair['id']}")
    print(f"    Question: {pair['instruction']}")
    print(f"    Answer: {pair['response']}")
    print(f"    Quality Score: {pair['quality_score']:.3f}")
    print(f"    Verification Similarity: {pair.get('verification_similarity', 'N/A')}")
    print("-" * 80)

print(f"\n\nTotal pairs in file: {len(data['data'])}")
print(f"File saved at: output/bonito_dataset/bonito_qa_pairs_improved.json")
