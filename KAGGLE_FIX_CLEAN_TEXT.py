# Fix the clean_text function - proper escaping
with open('/kaggle/working/src/preprocess_improved.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find the clean_text function manually and replace it
# We'll do a simpler string replacement

# First, let's find where clean_text starts
start_idx = content.find('def clean_text(text):')
if start_idx == -1:
    print("✗ Could not find clean_text function")
else:
    # Find where the function ends (next def or class or end of indentation)
    lines = content.split('\n')
    func_start_line = None
    func_end_line = None
    
    for i, line in enumerate(lines):
        if 'def clean_text(text):' in line:
            func_start_line = i
        elif func_start_line is not None:
            # Function ends when we hit a line that's not indented (or another def)
            if line.strip() and not line.startswith(' ') and not line.startswith('\t'):
                func_end_line = i
                break
            # Or if we find return statement and next line is not indented
            if 'return text.strip()' in line:
                func_end_line = i + 1
                break
    
    if func_start_line is not None and func_end_line is not None:
        # Replace the function
        new_function = '''def clean_text(text):
    text = re.sub(r"\\n{2,}", "\\n", text)
    text = re.sub(r"\\[[0-9,\\s-]+\\]", "", text)   # remove citations
    text = re.sub(r"References.*", "", text, flags=re.I | re.S)
    return text.strip()'''
        
        # Rebuild the file
        new_lines = lines[:func_start_line] + new_function.split('\n') + lines[func_end_line:]
        new_content = '\n'.join(new_lines)
        
        with open('/kaggle/working/src/preprocess_improved.py', 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        print("✓ Function fixed!")
        print(f"  Replaced lines {func_start_line+1} to {func_end_line}")
    else:
        print("✗ Could not determine function boundaries")
        print(f"  Start line: {func_start_line}, End line: {func_end_line}")
