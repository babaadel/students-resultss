"""ربط منصة نتائج التلاميذ بمنصة «مدرستي».

تقرأ هذه الوحدة الملف results.json الذي تصدّره «مدرستي» (زر «تصدير results.json»)،
وتعرض لكل تلميذ كشفه الفردي بنفس تصميم «مدرستي» تمامًا: الكشف نفسه يأتي جاهزًا
داخل الملف، فلا يلزم تعديل هذه المنصة إذا تغيّر التصميم في «مدرستي».
"""
import html
import json
import os
import re
import unicodedata

RESULTS_JSON = "results.json"
EXAM_LABELS = {"1": "📝 الامتحان الأول", "2": "📝 الامتحان الثاني", "3": "🏆 الامتحان الأخير"}
EXAM_FILE = {"1": "الاول", "2": "الثاني", "3": "الاخير"}
MIN_NAME_LEN = 3      # أقل عدد حروف للبحث بالاسم
MAX_CHOICES = 6       # أكثر عدد أسماء تُعرض للاختيار (لحماية خصوصية بقية التلاميذ)

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_MARKS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")


def load_results(path=RESULTS_JSON):
    """يرجع محتوى results.json، أو None إن لم يوجد الملف. يرفع ValueError إن كان تالفًا."""
    if not os.path.exists(path):
        return None
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise ValueError(f"تعذّرت قراءة {path}: {e}")
    if not isinstance(data, dict) or not isinstance(data.get("students"), list):
        raise ValueError(f"الملف {path} ليس بصيغة «مدرستي» المتوقعة")
    return data


def norm(text):
    """توحيد النص للبحث: بلا تشكيل أو تطويل، وتوحيد الألف والياء والتاء المربوطة والأرقام."""
    t = unicodedata.normalize("NFKC", str(text or "")).translate(_AR_DIGITS)
    t = _MARKS.sub("", t)
    t = re.sub("[أإآٱ]", "ا", t).replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"\s+", " ", t).strip().lower()


def search(data, query):
    """يرجع قائمة التلاميذ المطابقين: الرقم المدرسي بالضبط أولًا، وإلا كل كلمات الاسم (بأي ترتيب)."""
    q = norm(query)
    if not q:
        return []
    students = data.get("students", [])
    by_num = [s for s in students if s.get("num") and norm(s["num"]) == q]
    if by_num:
        return by_num
    if len(q.replace(" ", "")) < MIN_NAME_LEN:
        return []
    words = q.split(" ")
    return [s for s in students if all(w in norm(s.get("name", "")) for w in words)]


def exam_keys(student):
    """أرقام الامتحانات المتاحة للتلميذ مرتبةً."""
    return sorted(str(k) for k in (student.get("cards") or {}).keys())


def card_html(data, student, exam, toolbar=True):
    """صفحة HTML كاملة لكشف التلميذ في امتحان معيّن (نفس كشف «مدرستي» وجاهز للطباعة)."""
    card = (student.get("cards") or {}).get(str(exam), "")
    card = card.replace("{{LOGO}}", data.get("logo", ""))
    bar = '<div class="tb"><button onclick="window.print()">🖨️ طباعة</button></div>' if toolbar else ""
    title = html.escape(f"كشف {student.get('name', '')}")
    return (
        '<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{title}</title><style>"
        "@import url('https://fonts.googleapis.com/css2?family=Tajawal:wght@400;700;800&display=swap');"
        "body{font-family:'Tajawal',sans-serif;margin:0;padding:10px;background:#f3f4f6}"
        ".tb{max-width:560px;margin:0 auto 10px;text-align:center}"
        ".tb button{font-family:inherit;font-size:14px;font-weight:700;padding:9px 18px;border:none;"
        "border-radius:6px;background:#006233;color:#fff;cursor:pointer}"
        f"{data.get('css', '')}"
        "@media print{body{background:#fff;padding:0}.tb{display:none}}"
        "@page{size:A4 portrait;margin:0}@media print{body{padding:8mm 10mm!important;box-sizing:border-box}}"
        # عند الطباعة يملأ كشف التلميذ الورقة كلها (في «مدرستي» يبقى بنصف ورقة لطباعة كشفين في الورقة)
        "@media print{"
        ".bul.bz{display:flex!important;flex-direction:column;min-height:271mm;box-sizing:border-box;page-break-after:auto!important;break-after:auto!important}"
        ".bul.bz .bz-main{flex:1}"
        ".bul.bz .bul-side,.bul.bz:not(.bulc) .bul-side{font-size:15px!important;line-height:1.5!important}"
        ".bul.bz .bul-logo,.bul.bz:not(.bulc) .bul-logo{width:86px!important;height:86px!important}"
        ".bz-bar b{font-size:28px!important}.bz-bar span{font-size:17px!important}"
        ".bz-who b{font-size:20px!important}.bz-who small{font-size:13px!important}"
        ".bul.bz table.bz-t th,.bul.bz table.bz-t td,.bul.bz:not(.bulc) table.bz-t th,.bul.bz:not(.bulc) table.bz-t td{font-size:18px!important}"
        ".bz-c span,.bz-c em{font-size:14px!important}.bz-c b{font-size:30px!important}.bz-top>.bz-c.rk b{font-size:42px!important}"
        ".bz-c.gen span{font-size:16px!important}.bz-c.gen b{font-size:24px!important}.bz-c.rsl b{font-size:24px!important}"
        ".bul.bz table.bz-t .v,.bul.bz table.bz-t .v b,.bul.bz table.bz-t .v i{font-size:24px!important}"
        ".bul.bz .bul-sign,.bul.bz:not(.bulc) .bul-sign{font-size:16px!important}"
        "}"
        f"</style></head><body>{bar}{card}</body></html>"
    )


