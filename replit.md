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

## User Preferences
- **Coding Style**: Pythonic, clear, well-commented code with proper error handling
- **Architecture**: Modular design with separation of concerns
- **Error Handling**: Comprehensive error catching with meaningful messages
- **Async Support**: FastAPI async endpoints (note: OpenAI client sync/async improvement needed)

## Project Architecture

### Core Components
1. **agents.py** - ResearchAgent class handling OpenAI interactions
   - `summarize_topic()` - Main topic summarization with structured JSON output
   - `_make_openai_call()` - Centralized OpenAI API communication
   - Uses GPT-5 model with JSON response format for consistency

2. **api.py** - FastAPI application with REST endpoints
   - `POST /research/summarize` - Topic summarization endpoint
   - `GET /` and `/health` - Service health checks  
   - `GET /research/test` - Simple test endpoint
   - Proper error handling with structured JSON responses

3. **main.py** - Application entry point with uvicorn configuration
   - Configured for Replit environment (host 0.0.0.0:5000)
   - Reload enabled for development

4. **requirements.txt** - Dependency management
   - FastAPI, uvicorn, OpenAI SDK, Pydantic
   - Fixed httpx version for OpenAI compatibility (httpx==0.27.2)

### Key Features
- **Structured Output**: All responses follow consistent JSON schema
- **Error Handling**: Proper HTTP status codes and error messages
- **Extensible Design**: Clean separation allows easy addition of new agents
- **Development Ready**: Auto-reload and proper CORS configuration

### Technical Decisions
- **FastAPI**: Chosen for async support, automatic API documentation, and type validation
- **Pydantic**: Used for request/response validation and documentation
- **OpenAI SDK**: Direct integration for reliable model access
- **Modular Structure**: Separate files for different concerns to support future expansion

## Next Phase Features (Planned)
- Web scraping integration for external research
- FAISS vector database for embedding storage and retrieval
- Structured output format (key_findings, open_questions, action_steps)
- Multi-agent workflow with specialized sub-agents
- Follow-up query capability with memory
- Simple web UI for interaction

## Known Issues & Improvements
- OpenAI client uses sync calls in async endpoints (should use AsyncOpenAI)
- Global ResearchAgent initialization couples startup to API key presence
- Error classification could be more specific (429/401/400 vs generic 500)
- Requirements file has minor redundancy

## Environment Requirements
- Python 3.11+
- OpenAI API key (set via REPLIT_SECRETS)
- All dependencies auto-installed via requirements.txt