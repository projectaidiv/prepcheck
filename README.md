# 🦷 PrepCheck — فاحص جودة تحضير التاج بالذكاء الاصطناعي

موقع بياخد **نوع السن + مادة التاج + قياسات التحضير** ويقيّم جودة التحضير قبل عمل التاج: **مقبول / يحتاج تعديل / مرفوض**، مع ورقة فحص بنصائح لكل بند ورسم لمقطع السن بيتغير لحظيًا. عربي + إنجليزي، وضع أبيض فقط.

> ⚠️ مشروع تعليمي. الموديل متدرب على **داتا مولَّدة** من المعايير المنشورة (مفيش داتا حقيقية متاحة)، والنتيجة مش بديل عن تقييم المشرف.

## 📁 محتويات المشروع

| الملف | وظيفته |
|---|---|
| `app.py` | واجهة الموقع (Streamlit) |
| `drawing.py` | رسم مقطع التحضير (SVG) |
| `standards.py` | ⭐ المعايير ومحرك القواعد (مصدر الحقيقة الوحيد) |
| `advice.py` / `translations.py` | نصائح التعديل ونصوص الواجهة (عربي/English) |
| `model_utils.py` | تحميل الموديل والتنبؤ |
| `model/` | `crown_model.joblib` + `model_meta.json` (جاهزين) |
| `training/train_model.py` | توليد الداتا + التدريب + التقييم |
| `training/train_model_colab.ipynb` | نفس التدريب على Google Colab |
| `training/build_guide.py` | بيولّد `GUIDE_AR.md` بالأرقام الحقيقية |
| `reports/` | `results.json`، الصور، الداتا المولَّدة |
| `tests/test_standards.py` | اختبارات محرك القواعد |
| `GUIDE_AR.md` | دليل المناقشة (أسئلة الدكتور) |
| `docs/` | التقرير العربي للدكتور |

## 🚀 التشغيل على جهازك

```bash
pip install -r requirements.txt
streamlit run app.py
```
(Python 3.10 – 3.12)

الاختبارات: `python tests/test_standards.py`

## 🧠 إعادة التدريب (اختياري، الموديل جاهز أصلًا)

**على جهازك:**
```bash
pip install scikit-learn==1.6.1 pandas numpy matplotlib joblib
python training/train_model.py
python training/build_guide.py
```

**على Colab:** ارفع `training/train_model_colab.ipynb` ← **Runtime ← Run all**، وارفع ملف zip المشروع لما يطلب. مش محتاج GPU ولا حساب Kaggle (الداتا بتتولّد، مفيش تحميل).

> الـ seed ثابت (42)، فنفس الإصدارات هتدّي نفس الأرقام. لو غيّرت أي رقم في `standards.py` أعد التدريب وبعدها شغّل `build_guide.py`.

## ☁️ الرفع على GitHub ثم Streamlit Cloud

1. اعمل Repository جديد على https://github.com (يفضّل **Public**).
2. ارفع **كل محتويات** فولدر المشروع (بما فيها `model/` و`.streamlit/`).
   - **من غير Git LFS**: ملف الموديل حوالي 6.5 MB وGitHub بيقبله عادي. ماتضيفش `.gitattributes`.
3. ادخل https://share.streamlit.io ← **Create app** ← اختار الـ Repository والـ Branch (`main`) وفي **Main file path** اكتب `app.py`.
4. من **Advanced settings** اختار **Python 3.11** ← **Deploy**.
5. استنى لحد ما الموقع يشتغل، وخد الرابط.

## 🛠️ مشاكل شائعة

| المشكلة | الحل |
|---|---|
| "ملف الموديل غير موجود" | تأكد إن `crown_model.joblib` و `model_meta.json` جوه فولدر `model` |
| "حدثت مشكلة أثناء تحميل الموديل" | غالبًا اختلاف إصدار scikit-learn: لازم `scikit-learn==1.6.1` زي `requirements.txt` |
| الموديل اتحمّل كملف نصي صغير جدًا (بضع بايتات) | ده Git LFS pointer. ارفع الملف الحقيقي عادي بدون LFS |
| الأرقام المرجعية مختلفة عن مرجع القسم | عدّلها في `standards.py` ثم أعد التدريب |

## ⚠️ حدود المشروع
تاج واحد (3 مواد، 3 أنواع أسنان) · داتا مولَّدة مش حالات مرضى · الأرقام المرجعية استرشادية · الدقة تعتمد على دقة القياس · مش بديل عن المشرف الإكلينيكي.
