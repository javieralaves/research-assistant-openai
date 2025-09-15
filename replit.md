# Personal Research & Synthesis Assistant

## Overview
A Python-based AI research assistant that provides structured topic summaries using OpenAI's GPT models. The assistant is built with FastAPI and designed for extensibility to support future multi-agent workflows.

**Current State**: MVP completed - Basic topic summarization API is operational with proper error handling and modular architecture.

## Recent Changes
- **September 15, 2025**: Initial MVP implementation
  - Created modular project structure with separate concerns (agents, API, main)
  - Implemented OpenAI integration with structured JSON responses
  - Set up FastAPI server with proper error handling
  - Resolved httpx/openai version compatibility issues
  - Added comprehensive API endpoints with health checks

- **September 15, 2025**: FAISS Memory System Integration
  - Implemented embeddings.py module with OpenAI embeddings and FAISS vector storage
  - Added memory-aware research agent with context retrieval and storage
  - Enhanced API with use_memory parameter for optional memory functionality
  - Verified end-to-end memory influence with similarity scores ~0.84 for related topics
  - Completed full testing showing correct behavior with and without memory

- **September 15, 2025**: Web Search Integration
  - Created search.py module with DuckDuckGo API for live web search functionality
  - Enhanced ResearchAgent to combine web search results with memory context
  - Added use_search parameter to API with sources field in responses
  - Updated Streamlit UI with search toggle and sources display section
  - Implemented comprehensive error handling with fallback to memory-only operation
  - Verified end-to-end integration with both search and memory working together

## User Preferences
- **Coding Style**: Pythonic, clear, well-commented code with proper error handling
- **Architecture**: Modular design with separation of concerns
- **Error Handling**: Comprehensive error catching with meaningful messages
- **Async Support**: FastAPI async endpoints (note: OpenAI client sync/async improvement needed)

## Project Architecture

### Core Components
1. **agents.py** - ResearchAgent class handling OpenAI interactions
   - `summarize_topic()` - Main topic summarization with memory and web search integration
   - `_make_openai_call()` - Centralized OpenAI API communication
   - Uses GPT-4o model with structured JSON response format
   - Memory integration: stores summaries and retrieves similar research for context
   - Web search integration: combines live search results with memory context

2. **embeddings.py** - FAISS-based vector memory system
   - `EmbeddingStore` class managing OpenAI embeddings and FAISS IndexFlatIP
   - Cosine similarity search for retrieving related past research
   - Persistent storage using pickle serialization for FAISS index and metadata
   - Graceful error handling for missing indexes and search failures

3. **api.py** - FastAPI application with REST endpoints
   - `POST /research/summarize` - Full-featured topic summarization with use_memory and use_search parameters
   - `GET /` and `/health` - Service health checks  
   - `GET /research/test` - Simple test endpoint
   - Returns memory_context metadata when memory retrieval occurs
   - Returns sources field when web search is used
   - Proper error handling with structured JSON responses

4. **main.py** - Application entry point with uvicorn configuration
   - Configured for Replit environment (host 0.0.0.0:5000)
   - Reload enabled for development

5. **search.py** - Web search integration module
   - `WebSearcher` class managing DuckDuckGo API requests and HTML parsing
   - SearchResult objects with embeddings for similarity matching
   - Fallback mechanisms when primary search fails
   - Integration with OpenAI embeddings for search result processing

6. **requirements.txt** - Dependency management
   - FastAPI, uvicorn, OpenAI SDK, Pydantic  
   - FAISS-cpu, numpy for vector storage and similarity search
   - Requests for web search API integration
   - Streamlit for user interface
   - Fixed httpx version for OpenAI compatibility (httpx==0.27.2)

### Key Features
- **Structured Output**: All responses follow consistent four-field JSON schema (summary, key_findings, open_questions, action_steps)
- **FAISS Memory System**: Stores research summaries as vectors, retrieves similar past entries for context
- **Web Search Integration**: Fetches live information from DuckDuckGo with embedded search results
- **Dual Context Sources**: Combines live web search results with stored memory context
- **Memory Context Injection**: Related research influences new summaries with visible similarity scores
- **Search Sources Display**: Shows titles, URLs, and snippets of web sources used in analysis
- **Optional Features**: use_memory and use_search parameters allow independent control of each feature
- **Error Handling**: Graceful fallbacks when search fails, proper HTTP status codes and error messages
- **Extensible Design**: Clean separation allows easy addition of new agents and search providers
- **Development Ready**: Auto-reload and proper CORS configuration

### Technical Decisions
- **FastAPI**: Chosen for async support, automatic API documentation, and type validation
- **Pydantic**: Used for request/response validation and documentation
- **OpenAI SDK**: Direct integration for reliable model access (GPT-4o for responses, text-embedding-ada-002 for vectors)
- **FAISS IndexFlatIP**: Cosine similarity vector search for efficient memory retrieval
- **DuckDuckGo API**: Free web search with HTML parsing and Instant Answer fallback
- **Pickle Serialization**: Simple persistence for FAISS index and metadata storage
- **Requests Library**: HTTP client for web search API integration
- **Modular Structure**: Separate files for different concerns to support future expansion

## Next Phase Features (Planned)
- Web scraping integration for external research
- Multi-agent workflow with specialized sub-agents
- Follow-up query capability with conversational memory
- Simple web UI for interaction
- Enhanced memory analytics and search capabilities
- Export/import functionality for research collections

## Known Issues & Improvements
- OpenAI client uses sync calls in async endpoints (should use AsyncOpenAI)
- Global ResearchAgent initialization couples startup to API key presence
- Error classification could be more specific (429/401/400 vs generic 500)
- FAISS index lacks file locking for concurrent access protection
- Should upgrade to text-embedding-3-small for better embeddings
- Memory system needs dimension mismatch handling for index migration

## Environment Requirements
- Python 3.11+
- OpenAI API key (set via REPLIT_SECRETS)
- All dependencies auto-installed via requirements.txt