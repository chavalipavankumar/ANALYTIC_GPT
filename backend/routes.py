# backend/routes.py
import sys
import os
import shutil
from fastapi import APIRouter, HTTPException, BackgroundTasks, UploadFile, File
from pydantic import BaseModel

# Allow importing from the project root (ai_engine package)
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_engine.retriever import query_analytics_gpt
from ai_engine.ingest import build_vector_db
from backend.database import save_message, get_history, clear_history

# Track the currently loaded document name and stats
_current_doc: str = "No document loaded"
_doc_stats: dict = {"total_pages": 0, "total_words": 0}

router = APIRouter()



# ── Request / Response Models ────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str


class IngestResponse(BaseModel):
    status: str
    message: str


# ── AI Ask Endpoint ──────────────────────────────────────────────────────────

@router.post("/api/ask")
def ask_ai(request: QueryRequest):
    """
    Accepts a natural-language question, runs the RAG pipeline,
    saves the Q&A to history, and returns the AI answer.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        print(f"[routes] Received question: {request.question}")
        answer = query_analytics_gpt(request.question)

        # Persist to SQLite
        save_message(request.question, answer)

        return {
            "status": "success",
            "question": request.question,
            "answer": answer,
        }
    except FileNotFoundError:
        raise HTTPException(
            status_code=503,
            detail="Vector database not found. Please run /api/ingest first to build the index.",
        )
    except Exception as e:
        print(f"[routes] Error in ask_ai: {e}")
        raise HTTPException(status_code=500, detail="AI engine failed to process the request.")


# ── Chat History Endpoints ───────────────────────────────────────────────────

@router.get("/api/history")
def fetch_history():
    """Return the last 20 Q&A pairs from the database."""
    try:
        history = get_history(limit=20)
        return {"status": "success", "history": history}
    except Exception as e:
        print(f"[routes] Error fetching history: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve history.")


@router.delete("/api/history")
def delete_history():
    """Clear all chat history from the database."""
    try:
        clear_history()
        return {"status": "success", "message": "Chat history cleared."}
    except Exception as e:
        print(f"[routes] Error clearing history: {e}")
        raise HTTPException(status_code=500, detail="Failed to clear history.")


# ── Vector DB Ingest Endpoint ────────────────────────────────────────────────

@router.post("/api/ingest", response_model=IngestResponse)
def ingest_documents(background_tasks: BackgroundTasks):
    """
    Triggers a rebuild of the FAISS vector database from the source PDF.
    Runs in the background so the response is immediate.
    """
    try:
        background_tasks.add_task(build_vector_db)
        return {
            "status": "success",
            "message": "Ingestion started in the background. The vector database will be ready shortly.",
        }
    except Exception as e:
        print(f"[routes] Error starting ingestion: {e}")
        raise HTTPException(status_code=500, detail="Failed to start document ingestion.")


# ── PDF Upload Endpoint (Bulk) ────────────────────────────────────────────────
@router.post("/api/upload")
async def upload_pdfs(files: list[UploadFile] = File(...)):
    """
    Accepts PDF upload(s), cleans previous session files, saves new files to data/,
    and rebuilds the FAISS vector DB for the new project.
    """
    global _current_doc
    
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, "data")
    index_dir = os.path.join(project_root, "vector_db", "faiss_index")
    os.makedirs(data_dir, exist_ok=True)

    # Clean old files from previous sessions
    try:
        if os.path.exists(data_dir):
            for f in os.listdir(data_dir):
                if f.lower().endswith(".pdf"):
                    try:
                        os.remove(os.path.join(data_dir, f))
                    except Exception:
                        pass
    except Exception as e:
        print(f"[routes] Cleanup warning: {e}")

    saved_files = []
    errors = []

    for file in files:
        if not file.filename.lower().endswith(".pdf"):
            errors.append(f"{file.filename}: Only PDF supported")
            continue

        save_path = os.path.join(data_dir, file.filename)
        try:
            with open(save_path, "wb") as f:
                shutil.copyfileobj(file.file, f)
            saved_files.append(file.filename)
        except Exception as e:
            errors.append(f"{file.filename}: {str(e)}")
        finally:
            await file.close()

    if not saved_files:
        raise HTTPException(status_code=400, detail=f"No valid PDFs uploaded. Errors: {', '.join(errors)}")

    # Rebuild vector DB from the newly uploaded PDFs
    global _doc_stats
    try:
        stats = build_vector_db()
        _doc_stats = stats
        _current_doc = saved_files[-1] if len(saved_files) == 1 else f"{len(saved_files)} files loaded"
    except Exception as e:
        import traceback
        print(f"[routes] Ingest error: {e}")
        traceback.print_exc()
        # Clean up failed files
        for f in saved_files:
            fp = os.path.join(data_dir, f)
            if os.path.exists(fp):
                try: os.remove(fp)
                except: pass
        raise HTTPException(status_code=400, detail=str(e))

    total_pages = _doc_stats.get("total_pages", 0)
    total_words = _doc_stats.get("total_words", 0)

    return {
        "status": "success",
        "filenames": saved_files,
        "total_pages": total_pages,
        "total_words": total_words,
        "message": f"Successfully indexed {total_pages} page(s) ({total_words:,} words). Ready for analysis.",
        "errors": errors
    }


@router.delete("/api/clear-docs")
def clear_documents():
    """Removes all PDFs from the data directory and clears the document store."""
    global _current_doc, _doc_stats
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(project_root, "data")
    index_file = os.path.join(project_root, "vector_db", "documents_store.json")

    try:
        # Clear data directory
        if os.path.exists(data_dir):
            for f in os.listdir(data_dir):
                if f.lower().endswith(".pdf"):
                    try:
                        os.remove(os.path.join(data_dir, f))
                    except:
                        pass
        
        # Clear document store
        if os.path.exists(index_file):
            try:
                os.remove(index_file)
            except:
                pass
        
        _current_doc = "No document loaded"
        _doc_stats = {"total_pages": 0, "total_words": 0}
        return {"status": "success", "message": "Project library cleared."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to clear library: {e}")


@router.get("/api/current-doc")
def get_current_doc():
    """Return the name and stats of the currently loaded document."""
    return {
        "status": "success",
        "filename": _current_doc,
        "total_pages": _doc_stats.get("total_pages", 0),
        "total_words": _doc_stats.get("total_words", 0)
    }
