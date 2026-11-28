"""Extract a candidate profile from an uploaded CV (PDF, DOCX, TXT, MD).

Everything here is a best guess from the text: name, contact details, current role,
skills and years of experience. Recruiters can correct any field afterwards.
"""
import io
import re
import zipfile
from dataclasses import dataclass, field
from datetime import date
from typing import Optional

SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".txt", ".md")
MAX_CV_BYTES = 5 * 1024 * 1024

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)")
LINKEDIN = re.compile(r"(?:https?://)?(?:[a-z]{2,3}\.)?linkedin\.com/in/[\w-]+/?", re.I)
GITHUB = re.compile(r"(?:https?://)?github\.com/[\w-]+/?", re.I)

# Canonical skill -> spellings to look for.
SKILLS = {
    "Python": ["python"], "Java": ["java"], "JavaScript": ["javascript", "js"], "TypeScript": ["typescript"],
    "Go": ["golang"], "Rust": ["rust"], "C++": ["c++", "cpp"], "C#": ["c#", ".net", "dotnet"], "Ruby": ["ruby"],
    "PHP": ["php"], "Kotlin": ["kotlin"], "Swift": ["swift"], "Scala": ["scala"], "SQL": ["sql"],
    "React": ["react", "react.js", "reactjs"], "Next.js": ["next.js", "nextjs"], "Vue": ["vue", "vue.js"],
    "Angular": ["angular"], "Node.js": ["node.js", "nodejs"], "Django": ["django"], "Flask": ["flask"],
    "FastAPI": ["fastapi"], "Spring": ["spring boot", "spring"], "Rails": ["ruby on rails", "rails"],
    "GraphQL": ["graphql"], "REST APIs": ["rest api", "restful", "rest apis"], "gRPC": ["grpc"],
    "HTML": ["html"], "CSS": ["css", "tailwind", "sass"], "PostgreSQL": ["postgresql", "postgres"],
    "MySQL": ["mysql"], "MongoDB": ["mongodb"], "Redis": ["redis"], "Elasticsearch": ["elasticsearch"],
    "Cassandra": ["cassandra"], "Snowflake": ["snowflake"], "BigQuery": ["bigquery"], "Kafka": ["kafka"],
    "RabbitMQ": ["rabbitmq"], "Airflow": ["airflow"], "Spark": ["spark", "pyspark"], "dbt": ["dbt"],
    "Pandas": ["pandas"], "AWS": ["aws", "amazon web services"], "GCP": ["gcp", "google cloud"],
    "Azure": ["azure"], "Docker": ["docker"], "Kubernetes": ["kubernetes", "k8s"], "Terraform": ["terraform"],
    "Ansible": ["ansible"], "CI/CD": ["ci/cd", "github actions", "jenkins", "gitlab ci"], "Linux": ["linux"],
    "Git": ["git"], "Microservices": ["microservices"], "Machine Learning": ["machine learning"],
    "Deep Learning": ["deep learning"], "PyTorch": ["pytorch"], "TensorFlow": ["tensorflow"],
    "scikit-learn": ["scikit-learn", "sklearn"], "NLP": ["nlp", "natural language processing"],
    "LLMs": ["llm", "llms", "large language model"], "Computer Vision": ["computer vision", "opencv"],
    "Tableau": ["tableau"], "Power BI": ["power bi"], "Excel": ["excel"], "Figma": ["figma"],
    "UI/UX": ["ui/ux", "ux design", "ui design"], "User Research": ["user research"],
    "Product Management": ["product management"], "Agile": ["agile", "scrum"], "Jira": ["jira"],
    "SEO": ["seo"], "Salesforce": ["salesforce"], "Sales": ["business development"],
    "iOS": ["ios"], "Android": ["android"], "React Native": ["react native"], "Flutter": ["flutter"],
    "Selenium": ["selenium"], "Cypress": ["cypress"], "Playwright": ["playwright"],
}
_ROLE_WORDS = re.compile(r"\b(engineer|developer|scientist|analyst|designer|manager|architect|consultant|lead|"
                         r"specialist|administrator|recruiter|accountant|executive|director|intern|officer|"
                         r"experience|education|skills|objective|summary|profile)\b", re.I)
_TITLE = re.compile(r"((?:[A-Z]|i[A-Z])[A-Za-z/&+ -]{1,60}?(?:Engineer|Developer|Scientist|Analyst|Designer|Manager|"
                    r"Architect|Consultant|Lead|Specialist|Administrator|Recruiter|Accountant|Executive|Director))\b")
_EDU = re.compile(r"universit|college|school|bachelor|master|b\.?\s?tech|m\.?\s?tech|b\.?sc|m\.?sc|degree|"
                  r"diploma|phd|graduat|cgpa|gpa", re.I)
_MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
_MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
_POINT = rf"(?:{_MON}\s*)?(?:(\d{{1,2}})\s*/\s*)?((?:19|20)\d{{2}})"
_RANGE = re.compile(rf"{_POINT}\s*(?:-|–|—|to|until)\s*(?:{_POINT}|(present|current|now|today|date))", re.I)
_EXPLICIT_YEARS = re.compile(r"(\d{1,2}(?:\.\d)?)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:professional\s+|relevant\s+|"
                             r"industry\s+|work\s+)?experience", re.I)


