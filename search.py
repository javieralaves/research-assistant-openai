"""
Web search integration for the Research & Synthesis Assistant.
Uses DuckDuckGo's free search API for web results.
"""

import requests
import json
import time
from typing import List, Dict, Optional, Tuple
import logging
from urllib.parse import quote_plus
from openai import OpenAI
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SearchResult:
    """Represents a single search result."""
    def __init__(self, title: str, snippet: str, url: str):
        self.title = title
        self.snippet = snippet
        self.url = url
        self.embedding: Optional[List[float]] = None
        self.similarity_score: Optional[float] = None
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "title": self.title,
            "snippet": self.snippet,
            "url": self.url,
            "similarity_score": self.similarity_score
        }

class WebSearcher:
    """Handles web search operations using DuckDuckGo API."""
    
    def __init__(self):
        self.base_url = "https://html.duckduckgo.com/html/"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Initialize OpenAI client for embeddings
        try:
            self.openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        except Exception as e:
            logger.error(f"Failed to initialize OpenAI client: {e}")
            self.openai_client = None
    
    def _parse_duckduckgo_html(self, html_content: str) -> List[SearchResult]:
        """Parse DuckDuckGo HTML response to extract search results."""
        results = []
        try:
            # Simple HTML parsing for DuckDuckGo results
            # Look for result containers
            lines = html_content.split('\n')
            current_result = {}
            
            for i, line in enumerate(lines):
                # Look for result titles (simplified parsing)
                if 'result__title' in line and '<a' in line:
                    # Extract title and URL
                    try:
                        # Find the href attribute
                        href_start = line.find('href="') + 6
                        href_end = line.find('"', href_start)
                        url = line[href_start:href_end] if href_start > 5 else ""
                        
                        # Find the title text
                        title_start = line.find('>') + 1
                        title_end = line.find('</a>')
                        title = line[title_start:title_end] if title_start > 0 and title_end > 0 else ""
                        
                        # Clean up title
                        title = title.replace('<b>', '').replace('</b>', '').strip()
                        
                        if title and url and not url.startswith('#'):
                            current_result['title'] = title
                            current_result['url'] = url
                    except:
                        continue
                
                # Look for snippets
                elif 'result__snippet' in line and current_result.get('title'):
                    try:
                        # Extract snippet text
                        snippet_start = line.find('>') + 1
                        snippet_end = line.find('</span>')
                        if snippet_end == -1:
                            snippet_end = line.find('</div>')
                        
                        snippet = line[snippet_start:snippet_end] if snippet_start > 0 and snippet_end > 0 else ""
                        snippet = snippet.replace('<b>', '').replace('</b>', '').strip()
                        
                        if snippet:
                            current_result['snippet'] = snippet
                            
                            # Create result and reset
                            if all(k in current_result for k in ['title', 'url', 'snippet']):
                                results.append(SearchResult(
                                    title=current_result['title'],
                                    snippet=current_result['snippet'],
                                    url=current_result['url']
                                ))
                                current_result = {}
                    except:
                        continue
        
        except Exception as e:
            logger.error(f"Error parsing DuckDuckGo HTML: {e}")
        
        return results[:10]  # Return top 10 results
    
    def _search_with_fallback_api(self, query: str, max_results: int = 10) -> List[SearchResult]:
        """Fallback to a simple search API if DuckDuckGo HTML parsing fails."""
        try:
            # Try DuckDuckGo Instant Answer API as fallback
            url = "https://api.duckduckgo.com/"
            params = {
                'q': query,
                'format': 'json',
                'no_html': '1',
                'skip_disambig': '1'
            }
            
            response = self.session.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                results = []
                
                # Extract related topics or abstract
                if data.get('Abstract'):
                    results.append(SearchResult(
                        title=f"Abstract: {query}",
                        snippet=data['Abstract'],
                        url=data.get('AbstractURL', '')
                    ))
                
                # Extract related topics
                for topic in data.get('RelatedTopics', [])[:5]:
                    if isinstance(topic, dict) and topic.get('Text'):
                        results.append(SearchResult(
                            title=topic.get('FirstURL', '').split('/')[-1].replace('_', ' '),
                            snippet=topic['Text'],
                            url=topic.get('FirstURL', '')
                        ))
                
                return results
                
        except Exception as e:
            logger.error(f"Fallback API search failed: {e}")
        
        return []
    
    def search(self, query: str, max_results: int = 10) -> List[SearchResult]:
        """
        Search the web for the given query.
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            
        Returns:
            List of SearchResult objects
        """
        try:
            logger.info(f"Searching for: {query}")
            
            # First try DuckDuckGo HTML search
            encoded_query = quote_plus(query)
            url = f"{self.base_url}?q={encoded_query}"
            
            response = self.session.get(url, timeout=15)
            
            if response.status_code == 200:
                results = self._parse_duckduckgo_html(response.text)
                if results:
                    logger.info(f"Found {len(results)} search results")
                    return results[:max_results]
            
            # Fallback to instant answer API
            logger.info("Falling back to DuckDuckGo instant answer API")
            return self._search_with_fallback_api(query, max_results)
            
        except requests.exceptions.Timeout:
            logger.error("Search request timed out")
        except requests.exceptions.RequestException as e:
            logger.error(f"Search request failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected search error: {e}")
        
        return []
    
    def embed_search_results(self, results: List[SearchResult]) -> List[SearchResult]:
        """
        Generate embeddings for search results using OpenAI.
        
        Args:
            results: List of SearchResult objects
            
        Returns:
            List of SearchResult objects with embeddings
        """
        if not self.openai_client:
            logger.warning("OpenAI client not available, skipping embedding generation")
            return results
        
        try:
            for result in results:
                # Combine title and snippet for embedding
                text_to_embed = f"{result.title}. {result.snippet}"
                
                # Generate embedding
                response = self.openai_client.embeddings.create(
                    model="text-embedding-ada-002",
                    input=text_to_embed
                )
                
                result.embedding = response.data[0].embedding
                
                # Small delay to avoid rate limiting
                time.sleep(0.1)
            
            logger.info(f"Generated embeddings for {len(results)} search results")
            
        except Exception as e:
            logger.error(f"Failed to generate embeddings for search results: {e}")
        
        return results
    
    def get_relevant_results(self, query: str, max_results: int = 5) -> Tuple[List[SearchResult], bool]:
        """
        Get relevant search results with embeddings.
        
        Args:
            query: Search query
            max_results: Maximum results to return
            
        Returns:
            Tuple of (search results, success flag)
        """
        try:
            # Perform search
            results = self.search(query, max_results * 2)  # Get more results to filter
            
            if not results:
                logger.warning("No search results found")
                return [], False
            
            # Generate embeddings
            results_with_embeddings = self.embed_search_results(results)
            
            # Return top results
            return results_with_embeddings[:max_results], True
            
        except Exception as e:
            logger.error(f"Failed to get relevant search results: {e}")
            return [], False

# Global searcher instance
web_searcher = WebSearcher()

def search_web(query: str, max_results: int = 5) -> Tuple[List[SearchResult], bool]:
    """
    Convenience function to search the web.
    
    Args:
        query: Search query
        max_results: Maximum results to return
        
    Returns:
        Tuple of (search results, success flag)
    """
    return web_searcher.get_relevant_results(query, max_results)