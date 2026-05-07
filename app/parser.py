from datetime import datetime, timezone
import re


def parse_newsnet_page(
    url: str,
    markdown: str,
    links: dict,
    status_code: int,
    articles: list = None,
    ext_links: list = None,
) -> dict:

    # Зовнішні посилання з метаданими
    external_links_raw = []
    if links and "external" in links:
        external_links_raw = [
            lnk for lnk in links["external"]
            if lnk.get("href", "").startswith("http")
        ][:20]

    external_links = [l.get("href", "") for l in external_links_raw]

    # Категорія з URL
    category = "general"
    path = url.replace("https://newsnet.fr/", "").replace(
        "http://newsnet.fr/", "").strip("/")
    if path:
        category = path.split("/")[0]

    # Побудувати articles із посилань + summary з articles (вже є)
    enriched = []
    for i, lnk in enumerate(external_links_raw):
        href = lnk.get("href", "")
        text = lnk.get("text", "").strip()
        summary = ""
        if articles and i < len(articles):
            summary = articles[i].get("source", "") or articles[i].get("summary", "")
        enriched.append({
            "title": text or href,
            "url": href,
            "summary": summary,
        })

    # Content із збагачених статей
    content_parts = []
    for art in enriched[:15]:
        t = art.get("title", "").strip()
        s = art.get("summary", "").strip()
        u = art.get("url", "").strip()
        if t:
            part = f"### {t}"
            if s:
                part += f"\n{s}"
            if u:
                part += f"\n{u}"
            content_parts.append(part)

    content = "\n\n".join(content_parts) if content_parts else "\n".join(
        external_links[:10])

    # Заголовок сторінки
    title = "newsnet.fr"
    lines = [l.strip() for l in markdown.split("\n") if l.strip()]
    if lines:
        title = lines[0].replace("#", "").strip()[:200]

    return {
        "url": url,
        "title": title,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": "newsnet_fr",
        "category": category,
        "lang": "fr",
        "status_code": status_code,
        "articles": enriched,
        "content": content,
        "links": external_links,
        "word_count": len(content.split()),
    }
