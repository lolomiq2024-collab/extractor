# مستخرج روابط الفيديو المباشرة (Video Link Extractor)

أداة خفيفة لاستخراج روابط ملفات الفيديو المباشرة بصيغ (`mp4`, `m3u`, `m3u8`) من صفحات الويب وتصديرها بصيغة **JSON**.

## محتويات المستودع
- `index.html`: واجهة ويب تفاعلية تعمل مباشرة في المتصفح (ويمكن استضافتها مجاناً عبر GitHub Pages).
- `extractor.py`: سكربت Python للتشغيل المحلي عبر سطر الأوامر (يتجاوز قيود CORS الخاصة بالمتصفحات).
- `requirements.txt`: المكتبات المطلوبة لتشغيل سكربت Python.

## طريقة الاستخدام

### 1. عبر المتصفح (Web UI)
يمكنك فتح ملف `index.html` مباشرة في متصفحك، أو تفعيل **GitHub Pages** من إعدادات المستودع (Settings > Pages) للحصول على رابط مباشر للأداة.

### 2. عبر بايثون (Python CLI)
1. ثبّت المتطلبات:
```bash
pip install -r requirements.txt
```
2. شغّل الأداة:
```bash
python extractor.py "https://example.com/video-page"
```
سيتم عرض النتائج على الشاشة وحفظها تلقائياً في ملف `extracted_videos.json`.

## مثال على المخرجات (JSON)
```json
{
    "source_url": "https://example.com/video-page",
    "total_found": 2,
    "videos": [
        {
            "url": "https://cdn.example.com/stream/playlist.m3u8",
            "format": "m3u8"
        },
        {
            "url": "https://cdn.example.com/files/video.mp4",
            "format": "mp4"
        }
    ]
}
```