class CVParseError(ValueError):
    pass


@dataclass
class ParsedCV:
    text: str
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    current_role: Optional[str] = None
    years_experience: Optional[float] = None
    skills: list = field(default_factory=list)
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None


def extract_text(filename: str, data: bytes) -> str:
    name = (filename or "").lower()
    if len(data) > MAX_CV_BYTES:
        raise CVParseError("file is larger than 5 MB")
    if name.endswith((".txt", ".md")):
        return data.decode("utf-8", errors="ignore")
    if name.endswith(".docx"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                xml = z.read("word/document.xml").decode("utf-8", "ignore")
        except (zipfile.BadZipFile, KeyError):
            raise CVParseError("not a valid Word (.docx) file")
        xml = re.sub(r"</w:p>|<w:br/>|<w:tab/>", "\n", xml)
        text = re.sub(r"<[^>]+>", "", xml)
        return text.replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(data))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception as e:
            raise CVParseError(f"could not read the PDF ({e.__class__.__name__})")
    raise CVParseError(f"unsupported file type (use {', '.join(SUPPORTED_EXTENSIONS)})")


def _has(text_lower: str, form: str) -> bool:
    return re.search(r"(?<![a-z0-9])" + re.escape(form) + r"(?![a-z0-9+#])", text_lower) is not None


def detect_skills(text: str) -> list:
    tl = LINKEDIN.sub(" ", GITHUB.sub(" ", EMAIL.sub(" ", text))).lower()
    found = [canon for canon, forms in SKILLS.items() if any(_has(tl, f) for f in forms)]
    if re.search(r"\bgo\s*(\(golang\)|developer|engineer|services?)\b", tl) and "Go" not in found:
        found.append("Go")
    return sorted(found)


def guess_name(text: str) -> Optional[str]:
    for line in text.splitlines()[:8]:
        s = re.sub(r"[|•·,].*$", "", line).strip(" #*-\t")
        if not s or "@" in s or any(ch.isdigit() for ch in s):
            continue
        if re.search(r"resume|curriculum|vitae|\bcv\b|contact", s, re.I) or _ROLE_WORDS.search(s):
            continue
        words = s.split()
        if 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Za-z][A-Za-z'.-]*", w) for w in words):
            return " ".join(w if w.isupper() and len(w) <= 3 else w.capitalize() for w in words)
    return None


def guess_role(text: str) -> Optional[str]:
    for line in text.splitlines()[:25]:
        m = _TITLE.match(line.strip(" #*-\t"))
        if m:
            return m.group(1).strip()
    return None


def _month(mon, num):
    if mon:
        return _MONTHS.get(mon[:3].lower(), 1)
    if num and 1 <= int(num) <= 12:
        return int(num)
    return None


def estimate_years(text: str, today: Optional[date] = None) -> Optional[float]:
    """Total experience from dated job ranges (education excluded, overlaps merged),
    or an explicit 'N years of experience', whichever is larger."""
    today = today or date.today()
    spans = []
    for line in text.splitlines():
        if _EDU.search(line):
            continue
        for m in _RANGE.finditer(line):
            m1, n1, y1, m2, n2, y2, present = m.groups()
            start_m = _month(m1, n1) or 1
            start = int(y1) * 12 + start_m - 1
            if present:
                end = today.year * 12 + today.month - 1
            else:
                end = int(y2) * 12 + (_month(m2, n2) or (12 if not m1 else start_m)) - 1
            if 0 <= end - start <= 50 * 12 and int(y1) <= today.year:
                spans.append((start, end))
    merged = []
    for s, e in sorted(spans):
        if merged and s <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    from_ranges = round(sum(e - s for s, e in merged) / 12, 1) if merged else None
    explicit = [float(x) for x in _EXPLICIT_YEARS.findall(text)]
    best = max(explicit) if explicit else None
    if from_ranges is None:
        return best
    return max(from_ranges, best) if best is not None else from_ranges


def parse_cv(filename: str, data: bytes) -> ParsedCV:
    text = extract_text(filename, data)
    if len(text.strip()) < 40:
        raise CVParseError("no readable text (a scanned image? run OCR first)")
    emails = [e.lower().rstrip(".") for e in EMAIL.findall(text)]
    phones = [re.sub(r"[^\d+]", "", p) for p in PHONE.findall(text)]
    phones = [p for p in phones if 8 <= len(p.lstrip("+")) <= 15]
    li, gh = LINKEDIN.search(text), GITHUB.search(text)
    return ParsedCV(
        text=text.strip(),
        full_name=guess_name(text),
        email=emails[0] if emails else None,
        phone=phones[0] if phones else None,
        current_role=guess_role(text),
        years_experience=estimate_years(text),
        skills=detect_skills(text),
        linkedin_url=li.group(0) if li else None,
        github_url=gh.group(0) if gh else None,
    )
