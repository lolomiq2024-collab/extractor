# مستخرج روابط الفيديو المباشرة (Video Link Extractor)

أداة لاستخراج روابط ملفات الفيديو المباشرة بصيغ (`mp4`, `m3u`, `m3u8`) من صفحات الويب وتصديرها بصيغة **JSON**، مع دعم التقاط الروابط المؤقتة الحية عبر متصفح Playwright عند كل تشغيل.

## محتويات المستودع
- `index.html`: واجهة ويب تفاعلية تعمل في المتصفح (ويمكن نشرها عبر GitHub Pages).
- `extractor.py`: سكربت Python يفتح الصفحة في متصفح Chromium لالتقاط طلبات الشبكة الحية للروابط المؤقتة (`mp4`, `m3u8`, `m3u`) مع حفظ المرجع (`referer`).
- `requirements.txt`: المكتبات المطلوبة لتشغيل سكربت Python.

## طريقة الاستخدام

### 1. عبر بايثون (التقاط الروابط المؤقتة الحية)
1. ثبّت المتطلبات ومتصفح Chromium:
```bash
pip install -r requirements.txt
playwright install chromium
```
2. شغّل الأداة في كل مرة تحتاج فيها إلى رابط حديث:
```bash
python extractor.py "https://example.com/video-page"
```
سيتم عرض النتائج بصيغة JSON وحفظها في `extracted_videos.json`.

### 2. عبر المتصفح (Web UI)
يمكن فتح `index.html` أو تفعيل **GitHub Pages** من إعدادات المستودع (`Settings > Pages`).
