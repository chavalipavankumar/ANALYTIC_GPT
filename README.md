# AnalyticsGPT

AnalyticsGPT is a powerful Retrieval-Augmented Generation (RAG) application that allows users to upload multiple documents (PDFs) and perform intelligent search, question-answering, and data analysis using cutting-edge Large Language Models (LLMs). The application features a dynamic drag-and-drop user interface and a robust backend processing pipeline for seamless document ingestion and retrieval.

## 👥 Developed By
* **C.Pavan Kumar**
* **P.Subramanyam**
* **B.Sadiq**
* **G.Sreenivas Reddy**

## ✨ Features
* **Multi-File Document Upload:** Seamless drag-and-drop UI with real-time indexing feedback for uploading and processing PDFs.
* **Intelligent Document Analysis:** Context-aware responses generated based on the contents of the uploaded documents.
* **Optimized RAG Pipeline:** Efficient document ingestion and chunking using LangChain.
* **Vector Database:** High-performance similarity search using FAISS.
* **Advanced LLMs:** Integration with Groq API (Llama 3) for fast inferences and Google Gemini as a fallback.
* **Chat History Persistence:** Saves conversational context locally using SQLite for continuous interactions.

## 🛠️ Technologies Used
### Frontend
* **React 19**
* **Vite**
* **Axios** (for API communication)

### Backend & AI Engine
* **Python 3**
* **FastAPI** (REST API framework)
* **Uvicorn** (ASGI server)
* **LangChain** (RAG pipeline orchestration)
* **FAISS** (Local Vector Database)
* **HuggingFace** (Embeddings)
* **Groq API / Google GenAI API** (LLMs)
* **SQLite** (Chat History Database)

## ⚙️ Requirements & Prerequisites
Before running the project, ensure you have the following installed:
* [Node.js](https://nodejs.org/) (v18 or higher recommended)
* [Python](https://www.python.org/) (v3.9 or higher)
* API Keys for Groq or Google Gemini

## 🚀 Usage & Setup Instructions

### 1. Clone the Repository
```bash
git clone <repository_url>
cd AnalyticsGPT
```

### 2. Environment Configuration
Create a `.env` file in the root directory based on `.env.example`:
```bash
cp .env.example .env
```
Fill in the `.env` file with your valid API keys:
```env
GROQ_API_KEY=your_groq_api_key_here
# GOOGLE_API_KEY=your_gemini_api_key_here (optional fallback)
```

### 3. Backend Setup
Navigate to the root directory and set up the Python virtual environment:
```bash
# Create a virtual environment
python -m venv venv

# Activate the virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate

# Install the backend dependencies
cd backend
pip install -r requirements.txt
```

### 4. Frontend Setup
Open a new terminal window and navigate to the frontend directory:
```bash
cd frontend

# Install Node.js dependencies
npm install
```

### 5. Running the Application
To run the application, you need to start both the backend and frontend servers.

**Start the Backend Server (FastAPI):**
```bash
# In the backend directory with the virtual environment activated
uvicorn main:app --reload --port 8000
```
*The backend API will be running at `http://localhost:8000` (or the port specified in your console).*

**Start the Frontend Server (Vite/React):**
```bash
# In the frontend directory
npm run dev
```
*The React app will be running at `http://localhost:5173` (or the port specified by Vite).*

### 6. Using the Application
1. Open your browser and navigate to the frontend URL (e.g., `http://localhost:5173`).
2. Drag and drop your PDF documents into the upload area.
3. Wait for the documents to be ingested and indexed.
4. Start chatting with AnalyticsGPT to analyze the content of your documents!

## 📁 Project Structure
* `/frontend`: React application, UI components, and Vite configuration.
* `/backend`: FastAPI application, API routes (`routes.py`), database setup (`database.py`), and main server configuration (`main.py`).
* `/ai_engine`: RAG logic including vector database management (`vector_db`), retriever logic (`retriever.py`), document ingestion (`ingest.py`), and prompt templates.
* `/data`: Directory where uploaded documents are stored before processing.

---
*Built with modern web technologies to empower document analysis.*
