# جسر (Jisr)

تطبيق تحكم عن بُعد لأجهزة Android، مبني على محرك [RustDesk](https://github.com/rustdesk/rustdesk) 1.5.5.
المشروع غير تابع لفريق RustDesk ولا يدّعي ملكية محركه. الترخيص: AGPL-3.0 (ملف LICENSE).

## كيف يعمل المستودع
لا تُنسخ شيفرة RustDesk هنا. أثناء البناء تُجلب من إصدار مثبّت، ثم تُطبَّق عليها تعديلات `scripts/apply_jisr.py` وملفات `overlay/`.
الشيفرة المعدّلة كاملة تُرفق مع كل بناء باسم `source`.

## البناء
تبويب **Actions** ← **Build Android** ← **Run workflow**.

- `jisr`: تطبيق جسر.
- `original`: ‏RustDesk دون تعديل، للمقارنة والاختبار.

النتيجة في قسم **Artifacts** أسفل صفحة التشغيل. للهواتف الحديثة استخدم ملف `arm64`.

## التوقيع (اختياري للتجربة، لازم للنشر)
أضف في Settings ← Secrets and variables ← Actions ← Secrets:
`ANDROID_SIGNING_KEY` (ملف المفتاح بصيغة base64)، `ANDROID_ALIAS`، `ANDROID_KEY_STORE_PASSWORD`، `ANDROID_KEY_PASSWORD`.
بدونها يُوقَّع APK بمفتاح تجريبي يتغير مع كل بناء (احذف النسخة السابقة قبل التثبيت) ولا يُنتج AAB.

## الخادم الخاص
شغّل `server/docker-compose.yml` على خادم عام، ثم إما أدخل العنوان والمفتاح من إعدادات التطبيق،
أو أضف المتغيرين `JISR_SERVER` و`JISR_KEY` (تبويب Variables) ليُدمجا في البناء.
حتى ذلك يستخدم التطبيق خوادم RustDesk العامة.

الحالة والمراحل: `docs/STATUS.md`
