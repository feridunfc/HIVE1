import httpx
from typing import List, Dict, Any
from bs4 import BeautifulSoup
from core.utils.logger import get_logger

logger = get_logger("Skill.AdvancedResearch")


class AdvancedResearchSkill:
    """
    Performs deep web research: Search -> Scrape -> Summarize.
    """

    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

    async def run(self, query: str, depth: int = 3) -> Dict[str, Any]:
        logger.info(f"🔎 Deep Research initiated: {query}")
        links = self._mock_search(query, max_results=depth)

        results = []
        async with httpx.AsyncClient(headers=self.headers, timeout=15.0, follow_redirects=True) as client:
            for link in links:
                content = await self._scrape_url(client, link)
                if content:
                    results.append(content)

        return {
            "query": query,
            "sources_count": len(results),
            "data": results
        }

    def _mock_search(self, query: str, max_results: int) -> List[str]:
        logger.info("Fetching search results (Mock)...")
        if "python" in query.lower():
            return ["https://docs.python.org/3/", "https://peps.python.org/pep-0008/"][:max_results]
        return ["https://en.wikipedia.org/wiki/Software_engineering"][:max_results]

    async def _scrape_url(self, client, url: str) -> Dict[str, str]:
        try:
            resp = await client.get(url)
            if resp.status_code != 200: return None
            soup = BeautifulSoup(resp.text, 'html.parser')
            for script in soup(["script", "style", "nav", "footer"]): script.decompose()
            text = soup.get_text(separator=' ', strip=True)[:2000]
            return {"url": url, "title": soup.title.string if soup.title else url, "content": text}
        except Exception as e:
            logger.warning(f"Failed to scrape {url}: {e}")
            return None