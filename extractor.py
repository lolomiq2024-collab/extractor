import re
import json
import sys
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


def extract_video_links(page_url: str) -> dict:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
    }

    try:
        response = requests.get(page_url, headers=headers, timeout=15)
        response.raise_for_status()
        html_content = (
            response.text.replace("\\/", "/").replace("&amp;", "&")
        )

        # البحث باستخدام التعبير النمطي (Regex)
        pattern = r"""(https?://[^\s"'<>]+?\.(?:mp4|m3u8|m3u)(?:\?[^\s"'<>]*)?)"""
        found_links = re.findall(pattern, html_content, re.IGNORECASE)

        # البحث داخل وسوم HTML
        soup = BeautifulSoup(html_content, "html.parser")
        for tag in soup.find_all(["video", "source", "a"]):
            src = tag.get("src") or tag.get("href")
            if src and any(ext in src.lower() for ext in [".mp4", ".m3u8", ".m3u"]):
                full_url = urljoin(page_url, src)
                found_links.append(full_url)

        # إزالة التكرار مع الحفاظ على الترتيب
        unique_links = list(dict.fromkeys(found_links))

        videos = []
        for link in unique_links:
            lower_link = link.lower()
            if ".m3u8" in lower_link:
                fmt = "m3u8"
            elif ".m3u" in lower_link:
                fmt = "m3u"
            else:
                fmt = "mp4"

            videos.append({"url": link, "format": fmt})

        return {
            "source_url": page_url,
            "total_found": len(videos),
            "videos": videos,
        }

    except Exception as e:
        return {"source_url": page_url, "error": str(e)}


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target_url = sys.argv[1].strip()
    else:
        target_url = input("أدخل رابط الصفحة: ").strip()

    data = extract_video_links(target_url)
    json_output = json.dumps(data, indent=4, ensure_ascii=False)

    print("\nالنتيجة بصيغة JSON:")
    print(json_output)

    output_file = "extracted_videos.json"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(json_output)

    print(f"\nتم حفظ النتيجة في الملف: {output_file}")
