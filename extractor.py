import json
import re
import sys
from playwright.sync_api import sync_playwright

VIDEO_PATTERN = re.compile(
    r"""https?://[^\s"'<>]+?\.(?:mp4|m3u8|m3u)(?:\?[^\s"'<>]*)?""",
    re.IGNORECASE,
)


def detect_format(url: str) -> str:
    lower = url.lower()
    if ".m3u8" in lower:
        return "m3u8"
    if ".m3u" in lower:
        return "m3u"
    return "mp4"


def extract_live_links(page_url: str, wait_seconds: int = 8, headless: bool = True) -> dict:
    found = {}
    user_agent = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=headless)
            context = browser.new_context(user_agent=user_agent)
            page = context.new_page()

            def handle_response(response):
                req_url = response.url
                if VIDEO_PATTERN.search(req_url) and req_url not in found:
                    found[req_url] = {
                        "url": req_url,
                        "format": detect_format(req_url),
                        "referer": response.request.headers.get("referer", page_url),
                    }

            page.on("response", handle_response)
            page.goto(page_url, wait_until="domcontentloaded", timeout=25000)
            page.wait_for_timeout(wait_seconds * 1000)

            html = page.content()
            for match in VIDEO_PATTERN.findall(html):
                if match not in found:
                    found[match] = {
                        "url": match,
                        "format": detect_format(match),
                        "referer": page_url,
                    }

            browser.close()

        videos = list(found.values())
        return {
            "source_url": page_url,
            "total_found": len(videos),
            "videos": videos,
        }

    except Exception as exc:
        return {
            "source_url": page_url,
            "error": str(exc),
        }


if __name__ == "__main__":
    target_url = sys.argv[1].strip() if len(sys.argv) > 1 else input("أدخل رابط الصفحة: ").strip()
    data = extract_live_links(target_url)
    output_json = json.dumps(data, indent=4, ensure_ascii=False)

    print("\nالنتيجة بصيغة JSON:")
    print(output_json)

    output_file = "extracted_videos.json"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(output_json)

    print(f"\nتم حفظ النتيجة في الملف: {output_file}")
