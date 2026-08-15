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

    # 2. Load documents
    for file in files_to_load:
        try:
            loader = PyPDFLoader(file)
            all_documents.extend(loader.load())
        except Exception as e:
            print(f"Error loading {file}: {e}")

    if not all_documents:
        raise ValueError("No content could be extracted from the uploaded PDF(s). The files may be scanned images or empty.")

    # 3. Split text into manageable chunks with better overlap for technical docs
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=600, 
        chunk_overlap=200,
        length_function=len,
        add_start_index=True,
    )
    docs = text_splitter.split_documents(all_documents)

    # 4. Initialize Embeddings (HuggingFace is efficient for local)
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

    # 5. Create and Save Vector Database (FAISS)
    vector_db = FAISS.from_documents(docs, embeddings)
    vector_db.save_local(os.path.join(PROJECT_ROOT, "vector_db", "faiss_index"))
    
    print(f"Successfully indexed {len(docs)} chunks from {len(files_to_load)} files.")

if __name__ == "__main__":
    build_vector_db()