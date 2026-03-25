"""Check the local QA pairs file"""
import json
import os

file_path = 'output/bonito_dataset/bonito_qa_pairs_improved.json'

if os.path.exists(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    print("=" * 80)
    print("LOCAL FILE STATUS")
    print("=" * 80)
    print(f"[OK] File exists: {file_path}")
    print(f"[OK] Total QA pairs: {data['metadata']['total_pairs']}")
    print(f"[OK] Model used: {data['metadata']['model_used']}")
    print(f"[OK] Answer verification: {'Enabled' if data['metadata']['answer_verification'] else 'Disabled'}")
    
    stats = data['metadata']['stats']
    success_rate = (stats['verified'] / stats['total_attempted']) * 100
    
    print(f"\nStatistics:")
    print(f"  - Verified: {stats['verified']}")
    print(f"  - Rejected: {stats['rejected']}")
    print(f"  - Duplicates: {stats['duplicates']}")
    print(f"  - Total attempted: {stats['total_attempted']}")
    print(f"  - Success rate: {success_rate:.1f}%")
    
    print(f"\n[OK] You have {data['metadata']['total_pairs']} QA pairs ready to use!")
    print(f"[OK] File location: {file_path}")
    
else:
    print("✗ File not found!")
    print("You need to either:")
    print("  1. Re-generate in Kaggle")
    print("  2. Download from a previous Kaggle session")
