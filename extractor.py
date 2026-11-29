import argparse
import json
import re
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

VIDEO_URL_PATTERN = re.compile(
    r"""https?://[^\s"'<>\\]+?(?:\.(?:mp4|m3u8|m3u|mpd)|/(?:playlist|master|manifest)(?:\.m3u8|\.mpd)?)(?:\?[^\s"'<>\\]*)?""",
    re.IGNORECASE,
)

STREAM_HINT_PATTERN = re.compile(
    r"""(?:\.m3u8|\.mpd|\.mp4|\.m3u|/playlist|/master|/manifest|mime=video|video/mp4|application/vnd\.apple\.mpegurl|application/dash\+xml)""",
    re.IGNORECASE,
)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

PLAY_SELECTORS = [
    ".jw-icon-display",
    ".vjs-big-play-button",
    ".plyr__control--overlaid",
    ".fp-play",
    ".play-button",
    ".play-btn",
    ".play",
    "[aria-label*='play' i]",
    "[title*='play' i]",
    "button",
    "video",
    "#player",
]


def detect_format(url: str, mime_or_type: str = "") -> str:
    combined = f"{url} {mime_or_type}".lower()
    if ".m3u8" in combined or "mpegurl" in combined:
        return "m3u8"
    if ".mpd" in combined or "dash+xml" in combined:
        return "mpd"
    if ".m3u" in combined:
        return "m3u"
    return "mp4"


def clean(text: str) -> str:
    return text.replace("\\/", "/").replace("\\u002F", "/").replace("&amp;", "&")


def attach_popup_guard(page) -> None:
    def on_popup(popup):
        try:
            popup.close()
        except Exception:
            pass
    page.on("popup", on_popup)


def try_play(page, rounds: int = 2) -> None:
    """يحاول تشغيل الفيديو في الصفحة وفي كل الإطارات (iframes) دون إغراق الصفحة بالنقر على body."""
    for _ in range(rounds):
        for frame in page.frames:
            try:
                frame.evaluate(
                    "() => document.querySelectorAll('video').forEach(v => "
                    "{ v.muted = true; const p = v.play(); if (p) p.catch(() => {}); })"
                )
            except Exception:
                pass
            for selector in PLAY_SELECTORS:
                try:
                    loc = frame.locator(selector).first
                    if loc.count() > 0:
                        loc.click(timeout=700, force=True)
                        break
                except Exception:
                    continue
        page.wait_for_timeout(1200)


