"""Web search tool using Tavily API"""

from typing import List, Dict, Any
from tavily import TavilyClient
from src.config import config
from src.observability import logger


class WebSearch:
    """Web search client using Tavily API"""

    def __init__(self):
        if not config.TAVILY_API_KEY:
            raise ValueError("TAVILY_API_KEY not configured")

        self.client = TavilyClient(api_key=config.TAVILY_API_KEY)

    def search(
        self,
        query: str,
        max_results: int = 5,
        search_depth: str = "advanced"
    ) -> List[Dict[str, Any]]:
        """Search the web and return results

        Args:
            query: Search query string
            max_results: Maximum number of results to return
            search_depth: "basic" or "advanced" search

        Returns:
            List of search results with title, url, content, score
        """
        try:
            logger.info(f"Web search: '{query}' (max_results={max_results})")

            response = self.client.search(
                query=query,
                max_results=max_results,
                search_depth=search_depth
            )

            results = []
            for result in response.get("results", []):
                results.append({
                    "title": result.get("title", ""),
                    "url": result.get("url", ""),
                    "content": result.get("content", ""),
                    "score": result.get("score", 0.0)
                })

            logger.info(f"Web search completed: found {len(results)} results")
            return results

        except Exception as e:
            logger.error(f"Web search failed: {e}")
            return []

    def search_company(self, company_name: str) -> List[Dict[str, Any]]:
        """Search for company information

        Specialized search for competitive intelligence on a company.
        """
        query = f"{company_name} company products pricing features overview"
        return self.search(query, max_results=5, search_depth="advanced")

    def search_competitors(self, company_name: str) -> List[Dict[str, Any]]:
        """Search for competitors

        Specialized search to find competitor information.
        """
        query = f"{company_name} competitors alternatives comparison"
        return self.search(query, max_results=5, search_depth="advanced")


# Singleton instance
web_search = WebSearch()


if __name__ == "__main__":
    # Test the web search tool
    print("Testing web search...")
    results = web_search.search_company("LangChain")

    print(f"\nFound {len(results)} results:")
    for i, result in enumerate(results[:3], 1):
        print(f"\n{i}. {result['title']}")
        print(f"   URL: {result['url']}")
        print(f"   Content preview: {result['content'][:150]}...")
