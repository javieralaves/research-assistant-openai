"""
Main entry point for the Personal Research & Synthesis Assistant.
"""

import uvicorn

if __name__ == "__main__":
    # Run the FastAPI server with proper configuration for Replit
    uvicorn.run(
        "api:app",  # Import string format to enable reload
        host="0.0.0.0",  # Essential for Replit to work properly
        port=8000,  # Backend API port
        reload=True,
        log_level="info"
    )