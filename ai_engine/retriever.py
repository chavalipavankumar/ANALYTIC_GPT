# ai_engine/retriever.py
import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.prompts import PromptTemplate  
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from ai_engine.prompts import get_analytics_prompt

# Compute project root (parent of ai_engine/)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Load API Key (from PROJECT_ROOT/.env if it exists; on Render, env vars are set directly)
load_dotenv(os.path.join(PROJECT_ROOT, ".env"))

def format_docs(docs):
    formatted = []
    for doc in docs:
        source = os.path.basename(doc.metadata.get("source", "Document"))
        page = doc.metadata.get("page", 0) + 1
        formatted.append(f"[{source} - Page {page}]:\n{doc.page_content.strip()}")
    return "\n\n---\n\n".join(formatted)


def _get_llm():
    """Prefer Groq when GROQ_API_KEY is set; otherwise Google Gemini."""
    if os.getenv("GROQ_API_KEY"):
        model = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        return ChatGroq(model=model, temperature=0.2)
    return ChatGoogleGenerativeAI(model="gemini-pro", temperature=0.2)


def query_analytics_gpt(user_query):
    # 1. Load the existing Vector Database
    try:
        embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        # Ensure the index directory exists
        if not os.path.exists(os.path.join(PROJECT_ROOT, 'vector_db', 'faiss_index')):
            return "⚠️ Vector database not found. Please upload a document first to initialize the analysis engine."
            
        vector_db = FAISS.load_local(os.path.join(PROJECT_ROOT, 'vector_db', 'faiss_index'), embeddings, allow_dangerous_deserialization=True)
    except Exception as e:
        print(f"[retriever] Index load error: {e}")
        return "⚠️ Failed to load report index. Please try re-uploading the document."

    # 2. LLM (Groq if GROQ_API_KEY, else Gemini)
    llm = _get_llm()

    # 3. Setup the Prompt
    template = get_analytics_prompt()
    QA_CHAIN_PROMPT = PromptTemplate.from_template(template)

    # 4. Setup Retriever - MMR (Maximal Marginal Relevance) for high diversity and multi-page coverage
    retriever = vector_db.as_retriever(
        search_type="mmr",
        search_kwargs={"k": 20, "fetch_k": 50, "lambda_mult": 0.7}
    )

    # 5. The Modern LCEL Chain
    qa_chain = (
        {"context": retriever | format_docs, "question": RunnablePassthrough()}
        | QA_CHAIN_PROMPT
        | llm
        | StrOutputParser()
    )

    # 6. Run the query
    try:
        result = qa_chain.invoke(user_query)
        return result
    except Exception as e:
        print(f"[retriever] Chain invocation error: {e}")
        return f"⚠️ Analysis failed: {str(e)}"

if __name__ == "__main__":
    query = "What are the key findings in the report?"
    print(f"User: {query}\n")
    response = query_analytics_gpt(query)
    print(f"AI: {response}")