def collect(page_url, wait_seconds, headless, max_embeds):
    found = {}

    def add(url, referer, source, headers=None, fmt=None):
        url = clean(url).strip()
        if not url.startswith(("http://", "https://")):
            return
        hdrs = headers or {}
        resolved_referer = hdrs.get("referer") or hdrs.get("Referer") or referer
        cookie_val = hdrs.get("cookie") or hdrs.get("Cookie") or ""
        ua_val = hdrs.get("user-agent") or hdrs.get("User-Agent") or USER_AGENT

        if url not in found:
            entry = {
                "url": url,
                "format": fmt or detect_format(url),
                "referer": resolved_referer,
                "user_agent": ua_val,
                "source": source,
            }
            if cookie_val:
                entry["cookie"] = cookie_val
            found[url] = entry
        else:
            if not found[url].get("referer") and resolved_referer:
                found[url]["referer"] = resolved_referer
            if cookie_val and not found[url].get("cookie"):
                found[url]["cookie"] = cookie_val

    with sync_playwright() as p:
        browser = None
        for channel in ("chrome", "msedge", None):
            try:
                if channel:
                    browser = p.chromium.launch(channel=channel, headless=headless)
                else:
                    browser = p.chromium.launch(headless=headless)
                break
            except Exception:
                continue
        if browser is None:
            raise RuntimeError(
                "لم يتم العثور على متصفح. ثبّت Google Chrome أو Microsoft Edge، "
                "أو شغّل: python -m playwright install chromium"
            )
        context = browser.new_context(user_agent=USER_AGENT, ignore_https_errors=True)

        current = {"referer": page_url, "source": "page"}

        def handle_request(request):
            req_url = request.url
            req_type = request.resource_type
            if VIDEO_URL_PATTERN.search(req_url) or (
                req_type in ("media", "xhr", "fetch") and STREAM_HINT_PATTERN.search(req_url)
            ):
                add(
                    req_url,
                    current["referer"],
                    current["source"],
                    headers=request.headers,
                )

        def handle_response(response):
            resp_url = response.url
            ct = response.headers.get("content-type", "")
            if VIDEO_URL_PATTERN.search(resp_url) or STREAM_HINT_PATTERN.search(f"{resp_url} {ct}"):
                add(
                    resp_url,
                    current["referer"],
                    current["source"],
                    headers=response.request.headers,
                    fmt=detect_format(resp_url, ct),
                )

        context.on("request", handle_request)
        context.on("response", handle_response)

        page = context.new_page()
        attach_popup_guard(page)
        page.goto(page_url, wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(wait_seconds * 1000)
        try_play(page)

        embeds = []
        for frame in page.frames:
            try:
                html = clean(frame.content())
            except Exception:
                continue
            for m in VIDEO_URL_PATTERN.findall(html):
                add(m, frame.url or page_url, "page" if frame == page.main_frame else "iframe")
            if frame != page.main_frame and frame.url.startswith("http"):
                embeds.append(frame.url)

        try:
            for src in page.eval_on_selector_all(
                "iframe[src]", "els => els.map(e => e.getAttribute('src'))"
            ):
                if src:
                    full = urljoin(page_url, src.strip())
                    if full.startswith("http"):
                        embeds.append(full)
        except Exception:
            pass

        embeds = list(dict.fromkeys(embeds))[:max_embeds]

        embed_report = []
        for embed_url in embeds:
            before = len(found)
            current["referer"] = embed_url
            current["source"] = embed_url
            sub = context.new_page()
            attach_popup_guard(sub)
            try:
                sub.set_extra_http_headers({"Referer": page_url})
                sub.goto(embed_url, wait_until="domcontentloaded", timeout=25000)
                sub.wait_for_timeout(min(wait_seconds, 5) * 1000)
                try_play(sub)
                for frame in sub.frames:
                    try:
                        html = clean(frame.content())
                    except Exception:
                        continue
                    for m in VIDEO_URL_PATTERN.findall(html):
                        add(m, embed_url, embed_url)
                status = "ok"
            except Exception as exc:
                status = f"error: {exc}".splitlines()[0]
            finally:
                try:
                    sub.close()
                except Exception:
                    pass
            embed_report.append(
                {"embed": embed_url, "new_links": len(found) - before, "status": status}
            )

        browser.close()

    return list(found.values()), embed_report


def extract_live_links(
    page_url: str, wait_seconds: int = 8, headless: bool = True, max_embeds: int = 10
) -> dict:
    try:
        videos, embed_report = collect(page_url, wait_seconds, headless, max_embeds)
        result = {
            "source_url": page_url,
            "total_found": len(videos),
            "videos": videos,
        }
        if embed_report:
            result["embeds_checked"] = embed_report
        if not videos:
            result["note"] = (
                "لم يتم العثور على روابط. جرّب زيادة --wait أو شغّل مع --show "
                "لمشاهدة المتصفح والضغط على زر التشغيل يدوياً."
            )
        return result
    except Exception as exc:
        return {"source_url": page_url, "error": str(exc)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="استخراج روابط الفيديو الحية (mp4 / m3u8 / m3u / mpd)")
    parser.add_argument("url", nargs="?", help="رابط الصفحة")
    parser.add_argument("--wait", type=int, default=8, help="ثواني الانتظار بعد فتح الصفحة")
    parser.add_argument("--max-embeds", type=int, default=10, help="أقصى عدد من المشغّلات المضمَّنة")
    parser.add_argument("--show", action="store_true", help="إظهار نافذة المتصفح")
    args = parser.parse_args()

    target_url = (args.url or input("أدخل رابط الصفحة: ")).strip()
    data = extract_live_links(
        target_url,
        wait_seconds=args.wait,
        headless=not args.show,
        max_embeds=args.max_embeds,
    )
    output_json = json.dumps(data, indent=4, ensure_ascii=False)

    print("\nالنتيجة بصيغة JSON:")
    print(output_json)

    output_file = "extracted_videos.json"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(output_json)

    print(f"\nتم حفظ النتيجة في الملف: {output_file}")

    streams = [v for v in data.get("videos", []) if v["format"] in ("m3u8", "mp4", "mpd")]
    if streams:
        best = next((v for v in streams if "master" in v["url"].lower()), streams[0])
        print("\nأمر التحميل (انسخه كما هو):\n")
        cookie_part = f' -headers "Cookie: {best[\"cookie\"]}"' if best.get("cookie") else ""
        print(
            f'ffmpeg -user_agent "{best.get(\"user_agent\", USER_AGENT)}" '
            f'-headers "Referer: {best[\"referer\"]}"{cookie_part} -i "{best[\"url\"]}" -c copy video.mp4'
        )
