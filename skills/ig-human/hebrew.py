#!/usr/bin/env python3
"""
hebrew.py - Hebrew support for the ig-* scripts. Local addition, not part of
the upstream repo. Standard library only.

The word lists and thresholds here are hand-written estimates. They were never
measured against a corpus of real Hebrew hooks, so treat every Hebrew score as
a rough checklist, not as evidence.
"""

import re
import sys

LETTER = "א-ת"
NIQQUD_RE = re.compile("[֑-ׇֽֿׁׂׅׄ]")
HE_CHAR_RE = re.compile(f"[{LETTER}]")
LATIN_CHAR_RE = re.compile("[A-Za-z]")
# One word, Hebrew or Latin. Inner quote marks keep acronyms whole.
WORD_RE = re.compile(
    f"[A-Za-z0-9$%₪{LETTER}]+"
    f"(?:['’\"״׳\\-־][A-Za-z0-9%{LETTER}]+)*['׳]?")
# Direction marks are legitimate in right-to-left text.
BIDI_KEEP = {"‎", "‏"}
PREFIXES = "והשבלכמ"      # ו ה ש ב ל כ מ

WPM = 145                  # assumed speaking rate, not measured


def _set(s):
    return set(s.split())


NUMBER_WORDS = _set(
    "אפס שניים שתיים שני שתי שלוש שלושה ארבע ארבעה חמש חמישה שש שישה שבע שבעה "
    "שמונה תשע תשעה עשר עשרה עשרים שלושים ארבעים חמישים שישים שבעים שמונים "
    "תשעים מאה מאתיים אלף אלפיים אלפים מיליון מיליארד חצי כפול")
MONEY_WORDS = _set(
    "שקל שקלים ש\"ח ש״ח דולר דולרים אחוז אחוזים אגורות הכנסה הכנסות רווח משכורת שכר")
STAKES = _set(
    "לא אל אין בלי אף טעות טעויות טעיתי הפסדתי הפסד להפסיד מפסידים מפסידה עלה עולה "
    "נכשל נכשלתי כישלון תפסיקו תפסיקי תפסיק להפסיק עזבתי פוטרתי מחקתי חינם שילמתי "
    "חסכתי לחסוך אסור גרוע הגרוע שונא בזבוז בזבזתי עוקץ שקר שקרים האמת סוד סודות "
    "מוסתר לפני עד במקום אבל חוץ אלא בעיה סיכון סכנה אזהרה זהירות חרטה צריך רק כבר "
    "עדיין לעולם מול נגד בעצם כואב נזק הורס הורסת אף-אחד")
WEAK_OPENERS = [
    "אז", "אוקיי", "אוקי", "טוב", "היי", "הי", "שלום", "אהלן", "חברים", "חברות",
    "יאללה", "היום", "בעצם", "האמת", "תקשיבו", "תקשיבי", "רציתי", "רצינו",
    "אחד הדברים", "הרבה אנשים", "בסרטון הזה", "בריל הזה", "ברוכים הבאים",
    "ברוכות הבאות", "אתם יודעים", "את יודעת", "שאלתם פעם", "האם",
]
IMPERATIVES = _set(
    "תפסיקו תפסיקי תפסיק תנסו תנסי תשמרו תשמרי תעתיקו תעתיקי תבדקו תבדקי תראו תראי "
    "שימו שימי קחו קחי תשלחו תשלחי תמחקו תמחקי תבנו תכתבו תכתבי תתחילו תתחילי אל "
    "תזכרו תזכרי גלו גלי")
ADDRESS = _set(
    "אתה אתם אתן לך לכם לכן שלך שלכם שלכן אותך אתכם אתכן בשבילך בשבילכם עליך עליכם אצלך אצלכם")
FIRST_PERSON = _set("אני אנחנו לי לנו שלי שלנו אותי אותנו אצלי אצלנו")
STOPWORDS = _set(
    "של את עם על אל לא כן זה זו זאת הוא היא הם הן אני אתה אנחנו אתם אתן כל גם רק אבל "
    "או אם כי מה מי איך למה יש אין היה הייתה יהיה כמו יותר מאוד כבר עוד אז לי לך לו "
    "לה לנו שלי שלך שלו שלה בין עד אחד אחת")

DEALBREAKERS = [
    (re.compile(r"^\s*(?:תפסיקו|תפסיקי|תפסיק|אל תמשיכו|אל תמשיכי)\s+לגלול|^\s*אל\s+(?:תגללו|תגללי|תגלול)"),
     "Opens with \"stop scrolling\" in Hebrew. Asking for attention proves you have not earned it."),
    (re.compile(r"(?:בסרטון|בריל|בסרטון של היום)\s+(?:הזה|של היום)?|(?:אני\s+)?(?:הולך|הולכת|עומד|עומדת)\s+(?:להראות|ללמד)\s+(?:לכם|לכן|לך)"),
     "Video preamble. Delete it and open on the payoff."),
    (re.compile(r"^\s*(?:היי|הי|שלום|אהלן|מה נשמע|מה קורה|ברוכים הבאים|ברוכות הבאות)(?![א-ת])"),
     "Greeting. Nobody came to the feed to be greeted."),
]

