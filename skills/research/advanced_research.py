import asyncio
from typing import List, Dict, Any
from core.utils.logger import get_logger

try:
    from duckduckgo_search import DDGS
    import httpx
    from bs4 import BeautifulSoup

    DEPENDENCIES_OK = True
except ImportError:
    DEPENDENCIES_OK = False

logger = get_logger("Skill.DeepResearch")


class AdvancedResearchSkill:
    def __init__(self):
        self.headers = {"User-Agent": "Mozilla/5.0 (ProjectHive AI)"}

    async def run(self, query: str, depth: int = 3) -> Dict[str, Any]:
        if not DEPENDENCIES_OK:
            return {"error": "Missing dependencies (duckduckgo-search, httpx, bs4)"}

        logger.info(f"🌍 Searching web for: {query}")

        links = self._search_ddg(query, max_results=depth)

        results = []
        async with httpx.AsyncClient(headers=self.headers, timeout=10.0, follow_redirects=True) as client:
            tasks = [self._scrape(client, link) for link in links]
            results = await asyncio.gather(*tasks)

        valid_results = [r for r in results if r]

        return {
            "query": query,
            "count": len(valid_results),
            "data": valid_results
        }

    def _search_ddg(self, query, max_results):
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=max_results))
                return [r['href'] for r in results]
        except Exception as e:
            logger.warning(f"Search failed: {e}")
            return []

    async def _scrape(self, client, url):
        try:
            resp = await client.get(url)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'html.parser')
                for s in soup(['script', 'style', 'nav', 'footer']): s.decompose()
                text = soup.get_text(separator=' ', strip=True)[:2000]
                return {"url": url, "title": soup.title.string if soup.title else url, "content": text}
        except:
            return None