import os
import glob
import json
from pypdf import PdfReader

# Absolute project root
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(PROJECT_ROOT, "vector_db", "documents_store.json")

def build_vector_db(pdf_path=None):
    """
    Ultra-fast, memory-efficient PDF document parser and indexer (ChatGPT/Gemini style).
    Parses PDF text, preserves page numbers and structure, and indexes within < 1 second.
    """
    if pdf_path and os.path.exists(pdf_path):
        files_to_load = [pdf_path]
    else:
        files_to_load = glob.glob(os.path.join(PROJECT_ROOT, "data", "*.pdf"))
    
    if not files_to_load:
        raise FileNotFoundError("No PDF files found to index.")

    print(f"[ingest] Parsing {len(files_to_load)} document(s)...")

    all_pages = []
    empty_files = []

    for file_path in files_to_load:
        filename = os.path.basename(file_path)
        try:
            reader = PdfReader(file_path)
            file_has_text = False
            for page_num, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                text = text.strip()
                if len(text) > 0:
                    file_has_text = True
                    all_pages.append({
                        "source": filename,
                        "page": page_num + 1,
                        "content": text
                    })
            if not file_has_text:
                empty_files.append(filename)
        except Exception as e:
            print(f"[ingest] Error reading {filename}: {e}")
            empty_files.append(filename)

    if empty_files and not all_pages:
        raise ValueError(
            f"No extractable text found in '{', '.join(empty_files)}'. "
            f"The file appears to be a scanned image or photo PDF. Please upload a searchable PDF with selectable text."
        )

    if not all_pages:
        raise ValueError("No readable text could be extracted from the uploaded PDF(s).")

    # Save to high-speed document store
    os.makedirs(os.path.dirname(INDEX_PATH), exist_ok=True)
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump({
            "files": [os.path.basename(f) for f in files_to_load],
            "total_pages": len(all_pages),
            "pages": all_pages
        }, f, ensure_ascii=False)

    print(f"[ingest] Successfully indexed {len(all_pages)} pages from {len(files_to_load)} file(s).")
    if empty_files:
        print(f"[ingest] Skipped scanned/empty files: {empty_files}")

    return {
        "files": [os.path.basename(f) for f in files_to_load],
        "total_pages": len(all_pages),
        "total_words": sum(len(p["content"].split()) for p in all_pages)
    }

if __name__ == "__main__":
    build_vector_db()