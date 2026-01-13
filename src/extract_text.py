import os
from unstructured.partition.pdf import partition_pdf

PDF_DIR = "data/pdfs"
OUTPUT_DIR = "output/extracted_text"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def extract_text_from_pdf(pdf_path):
    elements = partition_pdf(
        filename=pdf_path,
        extract_images_in_pdf=False,
        infer_table_structure=True
    )
    text = "\n".join([el.text for el in elements if el.text])
    return text

def main():
    for file in os.listdir(PDF_DIR):
        if file.endswith(".pdf"):
            pdf_path = os.path.join(PDF_DIR, file)
            text = extract_text_from_pdf(pdf_path)

            output_file = file.replace(".pdf", ".txt")
            output_path = os.path.join(OUTPUT_DIR, output_file)

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(text)

            print(f"[✓] Extracted text from {file}")

if __name__ == "__main__":
    main()
