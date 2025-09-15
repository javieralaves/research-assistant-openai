"""
Agent modules for the Personal Research & Synthesis Assistant.
Handles OpenAI interactions and topic processing.
"""

import json
import os
from typing import Dict, Any
from openai import OpenAI

# The newest OpenAI model is "gpt-5" which was released August 7, 2025.
# Do not change this unless explicitly requested by the user
DEFAULT_MODEL = "gpt-5"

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
        Generate a structured summary for a given topic.
        
        Args:
            topic (str): The topic to research and summarize
            
        Returns:
            Dict[str, Any]: Structured summary with key information
            
        Raises:
            Exception: If OpenAI API call fails
        """
        try:
            system_prompt = """You are a research assistant that provides comprehensive topic summaries.
            
            For any given topic, provide a structured analysis that includes:
            - A clear, concise overview of the topic
            - Key concepts and definitions
            - Current relevance and importance
            - Main areas of interest or application
            
            Respond with JSON in this exact format:
            {
                "topic": "the original topic",
                "overview": "comprehensive overview paragraph",
                "key_concepts": ["concept1", "concept2", "concept3"],
                "relevance": "why this topic is important or relevant",
                "applications": ["application1", "application2", "application3"]
            }"""
            
            user_prompt = f"Please provide a comprehensive research summary for the topic: {topic}"
            
            response = await self._make_openai_call(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                use_json=True
            )
            
            # Parse the JSON response
            result = json.loads(response)
            
            # Ensure all required fields are present
            required_fields = ["topic", "overview", "key_concepts", "relevance", "applications"]
            for field in required_fields:
                if field not in result:
                    result[field] = f"Information about {field} not available"
            
            return result
            
        except json.JSONDecodeError as e:
            raise Exception(f"Failed to parse OpenAI response as JSON: {e}")
        except Exception as e:
            raise Exception(f"Failed to summarize topic '{topic}': {e}")
    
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
            
            call_params = {
                "model": DEFAULT_MODEL,
                "messages": messages,
                "max_tokens": 1000,
                "temperature": 0.7
            }
            
            if use_json:
                call_params["response_format"] = {"type": "json_object"}
            
            response = self.client.chat.completions.create(**call_params)
            
            return response.choices[0].message.content
            
        except Exception as e:
            raise Exception(f"OpenAI API call failed: {e}")