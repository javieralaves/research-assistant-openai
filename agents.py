"""
Agent modules for the Personal Research & Synthesis Assistant.
Handles OpenAI interactions and topic processing.
"""

import json
import os
from datetime import datetime
from typing import Dict, Any, List
from openai import OpenAI
from embeddings import EmbeddingStore, generate_doc_id
from search import search_web, SearchResult

# Using gpt-4o for compatibility with current OpenAI SDK and reliable JSON mode
# The newest OpenAI model is "gpt-5" but it requires Responses API not available in this SDK version
DEFAULT_MODEL = "gpt-4o"

class ResearchAgent:
    """Main research agent that handles topic summarization and analysis."""
    
    def __init__(self):
        """Initialize the ResearchAgent with OpenAI client and FAISS memory."""
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")
        
        self.client = OpenAI(api_key=api_key)
        
        # === MEMORY INITIALIZATION: FAISS-based embedding store ===
        try:
            self.memory = EmbeddingStore()
        except Exception as e:
            print(f"Warning: Failed to initialize memory store: {e}")
            self.memory = None
    
    async def summarize_topic(self, topic: str, use_memory: bool = True, use_search: bool = True) -> Dict[str, Any]:
        """
        Generate a structured research summary for a given topic with optional memory and search integration.
        
        Args:
            topic (str): The topic to research and summarize
            use_memory (bool): Whether to use FAISS memory for context and storage
            use_search (bool): Whether to use web search for live information
            
        Returns:
            Dict[str, Any]: Structured summary with summary, key_findings, open_questions, action_steps, 
                           memory_context (if use_memory is True), and sources (if use_search is True)
            
        Raises:
            Exception: If OpenAI API call fails
        """
        try:
            # === MEMORY RETRIEVAL: Get context from similar past research ===
            memory_context = []
            if use_memory and self.memory:
                try:
                    memory_context = self.memory.search(topic, k=3)
                except Exception as e:
                    print(f"Memory search failed: {e}")
                    # Continue without memory context on failure
            
            # === WEB SEARCH: Get live information from web search ===
            search_results = []
            search_success = False
            if use_search:
                try:
                    search_results, search_success = search_web(topic, max_results=5)
                    if search_success:
                        print(f"Found {len(search_results)} search results for topic: {topic}")
                    else:
                        print(f"Web search failed for topic: {topic}")
                except Exception as e:
                    print(f"Web search error: {e}")
                    # Continue without search results on failure
            
            # === STRUCTURED PROMPTING: Define comprehensive prompt template with search and memory context ===
            base_system_prompt = """You are an expert research assistant that provides comprehensive, structured topic analyses.

            For any given topic, you must provide a thorough research summary in the following four areas:

            1. SUMMARY: A comprehensive overview (2-3 paragraphs) that explains what the topic is, its current state, and why it matters
            2. KEY FINDINGS: 3-5 specific, factual insights or important points about the topic 
            3. OPEN QUESTIONS: 3-4 unresolved issues, debates, or areas needing further research
            4. ACTION STEPS: 3-4 concrete, actionable recommendations for someone wanting to engage with this topic

            You must respond with valid JSON in this exact format:
            {
                "summary": "comprehensive 2-3 paragraph overview of the topic",
                "key_findings": ["finding 1", "finding 2", "finding 3", "finding 4"],
                "open_questions": ["question 1", "question 2", "question 3"],
                "action_steps": ["step 1", "step 2", "step 3", "step 4"]
            }

            Make sure each array contains meaningful, substantive content. Do not use placeholder text.
            
            When incorporating provided context, synthesize the information naturally rather than simply repeating it."""

            # === SEARCH CONTEXT INTEGRATION: Add live web search results to prompt ===
            context_text = ""
            
            if search_results and search_success:
                context_text += "\n\nCURRENT WEB INFORMATION:\n"
                context_text += "Use the following live search results as current, factual context:\n\n"
                
                for i, result in enumerate(search_results, 1):
                    context_text += f"{i}. {result.title}\n"
                    context_text += f"   Source: {result.url}\n"
                    context_text += f"   Content: {result.snippet[:300]}...\n\n"
            
            # === MEMORY CONTEXT INTEGRATION: Add retrieved context to prompt ===
            if memory_context:
                context_text += "\n\nRELEVANT PAST RESEARCH:\n"
                context_text += "Use the following related past research as additional context:\n\n"
                
                for i, entry in enumerate(memory_context, 1):
                    context_text += f"{i}. Topic: {entry.get('topic', 'Unknown')}\n"
                    context_text += f"   Summary: {entry.get('summary', 'No summary available')[:200]}...\n\n"
            
            system_prompt = base_system_prompt + context_text
            
            user_prompt = f"Please provide a comprehensive structured research analysis for the topic: {topic}"
            
            # === STRUCTURED API CALL: Request JSON response format ===
            response = await self._make_openai_call(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                use_json=True
            )
            
            # === STRUCTURED RESPONSE PARSING: Parse and validate JSON ===
            result = json.loads(response)
            
            # Validate required fields and structure
            required_fields = ["summary", "key_findings", "open_questions", "action_steps"]
            validated_result = {}
            
            for field in required_fields:
                if field not in result:
                    # Provide safe fallback for missing fields
                    if field == "summary":
                        validated_result[field] = f"Summary information for '{topic}' is not available."
                    else:
                        validated_result[field] = [f"Information for {field.replace('_', ' ')} is not available."]
                else:
                    # Ensure arrays are actually arrays and summary is string
                    if field == "summary":
                        validated_result[field] = str(result[field]) if result[field] else f"No summary available for '{topic}'."
                    else:
                        # Ensure array fields are lists with at least one item
                        if isinstance(result[field], list) and len(result[field]) > 0:
                            validated_result[field] = result[field]
                        else:
                            validated_result[field] = [f"No {field.replace('_', ' ')} available for this topic."]
            
            # === MEMORY STORAGE: Store the research in FAISS for future context ===
            if use_memory and self.memory:
                try:
                    doc_id = generate_doc_id(topic)
                    
                    # Create searchable text from the research summary
                    searchable_text = f"Topic: {topic}\n\nSummary: {validated_result['summary']}\n\n"
                    searchable_text += f"Key Findings: {'; '.join(validated_result['key_findings'])}"
                    
                    # Store metadata for retrieval
                    metadata = {
                        "topic": topic,
                        "summary": validated_result['summary'],
                        "key_findings": validated_result['key_findings'],
                        "open_questions": validated_result['open_questions'],
                        "action_steps": validated_result['action_steps'],
                        "timestamp": datetime.now().isoformat(),
                        "searchable_text": searchable_text
                    }
                    
                    self.memory.add_document(doc_id, searchable_text, metadata)
                    
                except Exception as e:
                    print(f"Failed to store in memory: {e}")
                    # Continue without storing - don't fail the request
            
            # === MEMORY CONTEXT METADATA: Add retrieval information to response ===
            if use_memory and memory_context:
                validated_result["memory_context"] = {
                    "retrieved_documents": len(memory_context),
                    "related_topics": [entry.get('topic', 'Unknown') for entry in memory_context],
                    "similarity_scores": [entry.get('similarity_score', 0.0) for entry in memory_context]
                }
            
            # === SEARCH SOURCES METADATA: Add search sources to response ===
            if use_search and search_results and search_success:
                validated_result["sources"] = [
                    {
                        "title": result.title,
                        "url": result.url,
                        "snippet": result.snippet[:200] + "..." if len(result.snippet) > 200 else result.snippet
                    }
                    for result in search_results
                ]
            elif use_search:
                # Include empty sources array if search was requested but failed
                validated_result["sources"] = []
            
            return validated_result
            
        except json.JSONDecodeError as e:
            # Handle malformed JSON gracefully
            raise Exception(f"Failed to parse OpenAI response as valid JSON: {e}")
        except Exception as e:
            raise Exception(f"Failed to generate structured summary for topic '{topic}': {e}")
    
    async def _make_openai_call(
        self, 
        system_prompt: str, 
        user_prompt: str, 
        use_json: bool = False
    ) -> str:
        """
        Make a call to OpenAI API with proper error handling.
        
        Args:
            system_prompt (str): System message for the AI
            user_prompt (str): User message/query
            use_json (bool): Whether to use JSON response format
            
        Returns:
            str: The response content from OpenAI
            
        Raises:
            Exception: If API call fails
        """
        try:
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
            
            # === CHAT COMPLETIONS API: Use standard API with GPT-4o for JSON mode compatibility ===
            call_params = {
                "model": DEFAULT_MODEL,
                "messages": messages,
                "max_tokens": 1000,  # Standard parameter for chat.completions
                "temperature": 0.7  # GPT-4o supports custom temperature
            }
            
            if use_json:
                call_params["response_format"] = {"type": "json_object"}
            
            # Use standard Chat Completions API
            response = self.client.chat.completions.create(**call_params)
            
            # === STANDARD RESPONSE PARSING: Read from choices[0].message.content ===
            content = response.choices[0].message.content
            
            # Validate content is not empty
            if not content or content.strip() == "":
                raise Exception("OpenAI returned empty response content")
            
            return content
            
        except Exception as e:
            # Provide more detailed error information for debugging
            raise Exception(f"OpenAI API call failed: {e}")