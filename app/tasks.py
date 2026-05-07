import asyncio
import json
import logging
from pathlib import Path

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, CacheMode
from crawl4ai import JsonCssExtractionStrategy

from app.config import SEED_URLS, SOURCE, RAW_DIR, NORMALIZED_DIR
from app.parser import parse_newsnet_page

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

NEWS_SCHEMA = {
    "name": "NewsnetArticles",
    "baseSelector": "div.item",
    "fields": [
        {"name": "title", "selector": "h2", "type": "text"},
        {"name": "url", "selector": "h2 a", "type": "attribute", "attribute": "href"},
        {"name": "author", "selector": "p:first-child", "type": "text"},
        {"name": "source_site", "selector": "p:nth-child(2)", "type": "text"},
        {"name": "summary", "selector": "p:nth-child(3)", "type": "text"},
    ]
}


def save_raw(url: str, content: str, index: int):
    Path(RAW_DIR).mkdir(parents=True, exist_ok=True)
    filename = f"{RAW_DIR}/page_{index:03d}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"<!-- URL: {url} -->\n\n{content}")
    logger.info(f"Raw saved: {filename}")


def save_normalized(data: dict, index: int):
    Path(NORMALIZED_DIR).mkdir(parents=True, exist_ok=True)
    filename = f"{NORMALIZED_DIR}/page_{index:03d}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    logger.info(f"Normalized saved: {filename}")


async def main():
    logger.info(f"Starting crawler — source: {SOURCE}")
    browser = BrowserConfig(headless=True)

    async with AsyncWebCrawler(config=browser) as crawler:
        for i, url in enumerate(SEED_URLS):
            logger.info(f"[{i+1}/{len(SEED_URLS)}] Crawling: {url}")
            try:
                config = CrawlerRunConfig(
                    extraction_strategy=JsonCssExtractionStrategy(NEWS_SCHEMA),
                    excluded_tags=["nav", "footer", "aside", "script", "style"],
                    cache_mode=CacheMode.BYPASS,
                )
                result = await crawler.arun(url=url, config=config)

                if result.success:
                    logger.info(f"OK — status: {result.status_code}")

                    raw_content = (
                        result.markdown.fit_markdown
                        if hasattr(result.markdown, "fit_markdown")
                        else result.markdown.raw_markdown
                    )
                    save_raw(url, raw_content, i)

                    articles = []
                    if result.extracted_content:
                        try:
                            articles = json.loads(result.extracted_content)
                        except Exception:
                            articles = []

                    # Злити посилання з articles
                    ext_links = []
                    if result.links and "external" in result.links:
                        ext_links = result.links["external"]

                    normalized = parse_newsnet_page(
                        url=url,
                        markdown=raw_content,
                        links=result.links,
                        status_code=result.status_code,
                        articles=articles,
                        ext_links=ext_links,
                    )
                    save_normalized(normalized, i)

                else:
                    logger.warning(f"FAIL: {url} — {result.error_message}")

            except Exception as e:
                logger.error(f"ERROR: {url} — {e}")

            await asyncio.sleep(1.5)

    logger.info("Crawler finished.")


if __name__ == "__main__":
    asyncio.run(main())
