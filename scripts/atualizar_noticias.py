import datetime
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET

FEEDS = [
    ("Brasil", "https://news.google.com/rss/search?q=intelig%C3%AAncia+artificial+when:2d&hl=pt-BR&gl=BR&ceid=BR:pt-419"),
    ("Ciência & Tech", "https://techcrunch.com/category/artificial-intelligence/feed/"),
    ("Modelos", "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml"),
]

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; AI-NEWS-Bot/1.0)"}
OUT_FILE = "noticias.json"
MAX_ITEMS = 12


def clean_text(raw: str) -> str:
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def guess_category(title: str, summary: str, fallback: str) -> str:
    blob = f"{title} {summary}".lower()
    if any(k in blob for k in ["brasil", "brasileir", "lula", "câmara", "senado", "stf", "anpd", "biblioteca nacional", "ipea"]):
        return "Brasil"
    if any(k in blob for k in ["agente", "agent", "muse", "gemini agent", "autônom", "autonom"]):
        return "Agentes"
    if any(k in blob for k in ["gpt-", "gemini", "claude", "llama", "qwen", "modelo", "model", "openai", "anthropic", "benchmark", "ranking"]):
        return "Modelos"
    if any(k in blob for k in ["lei", "regula", "onu", "bilh", "milh", "dólar", "chip", "nvidia", "mercado", "emprego", "trabalhador", "imposto"]):
        return "Economia & Leis"
    if any(k in blob for k in ["espaço", "satélite", "ciência", "robô", "saúde", "energia"]):
        return "Ciência & Tech"
    return fallback


def format_date_pt(dt: datetime.datetime) -> str:
    meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
    return f"{dt.day:02d} {meses[dt.month - 1]} {dt.year}"


def fetch_feed(default_cat: str, url: str) -> list:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    root = ET.fromstring(data)
    items = []
    now = datetime.datetime.utcnow() - datetime.timedelta(hours=3)

    for item in root.findall(".//item")[:8]:
        title = clean_text(item.findtext("title", ""))
        link = clean_text(item.findtext("link", ""))
        desc = clean_text(item.findtext("description", ""))
        source_el = item.find("source")
        source = clean_text(source_el.text) if source_el is not None and source_el.text else ("Google News" if "news.google.com" in url else "Tech News")
        if " - " in title and "news.google.com" in url:
            title = title.rsplit(" - ", 1)[0].strip()
        if not title or not link:
            continue
        summary = desc[:220].rstrip() + ("..." if len(desc) > 220 else "")
        if not summary or summary.lower() == title.lower():
            summary = f"Notícia publicada por {source}. Toque em ler na fonte original para ver os detalhes completos."
        cat = guess_category(title, summary, default_cat)
        items.append({
            "id": f"auto_{abs(hash(link)) % 10**9}",
            "category": cat,
            "date": format_date_pt(now),
            "readTime": "2 min",
            "source": source[:40],
            "title": title,
            "summary": summary,
            "bullets": [
                f"Fonte original: {source}.",
                "Resumo capturado automaticamente pelo feed diário do AI NEWS.",
                "Toque em 'Ler na fonte original' para conferir a reportagem completa."
            ],
            "url": link,
            "accent": "from-[#4169E1] to-[#800020]",
            "stat": cat,
            "statLabel": "Feed automático"
        })

    ns = {"a": "http://www.w3.org/2005/Atom"}
    for entry in root.findall(".//a:entry", ns)[:6]:
        title = clean_text(entry.findtext("a:title", "", ns))
        link_el = entry.find("a:link", ns)
        link = link_el.attrib.get("href", "") if link_el is not None else ""
        desc = clean_text(entry.findtext("a:summary", "", ns) or entry.findtext("a:content", "", ns))
        if not title or not link:
            continue
        summary = desc[:220].rstrip() + ("..." if len(desc) > 220 else "")
        cat = guess_category(title, summary, default_cat)
        items.append({
            "id": f"auto_{abs(hash(link)) % 10**9}",
            "category": cat,
            "date": format_date_pt(now),
            "readTime": "2 min",
            "source": "The Verge",
            "title": title,
            "summary": summary or "Confira os detalhes completos na reportagem original.",
            "bullets": [
                "Fonte original: The Verge.",
                "Resumo capturado automaticamente pelo feed diário do AI NEWS.",
                "Toque em 'Ler na fonte original' para conferir a reportagem completa."
            ],
            "url": link,
            "accent": "from-indigo-600 to-[#800020]",
            "stat": cat,
            "statLabel": "Feed automático"
        })

    return items


def main():
    collected = []
    seen = set()
    for cat, url in FEEDS:
        try:
            for it in fetch_feed(cat, url):
                if it["url"] not in seen:
                    seen.add(it["url"])
                    collected.append(it)
        except Exception as e:
            print(f"Aviso ao ler {url}: {e}")

    if not collected:
        print("Nenhuma notícia nova coletada.")
        return

    collected[0]["featured"] = True
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(collected[:MAX_ITEMS], f, ensure_ascii=False, indent=2)
    print(f"Atualizado {OUT_FILE} com {len(collected[:MAX_ITEMS])} notícias.")


if __name__ == "__main__":
    main()
