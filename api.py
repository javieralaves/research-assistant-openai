"""
FastAPI application for the Personal Research & Synthesis Assistant.
Provides REST endpoints for topic research and summarization.
"""

import asyncio
from typing import Dict, Any, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import uvicorn

from agents import ResearchAgent

# Initialize FastAPI app
app = FastAPI(
    title="Personal Research & Synthesis Assistant",
    description=
    "AI-powered research assistant that provides structured topic summaries",
    version="1.0.0")

# Add CORS middleware to allow frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the research agent
research_agent = ResearchAgent()


# Request/Response models
class TopicRequest(BaseModel):
    """Request model for topic summarization."""
    topic: str = Field(...,
                       min_length=1,
                       max_length=500,
                       description="The topic to research and summarize")
    use_memory: bool = Field(
        default=True,
        description="Whether to use FAISS memory for context and storage")
    use_search: bool = Field(
        default=True,
        description="Whether to use web search for live information")


class TopicResponse(BaseModel):
    """Response model for topic summarization."""
    success: bool = Field(...,
                          description="Whether the request was successful")
    data: Optional[Dict[str,
                        Any]] = Field(default=None,
                                      description="The research summary data")
    error: Optional[str] = Field(default=None,
                                 description="Error message if request failed")


class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str = Field(..., description="Service status")
    message: str = Field(..., description="Health check message")


# API Endpoints
@app.get("/", response_model=HealthResponse)
async def root():
    """Root endpoint that provides basic service information."""
    return HealthResponse(
        status="healthy",
        message="Personal Research & Synthesis Assistant is running")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint to verify service is operational."""
    return HealthResponse(status="healthy", message="Service is operational")


@app.post("/research/summarize", response_model=TopicResponse)
async def summarize_topic(request: TopicRequest):
    """
    Endpoint to generate a structured research summary for a given topic.
    
    Args:
        request (TopicRequest): The topic request containing the topic to research
        
    Returns:
        TopicResponse: Structured summary with key findings and analysis
    """
    try:
        # === SEARCH AND MEMORY-AWARE SUMMARIZATION: Pass both parameters to research agent ===
        summary_data = await research_agent.summarize_topic(
            topic=request.topic, 
            use_memory=request.use_memory,
            use_search=request.use_search
        )

        return TopicResponse(success=True, data=summary_data)

    except Exception as e:
        # Log the error (in production, use proper logging)
        print(f"Error summarizing topic '{request.topic}': {e}")

        # Return structured error response
        raise HTTPException(status_code=500,
                            detail=f"Failed to summarize topic: {str(e)}")


@app.get("/research/test")
async def test_endpoint():
    """Simple test endpoint to verify API is working."""
    return {"message": "API is working", "status": "success"}


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler."""
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=exc.status_code,
                        content={
                            "success": False,
                            "data": None,
                            "error": exc.detail
                        })


@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """General exception handler for unexpected errors."""
    from fastapi.responses import JSONResponse
    return JSONResponse(status_code=500,
                        content={
                            "success": False,
                            "data": None,
                            "error": "An unexpected error occurred"
                        })


if __name__ == "__main__":
    # Run the server with proper host binding for Replit environment
    uvicorn.run(
        app,
        host="0.0.0.0",  # Essential for Replit to work properly
        port=5000,
        reload=True)
