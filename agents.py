"""
Agent modules for the Personal Research & Synthesis Assistant.
Handles OpenAI interactions and topic processing.
"""

import json
import os
from typing import Dict, Any
from openai import OpenAI

# Using gpt-4o for compatibility with current OpenAI SDK and reliable JSON mode
# The newest OpenAI model is "gpt-5" but it requires Responses API not available in this SDK version
DEFAULT_MODEL = "gpt-4o"

class ResearchAgent:
    """Main research agent that handles topic summarization and analysis."""
    
    def __init__(self):
        """Initialize the ResearchAgent with OpenAI client."""
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable is required")
        
        self.client = OpenAI(api_key=api_key)
    
    async def summarize_topic(self, topic: str) -> Dict[str, Any]:
        """
        Generate a structured research summary for a given topic.
        
        Args:
            topic (str): The topic to research and summarize
            
        Returns:
            Dict[str, Any]: Structured summary with summary, key_findings, open_questions, action_steps
            
        Raises:
            Exception: If OpenAI API call fails
        """
        try:
            # === STRUCTURED PROMPTING: Define comprehensive prompt template ===
            system_prompt = """You are an expert research assistant that provides comprehensive, structured topic analyses.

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

            Make sure each array contains meaningful, substantive content. Do not use placeholder text."""
            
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