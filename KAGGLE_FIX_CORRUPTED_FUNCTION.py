# Fix the corrupted clean_text function
with open('/kaggle/working/src/preprocess_improved.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# The function is corrupted:
# Line 63: has the citation removal (but with wrong escaping)
# Line 64-65: broken fragments of the newline replacement
# Line 66: duplicate of line 63
# Line 67: References removal (correct)
# Line 68: return (correct)

# Fix: Replace lines 63-66 with correct code
# Line indices are 0-based, so line 63 is index 62

new_lines = lines[:62]  # Keep everything before the function body

# Add the correct function body
new_lines.append('    text = re.sub(r"\\n{2,}", "\\n", text)\n')
new_lines.append('    text = re.sub(r"\\[[0-9,\\s-]+\\]", "", text)   # remove citations\n')
# Skip the broken lines 64-65 and duplicate line 66
# Continue from line 67
new_lines.extend(lines[67:])  # Keep everything after line 67

# Write back
with open('/kaggle/working/src/preprocess_improved.py', 'w', encoding='utf-8') as f:
    f.writelines(new_lines)

print("✓ Fixed the corrupted function!")
print("  - Removed broken lines 64-65")
print("  - Removed duplicate line 66")
print("  - Fixed line 63 with correct newline replacement")