def final_message(student):
    """نص النتيجة النهائية (الامتحان الأخير) بالمذكر أو المؤنث، مع نوع الصندوق: ok / no / None."""
    r = (student.get("res") or {}).get("3", "")
    fem = bool(student.get("fem"))
    if r == "p":
        return "ok", "ناجحة" if fem else "ناجح"
    if r == "f":
        return "no", "راسبة" if fem else "راسب"
    if r == "w":
        return "wk", "مزيد من العمل"
    return None, ""


def render(st, data):
    """واجهة البحث وعرض الكشف الفردي (تُستدعى من app.py)."""
    import streamlit.components.v1 as components

    st.markdown('<div class="search-container">', unsafe_allow_html=True)
    query = st.text_input(
        "🔍 أدخل رقم التلميذ المدرسي أو الاسم الكامل:",
        placeholder="مثال: 2183787 أو أحمد محمد",
        key="mp_query",
    )
    if st.button("🔎 استعلام عن النتيجة", key="mp_go"):
        st.session_state["mp_q"] = query
    st.markdown("</div>", unsafe_allow_html=True)

    q = st.session_state.get("mp_q", "")
    if not q:
        st.info("اكتب رقم التلميذ المدرسي أو اسمه الكامل ثم اضغط «استعلام عن النتيجة».")
        return
    matches = search(data, q)
    if not matches:
        st.error(f"❌ لم يتم العثور على نتيجة لـ '{q}'. تأكد من الرقم أو اكتب الاسم كاملًا.")
        return
    if len(matches) > MAX_CHOICES:
        st.warning("هناك أسماء كثيرة مطابقة، اكتب الاسم كاملًا أو رقم التلميذ المدرسي.")
        return
    student = matches[0]
    if len(matches) > 1:
        idx = st.selectbox(
            "اختر التلميذ:",
            list(range(len(matches))),
            format_func=lambda i: f"{matches[i].get('name', '')} — {matches[i].get('cls', '')}",
            key="mp_pick",
        )
        student = matches[idx]

    st.divider()
    st.header(f"مرحباً، {student.get('name', '')} 👋")
    st.info(f"رقم التلميذ: **{student.get('num') or 'غير متوفر'}** — القسم: **{student.get('cls', '')}**")

    exams = exam_keys(student)
    if not exams:
        st.warning("لم تُنشر نتائج هذا التلميذ بعد.")
        return
    tabs = st.tabs([EXAM_LABELS.get(e, f"الامتحان {e}") for e in exams])
    for tab, e in zip(tabs, exams):
        with tab:
            page = card_html(data, student, e)
            components.html(page, height=1150, scrolling=True)
            st.download_button(
                label="🖨️ تحميل الكشف للطباعة",
                data=page,
                file_name=f"كشف_{EXAM_FILE.get(e, e)}_{student.get('name', '')}.html",
                mime="text/html",
                key=f"mp_dl_{e}",
            )
            if e == "3":
                kind, word = final_message(student)
                if kind == "ok":
                    st.markdown(
                        f'<div class="success-box">🏆 النتيجة النهائية للعام الدراسي: {word} 🎈</div>',
                        unsafe_allow_html=True,
                    )
                    st.balloons()
                elif kind == "no":
                    st.markdown(
                        f'<div class="fail-box">😔 النتيجة النهائية للعام الدراسي: {word} 💔</div>',
                        unsafe_allow_html=True,
                    )
                elif kind == "wk":
                    st.info(f"النتيجة النهائية للعام الدراسي: {word}")

    stamp = str(data.get("updated", ""))[:10]
    if stamp:
        st.caption(f"آخر تحديث للنتائج: {stamp}")
