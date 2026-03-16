# RFP RAG Assistant

An AI-powered Retrieval-Augmented Generation (RAG) pipeline that ingests technical RFP/RFQ/RFI documents and helps draft competitive proposal responses. Built from real-world experience writing and winning federal contract proposals.

## Why This Exists

Writing technical responses to government RFPs is slow, repetitive, and high-stakes. Teams spend weeks re-answering questions they've addressed before, digging through past proposals for reusable language, and ensuring compliance with solicitation requirements.

This tool changes that workflow. Drop your past proposals, whitepapers, technical volumes, and compliance documents into the pipeline. When a new RFP arrives, ask questions in natural language and get draft responses grounded in your organization's actual experience and technical capabilities.

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                     CLI Interface                    │
│              (query, ingest, configure)              │
└──────────────────────┬──────────────────────────────┘
                       │
         ┌─────────────┴─────────────┐
         │       RAG Retriever       │
         │  query → context → prompt │
         └─────┬───────────────┬─────┘
               │               │
    ┌──────────┴──┐    ┌──────┴──────────┐
    │ Vector Store │    │   LLM Backend   │
    │  (ChromaDB)  │    │ ┌─────────────┐ │
    │              │    │ │   Ollama     │ │
    │  embeddings  │    │ │   Claude     │ │
    │  + metadata  │    │ │   OpenAI     │ │
    └──────┬───────┘    │ └─────────────┘ │
           │            └─────────────────┘
    ┌──────┴───────┐
    │   Ingestion  │
    │  Pipeline    │
    │ PDF/DOCX/TXT │
    │  → chunks    │
    │  → embeddings│
    └──────────────┘
```

## Features

- **Multi-format document ingestion** — PDF, DOCX, TXT, and Markdown files
- **Intelligent chunking** — Recursive text splitting with configurable overlap to preserve context across chunk boundaries
- **Switchable LLM backends** — Ollama (local/free), Anthropic Claude, or OpenAI — swap with a single config flag
- **Persistent vector store** — ChromaDB stores embeddings locally; ingest once, query many times
- **RFP-tuned prompts** — System prompts designed for proposal writing: compliant, specific, and grounded in source material
- **Source attribution** — Every response cites which documents and sections informed the answer
- **Collection management** — Organize documents by project, client, or solicitation

## Quick Start

### Prerequisites

- Python 3.10+
- For local LLM: [Ollama](https://ollama.ai) installed and running
- For cloud LLMs: Anthropic or OpenAI API key

### Installation

```bash
git clone https://github.com/YOUR_USERNAME/rfp-rag-assistant.git
cd rfp-rag-assistant
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Configuration

```bash
cp .env.example .env
# Edit .env with your API keys (only needed for cloud backends)
```

Edit `config.yaml` to set your preferred LLM backend and tuning parameters.

### Ingest Documents

```bash
# Ingest a single file
python -m rfp_rag.cli ingest path/to/proposal.pdf

# Ingest an entire directory
python -m rfp_rag.cli ingest ./documents/

# Ingest into a named collection
python -m rfp_rag.cli ingest ./documents/ --collection va-medical-centers
```

### Query

```bash
# Ask a question against your ingested documents
python -m rfp_rag.cli query "What is our approach to CAC/PIV authentication in VA environments?"

# Query a specific collection
python -m rfp_rag.cli query "Describe our MPS service delivery model" --collection va-medical-centers

# Adjust how many source chunks to retrieve
python -m rfp_rag.cli query "What past performance do we have with DoD?" --top-k 8
```

### Switch LLM Backend

```bash
# Use Ollama locally (default)
python -m rfp_rag.cli query "..." --backend ollama

# Use Claude
python -m rfp_rag.cli query "..." --backend claude

# Use OpenAI
python -m rfp_rag.cli query "..." --backend openai
```

### Manage Collections

```bash
# List all collections
python -m rfp_rag.cli collections list

# Show collection details
python -m rfp_rag.cli collections info va-medical-centers

# Delete a collection
python -m rfp_rag.cli collections delete va-medical-centers
```

## Project Structure

```
rfp-rag-assistant/
├── rfp_rag/
│   ├── __init__.py
│   ├── cli.py              # Click-based CLI entry point
│   ├── config.py           # Configuration management
│   ├── ingest.py           # Document parsing & chunking
│   ├── embeddings.py       # Embedding generation
│   ├── vectorstore.py      # ChromaDB operations
│   ├── retriever.py        # RAG orchestration
│   ├── prompts.py          # Prompt templates for proposal writing
│   └── llm/
│       ├── __init__.py     # Backend factory
│       ├── base.py         # Abstract LLM interface
│       ├── ollama.py       # Ollama integration
│       ├── claude.py       # Anthropic Claude integration
│       └── openai_llm.py   # OpenAI integration
├── documents/              # Drop source documents here
├── tests/
│   ├── __init__.py
│   └── test_ingest.py
├── config.yaml
├── requirements.txt
├── .env.example
└── README.md
```

## Configuration Reference

See `config.yaml` for all available options:

| Setting | Default | Description |
|---------|---------|-------------|
| `llm.backend` | `ollama` | Active backend: `ollama`, `claude`, or `openai` |
| `llm.ollama.model` | `qwen2.5` | Ollama model name |
| `llm.ollama.base_url` | `http://localhost:11434` | Ollama API endpoint |
| `llm.claude.model` | `claude-sonnet-4-20250514` | Anthropic model ID |
| `llm.openai.model` | `gpt-4o` | OpenAI model ID |
| `chunking.chunk_size` | `1000` | Target chunk size in characters |
| `chunking.chunk_overlap` | `200` | Overlap between chunks |
| `retrieval.top_k` | `5` | Number of chunks to retrieve |
| `retrieval.similarity_threshold` | `0.3` | Minimum similarity score |

## How It Works

1. **Ingest** — Documents are parsed, cleaned, and split into overlapping chunks. Each chunk is tagged with metadata (source file, page number, position) and embedded using a sentence transformer model.

2. **Store** — Embeddings are persisted in ChromaDB with full metadata. Collections let you organize documents by project or solicitation.

3. **Retrieve** — When you ask a question, the query is embedded and matched against stored chunks using cosine similarity. The top-k most relevant chunks are returned with their source attribution.

4. **Generate** — Retrieved chunks are assembled into a context window and passed to the selected LLM along with an RFP-tuned system prompt. The model drafts a response grounded in your actual documents, citing sources.

## Design Decisions

- **ChromaDB over Pinecone/Weaviate** — Zero infrastructure, runs locally, good enough for document sets under 100k chunks. Right tool for the job.
- **Sentence Transformers for embeddings** — Runs locally with no API key. `all-MiniLM-L6-v2` balances quality and speed for document retrieval.
- **Recursive chunking with overlap** — Naive fixed-size chunking breaks mid-sentence and loses context. Overlap ensures retrieval doesn't miss relevant content at chunk boundaries.
- **Abstract LLM interface** — Adding a new backend (e.g., Gemini, Mistral) means implementing one class with one method. The rest of the system doesn't change.

## License

MIT

## Author

Scott Fields — Solutions Architect exploring the intersection of enterprise systems and applied AI.