# Hebrew calls to action, in the same labels caption.py uses.
ASKS = [
    (re.compile(r"(?:תגיבו|תגיבי|הגיבו|כתבו|כתבי|תכתבו|תכתבי)\s+(?:לי\s+)?(?:את המילה\s+|\")?\S+\s*(?:בתגובות|למטה)?"), "comment a keyword"),
    (re.compile(r"(?:שלחו|שלחי|תשלחו|תשלחי|שלח|דברו|דברי)\s+(?:לי|לנו|אלינו|אליי)?\s*(?:הודעה|בפרטי|וואטסאפ)|(?:לפרטים\s+)?בפרטי"), "DM me"),
    (re.compile(r"(?:שמרו|שמרי|תשמרו|תשמרי)\s+(?:את\s+)?(?:זה|הפוסט|הסרטון|לאחר כך|להמשך)"), "save this"),
    (re.compile(r"(?:שתפו|שתפי|תשתפו|תשתפי)(?![א-ת])|(?:תשלחו|תשלחי|שלחו|שלחי)\s+(?:את זה\s+)?ל(?:חברה|חבר|מישהי|מישהו)"), "share this"),
    (re.compile(r"(?:עקבו|עקבי|תעקבו|תעקבי)(?![א-ת])"), "follow"),
    (re.compile(r"(?:לינק|קישור|הקישור|הלינק)\s+(?:בביו|בפרופיל)"), "link in bio"),
    (re.compile(r"(?:החליקו|החליקי|תחליקו|תחליקי|דפדפו|דפדפי)(?![א-ת])"), "swipe or tap"),
    (re.compile(r"(?:ספרו|ספרי|תספרו|תספרי)\s+לי|מה (?:אתם|את|דעתכם|דעתך)[^?\n]{0,40}\?"), "answer a question"),
]

FILLER_TAGS = {"#ויראלי", "#ויראל", "#פוריו", "#אינסטגרם", "#רילס", "#ישראל",
               "#לייק", "#עקבו", "#טרנד", "#אהבה"}


def utf8_io():
    """Windows consoles default to a legacy code page that cannot print Hebrew."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def is_hebrew(text):
    he = len(HE_CHAR_RE.findall(text))
    return he > 0 and he >= len(LATIN_CHAR_RE.findall(text)) * 0.5


def strip_niqqud(text):
    return NIQQUD_RE.sub("", text)


def words(text):
    return WORD_RE.findall(re.sub(r"(?<=\d),(?=\d)", "", strip_niqqud(text)))


def variants(token):
    """The token, then the token with up to two attached prefix letters removed."""
    out = [token]
    t = token
    for _ in range(2):
        if len(t) > 2 and t[0] in PREFIXES:
            t = t[1:]
            out.append(t)
        else:
            break
    return out


def member(token, vocab):
    """The form of token found in vocab, or None. Short words must match whole."""
    for i, v in enumerate(variants(token)):
        if v in vocab and (i == 0 or len(v) >= 3):
            return v
    return None


def concrete_markers(text):
    """Numbers, prices, spoken quantities and Latin brand names. Hebrew has no
    capital letters, so Hebrew personal and place names cannot be detected."""
    nums = re.findall(r"[$₪]?\s?\d[\d,.]*\s?[%₪]?", text)
    latin = re.findall(r"(?<![#@A-Za-z0-9_])[A-Za-z]{3,}", text)
    spoken = [w for w in words(text)
              if member(w, NUMBER_WORDS) or member(w, MONEY_WORDS)]
    return [n.strip() for n in nums] + sorted(set(latin)) + spoken


def stakes_markers(text):
    found = [member(w, STAKES) for w in words(text)]
    out = sorted({f for f in found if f})
    if re.search(r"\d\s?₪|₪\s?\d|\$\s?\d|\d\s?(?:שקל|ש\"ח|ש״ח)", text):
        out.append("a price")
    return out


def weak_opener(text):
    w = words(text)
    opener = " ".join(w[:2])
    for weak in WEAK_OPENERS:
        if " " in weak:
            if opener.startswith(weak):
                return weak
        elif w and w[0] == weak:
            return weak
    return None


def payload_index(text):
    for i, w in enumerate(words(text)):
        if (re.search(r"\d", w) or member(w, STAKES) or member(w, NUMBER_WORDS)
                or member(w, MONEY_WORDS)):
            return i
    return None


def address(text):
    w = words(text)
    if not w:
        return 0.0, "empty"
    # "את" is usually the object marker. It means "you" only in these positions.
    fem = w[0] == "את" or bool(re.search(r"(?:^|\s)(?:אם|גם|כש|ואם) את(?=\s)|(?:^|\s)(?:כשאת|שאת|ואת)\s+(?:לא|רוצה|צריכה|עדיין)", text))
    if fem or any(x in ADDRESS or (x[:1] in "ושכ" and x[1:] in ADDRESS) for x in w):
        return 100.0, "speaks to the viewer"
    if w[0] in IMPERATIVES:
        return 90.0, f"imperative opener ({w[0]})"
    if any(x in FIRST_PERSON for x in w):
        return 70.0, "first person, no viewer named"
    return 35.0, "no viewer detected (Hebrew verbs addressed without a pronoun are not detected)"


def lexicon_pattern(entry):
    """Match a Hebrew lexicon entry as whole words, allowing a leading vav."""
    body = re.escape(entry["find"]).replace(r"\ ", r"\s+")
    tail = "" if entry.get("attach") else f"(?![{LETTER}])"
    return re.compile(f"(?<![{LETTER}])(ו?){body}{tail}")
