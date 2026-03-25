"""
Calculate how many PDFs are needed for 10,000 QA pairs
"""
import json
import os

# Load current contexts
contexts_file = 'output/contexts/contexts.json'
if os.path.exists(contexts_file):
    with open(contexts_file, 'r', encoding='utf-8') as f:
        contexts = json.load(f)
    
    # Count PDFs
    pdfs = {}
    for item in contexts:
        pdf = item.get('source_pdf', 'unknown')
        pdfs[pdf] = pdfs.get(pdf, 0) + 1
    
    current_pdfs = len(pdfs)
    current_contexts = len(contexts)
    avg_contexts_per_pdf = current_contexts / current_pdfs if current_pdfs > 0 else 0
    
    print("=" * 80)
    print("CURRENT SETUP ANALYSIS")
    print("=" * 80)
    print(f"Current PDFs: {current_pdfs}")
    print(f"Current contexts: {current_contexts}")
    print(f"Average contexts per PDF: {avg_contexts_per_pdf:.1f}")
    
    # Latest run statistics (from Kaggle output)
    latest_qa_pairs = 483  # From latest Kaggle run
    latest_success_rate = 0.376  # 37.6%
    qa_pairs_per_context_generated = 9  # From metadata
    
    # Calculate actual pairs per context (after filtering)
    actual_pairs_per_context = latest_qa_pairs / current_contexts
    
    print(f"\nLatest run statistics:")
    print(f"  QA pairs generated: {latest_qa_pairs}")
    print(f"  Success rate: {latest_success_rate * 100:.1f}%")
    print(f"  QA pairs per context (generated): {qa_pairs_per_context_generated}")
    print(f"  QA pairs per context (after filtering): {actual_pairs_per_context:.2f}")
    
    print("\n" + "=" * 80)
    print("CALCULATION FOR 10,000 QA PAIRS")
    print("=" * 80)
    
    target_qa_pairs = 10000
    
    # Method 1: Based on success rate
    print("\nMethod 1: Based on success rate (37.6%)")
    attempted_pairs_needed = target_qa_pairs / latest_success_rate
    contexts_needed = attempted_pairs_needed / qa_pairs_per_context_generated
    pdfs_needed = contexts_needed / avg_contexts_per_pdf if avg_contexts_per_pdf > 0 else 0
    
    print(f"  Target QA pairs: {target_qa_pairs:,}")
    print(f"  Attempted pairs needed: {attempted_pairs_needed:,.0f}")
    print(f"  Contexts needed: {contexts_needed:,.0f}")
    print(f"  PDFs needed: {pdfs_needed:.1f}")
    print(f"  Additional PDFs: {max(0, pdfs_needed - current_pdfs):.1f}")
    
    # Method 2: Based on actual pairs per context
    print("\nMethod 2: Based on actual pairs per context (after filtering)")
    contexts_needed_method2 = target_qa_pairs / actual_pairs_per_context
    pdfs_needed_method2 = contexts_needed_method2 / avg_contexts_per_pdf if avg_contexts_per_pdf > 0 else 0
    
    print(f"  Target QA pairs: {target_qa_pairs:,}")
    print(f"  Contexts needed: {contexts_needed_method2:,.0f}")
    print(f"  PDFs needed: {pdfs_needed_method2:.1f}")
    print(f"  Additional PDFs: {max(0, pdfs_needed_method2 - current_pdfs):.1f}")
    
    # Recommended (average of both methods)
    recommended_pdfs = (pdfs_needed + pdfs_needed_method2) / 2
    recommended_additional = max(0, recommended_pdfs - current_pdfs)
    
    print("\n" + "=" * 80)
    print("RECOMMENDATION")
    print("=" * 80)
    print(f"Recommended PDFs: {recommended_pdfs:.0f} total")
    print(f"Current PDFs: {current_pdfs}")
    print(f"Additional PDFs needed: {recommended_additional:.0f}")
    print(f"\nNote: This assumes similar PDF quality and size to current PDFs")
    
    # Time estimate
    print("\n" + "=" * 80)
    print("TIME ESTIMATE")
    print("=" * 80")
    time_per_context = 30  # seconds (with GPU)
    total_time_seconds = contexts_needed * time_per_context
    total_time_hours = total_time_seconds / 3600
    
    print(f"Estimated time (with GPU): {total_time_hours:.1f} hours")
    print(f"Estimated time: {total_time_hours / 24:.1f} days (if running continuously)")
    
    # Alternative: Increase QA pairs per context
    print("\n" + "=" * 80)
    print("ALTERNATIVE: INCREASE QA PAIRS PER CONTEXT")
    print("=" * 80)
    for qa_per_ctx in [12, 15, 18]:
        contexts_needed_alt = target_qa_pairs / (qa_per_ctx * latest_success_rate)
        pdfs_needed_alt = contexts_needed_alt / avg_contexts_per_pdf if avg_contexts_per_pdf > 0 else 0
        print(f"\nIf QA pairs per context = {qa_per_ctx}:")
        print(f"  Contexts needed: {contexts_needed_alt:,.0f}")
        print(f"  PDFs needed: {pdfs_needed_alt:.1f}")
        print(f"  Additional PDFs: {max(0, pdfs_needed_alt - current_pdfs):.1f}")
    
else:
    print("Contexts file not found! Run preprocessing first.")
