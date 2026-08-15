import os
import glob
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings

# Absolute project root so paths work regardless of cwd (e.g. on Render)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def build_vector_db(pdf_path=None):
    """
    Builds or updates the FAISS vector database.
    If pdf_path is provided, it processes only that file.
    Otherwise, it scans the entire 'data/' directory for PDFs.
    """
    all_documents = []
    
    # 1. Identify files to load
    if pdf_path and os.path.exists(pdf_path):
        files_to_load = [pdf_path]
    else:
        # Scan data directory for all PDFs
        files_to_load = glob.glob(os.path.join(PROJECT_ROOT, "data", "*.pdf"))
    
    if not files_to_load:
        raise FileNotFoundError(f"No PDF files found to index in {os.path.join(PROJECT_ROOT, 'data')}")

    print(f"Indexing {len(files_to_load)} document(s): {files_to_load}")

    # 2. Load documents with per-file validation
    empty_files = []
    for file in files_to_load:
        file_basename = os.path.basename(file)
        try:
            loader = PyPDFLoader(file)
            docs = loader.load()
            # Filter and verify actual text content
            text_len = sum(len(d.page_content.strip()) for d in docs)
            if text_len < 10:
                empty_files.append(file_basename)
            else:
                # Filter out completely blank pages
                valid_docs = [d for d in docs if len(d.page_content.strip()) > 0]
                all_documents.extend(valid_docs)
        except Exception as e:
            print(f"Error loading {file}: {e}")
            empty_files.append(file_basename)

    if empty_files and not all_documents:
        raise ValueError(
            f"No extractable text found in '{', '.join(empty_files)}'. "
            f"The file appears to be a scanned image or photo PDF. Please upload a searchable PDF with selectable text."
        )

    if not all_documents:
        raise ValueError("No readable text could be extracted from the uploaded document(s).")

    # 3. Split text into manageable chunks with good context overlap
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000, 
        chunk_overlap=250,
        length_function=len,
        add_start_index=True,
    )
    docs = text_splitter.split_documents(all_documents)

    # 4. Initialize Embeddings
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    # 5. Create and Save Vector Database (FAISS)
    vector_db_dir = os.path.join(PROJECT_ROOT, "vector_db", "faiss_index")
    os.makedirs(os.path.dirname(vector_db_dir), exist_ok=True)
    vector_db = FAISS.from_documents(docs, embeddings)
    vector_db.save_local(vector_db_dir)
    
    print(f"Successfully indexed {len(docs)} chunks from {len(files_to_load)} file(s).")
    if empty_files:
        print(f"Note: Some files had no text and were skipped: {empty_files}")

if __name__ == "__main__":
    build_vector_db()