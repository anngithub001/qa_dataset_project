import json
from tqdm import tqdm
import argparse

# =========================
# CONFIG
# =========================
INPUT_FILE = "output/qa_with_answers.json"
OUTPUT_FILE = "output/qa_filtered.json"
DEFAULT_CONFIDENCE_THRESHOLD = 0.3


def load_qa_pairs():
    """Load QA pairs with answers and confidence scores."""
    print("[*] Loading QA pairs with answers...")
    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def filter_by_confidence(qa_pairs, confidence_threshold):
    """
    Filter QA pairs based on confidence threshold.
    
    Args:
        qa_pairs: List of QA pairs with confidence scores
        confidence_threshold: Minimum confidence score to keep
        
    Returns:
        Filtered QA pairs and statistics
    """
    filtered_pairs = []
    total_pairs = len(qa_pairs)
    
    print(f"[*] Filtering QA pairs with confidence threshold: {confidence_threshold}")
    
    for item in tqdm(qa_pairs):
        if "confidence" in item and item["confidence"] >= confidence_threshold:
            filtered_pairs.append(item)
    
    stats = {
        "total_pairs": total_pairs,
        "filtered_pairs": len(filtered_pairs),
        "removed_pairs": total_pairs - len(filtered_pairs),
        "retention_rate": len(filtered_pairs) / total_pairs * 100 if total_pairs > 0 else 0,
        "confidence_threshold": confidence_threshold
    }
    
    return filtered_pairs, stats


def calculate_confidence_statistics(qa_pairs):
    """Calculate statistics about confidence scores."""
    if not qa_pairs:
        return {}
    
    confidences = [item.get("confidence", 0) for item in qa_pairs if "confidence" in item]
    
    if not confidences:
        return {}
    
    return {
        "min_confidence": min(confidences),
        "max_confidence": max(confidences),
        "mean_confidence": sum(confidences) / len(confidences),
        "median_confidence": sorted(confidences)[len(confidences) // 2]
    }


def save_results(filtered_pairs, stats):
    """Save filtered QA pairs and statistics."""
    print(f"[*] Saving filtered results to {OUTPUT_FILE}...")
    
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(filtered_pairs, f, indent=2, ensure_ascii=False)
    
    print("\n" + "="*60)
    print("QUALITY FILTERING STATISTICS")
    print("="*60)
    print(f"Total QA pairs: {stats['total_pairs']}")
    print(f"Filtered QA pairs: {stats['filtered_pairs']}")
    print(f"Removed QA pairs: {stats['removed_pairs']}")
    print(f"Retention rate: {stats['retention_rate']:.2f}%")
    print(f"Confidence threshold: {stats['confidence_threshold']}")
    
    if 'confidence_stats' in stats:
        conf_stats = stats['confidence_stats']
        print("\nConfidence Score Statistics:")
        print(f"  Min: {conf_stats.get('min_confidence', 0):.4f}")
        print(f"  Max: {conf_stats.get('max_confidence', 0):.4f}")
        print(f"  Mean: {conf_stats.get('mean_confidence', 0):.4f}")
        print(f"  Median: {conf_stats.get('median_confidence', 0):.4f}")
    
    print("="*60)
    print(f"[✓] Saved {len(filtered_pairs)} filtered QA pairs to {OUTPUT_FILE}")


def main():
    parser = argparse.ArgumentParser(description="Filter QA pairs based on confidence threshold")
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_CONFIDENCE_THRESHOLD,
        help=f"Confidence threshold (default: {DEFAULT_CONFIDENCE_THRESHOLD})"
    )
    parser.add_argument(
        "--stats-only",
        action="store_true",
        help="Only show statistics without filtering"
    )
    
    args = parser.parse_args()
    
    # Load QA pairs
    qa_pairs = load_qa_pairs()
    
    if not qa_pairs:
        print("[!] No QA pairs found in input file!")
        return
    
    # Calculate and display statistics
    conf_stats = calculate_confidence_statistics(qa_pairs)
    print("\n" + "="*60)
    print("CURRENT DATASET STATISTICS")
    print("="*60)
    print(f"Total QA pairs: {len(qa_pairs)}")
    if conf_stats:
        print(f"Min confidence: {conf_stats['min_confidence']:.4f}")
        print(f"Max confidence: {conf_stats['max_confidence']:.4f}")
        print(f"Mean confidence: {conf_stats['mean_confidence']:.4f}")
        print(f"Median confidence: {conf_stats['median_confidence']:.4f}")
    print("="*60 + "\n")
    
    if args.stats_only:
        return
    
    # Filter by confidence
    filtered_pairs, stats = filter_by_confidence(qa_pairs, args.threshold)
    
    # Add confidence statistics to stats
    stats['confidence_stats'] = conf_stats
    
    # Save results
    save_results(filtered_pairs, stats)


if __name__ == "__main__":
    main()
