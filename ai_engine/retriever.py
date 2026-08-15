import os
import json
import re
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import StrOutputParser
from ai_engine.prompts import get_analytics_prompt

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_PATH = os.path.join(PROJECT_ROOT, "vector_db", "documents_store.json")

load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

def _get_llm(model_name="llama-3.3-70b-versatile"):
    """Prefer Groq when GROQ_API_KEY is set; otherwise Gemini."""
    if os.getenv("GROQ_API_KEY"):
        return ChatGroq(model=model_name, temperature=0.2)
    return ChatGoogleGenerativeAI(model="gemini-pro", temperature=0.2)

def _retrieve_context(user_query, pages, max_char_limit=24000):
    """
    Selects the most relevant pages within a strict token budget (~6,000 tokens / 24,000 chars)
    to guarantee zero Groq TPM rate limits and maximum analytical accuracy.
    """
    total_chars = sum(len(p["content"]) for p in pages)
    
    # If total document is already within token budget, send it all
    if total_chars <= max_char_limit:
        formatted = []
        for p in pages:
            formatted.append(f"[{p['source']} | Page {p['page']}]:\n{p['content']}")
        return "\n\n---\n\n".join(formatted)

    # Keyword scoring for topic relevance
    words = re.findall(r'\w+', user_query.lower())
    # Filter common stop words
    stop_words = {'what', 'are', 'the', 'is', 'in', 'this', 'that', 'with', 'from', 'about', 'and', 'for', 'how'}
    keywords = [w for w in words if len(w) > 2 and w not in stop_words]

    scored_pages = []
    for p in pages:
        content_lower = p["content"].lower()
        if keywords:
            score = sum(content_lower.count(k) * 2 for k in keywords)
        else:
            score = 1
        scored_pages.append((score, p))

    # Sort descending by relevance score
    scored_pages.sort(key=lambda x: x[0], reverse=True)
    
    # Pick pages until we hit character budget
    selected = []
    current_len = 0
    for _, p in scored_pages:
        p_len = len(p["content"])
        if current_len + p_len <= max_char_limit or not selected:
            selected.append(p)
            current_len += p_len
        if current_len >= max_char_limit:
            break

    # Re-order by document page sequence for natural flow
    selected.sort(key=lambda x: (x["source"], x["page"]))
    
    formatted = []
    for p in selected:
        formatted.append(f"[{p['source']} | Page {p['page']}]:\n{p['content']}")
    return "\n\n---\n\n".join(formatted)

def query_analytics_gpt(user_query):
    # 1. Load document store
    if not os.path.exists(INDEX_PATH):
        return "⚠️ Vector database not found. Please upload a document first to initialize the analysis engine."

    try:
        with open(INDEX_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            pages = data.get("pages", [])
        if not pages:
            return "⚠️ No readable content found in the loaded document."
    except Exception as e:
        print(f"[retriever] Document store load error: {e}")
        return "⚠️ Failed to load document. Please try re-uploading the file."

    # 2. Retrieve relevant context safely under TPM limits
    context = _retrieve_context(user_query, pages)

    # 3. Setup prompt
    template = get_analytics_prompt()
    qa_prompt = PromptTemplate.from_template(template)

    # 4. Try primary model (llama-3.3-70b), with automatic fallback to llama-3.1-8b if rate limited
    for model_name in ["llama-3.3-70b-versatile", "llama-3.1-8b-instant"]:
        try:
            llm = _get_llm(model_name)
            qa_chain = qa_prompt | llm | StrOutputParser()
            result = qa_chain.invoke({"context": context, "question": user_query})
            return result
        except Exception as e:
            err_str = str(e)
            print(f"[retriever] Model {model_name} error: {err_str}")
            if "413" in err_str or "rate_limit" in err_str.lower() or "tpm" in err_str.lower():
                # Fallback to high-throughput model
                continue
            return f"⚠️ Analysis failed: {err_str}"

    return "⚠️ Analysis failed due to rate limits. Please try again in a few seconds."

if __name__ == "__main__":
    query = "What are the key findings in the report?"
    print(f"User: {query}\n")
    response = query_analytics_gpt(query)
    print(f"AI: {response}")