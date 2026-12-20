"""Guard every public feed. Copyright and safe paraphrase still require human review."""
import hashlib
import html
import re
import unicodedata
from urllib.parse import unquote


# These are the only reviewable link forms in the current public prep catalog.
PREP_URL = re.compile(
    r"https://(?:www\.youtube\.com/watch\?v=[A-Za-z0-9_-]{11}"
    r"|www\.mckinsey\.com/capabilities/[a-z0-9-]+/our-insights/[a-z0-9-]+"
    r"|joshdp34\.github\.io/QBA/week_[0-9]{2}_[0-9]{2}\.html)"
)
# Preserve the single pre-existing candidate without authorizing new shared files.
TEMPLATE_URL_SHA256 = "262a014ef99a83ba66edc004072fd325ad057c1ae6d59cf8efbe83c6cf8a0d5a"

PRIVATE_FIELD = re.compile(
    r"student|personal|private|progress|grade|score|earnedpoints|pointsearned|gpa|"
    r"ssn|accountnumber|canvasuser|email|phone|roster|groupmembers|classmate|username|fullname|firstname|lastname|"
    r"(?:user|member|baylor|canvas|sheet|sis|account|enrollment|person)id|^sessionid$|sheeturl|lastseen|"
    r"estimatedhours|submitted|completed|completion|submission(?:status|date|time)|"
    r"oauth|pointsreceived|token|secret|password|apikey|accesskey|authorization|credential|cookie|webhook|"
    r"(?:raw|original|full)(?:syllabus|canvas|rubric|instructions|source)"
)
UNSAFE_TEXT = re.compile(
    r"/(?:courses|files|api/v1|feeds|calendar)/|//|\\\\|@|\b(?:https?|file|mailto|javascript|data):|"
    r"\.(?:com|edu|net|org|io|invalid|local)\b|"
    r"(?:token|verifier|auth|authorization|key|password|secret|signature|credential|"
    r"student[ _-]?(?:id|name|grade|score)|\b(?:score|grade|progress))\s*[:=]|"
    r"\b(?:bearer\s+|gh[pousr]_|github_pat_|sk-[a-z0-9]{16}|eyJ[\w-]+\.)|"
    r"\b(?:student[ _-]?id|my (?:score|grade))\s+(?:(?:is|was)\s+)?\w|"
    r"\b(?:submitted|completed)\s+(?:on\s+)?\d|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    re.I,
)


def _normalize(text):
    # Unwrap HTML/URL escapes and remove invisible separators before checking.
    for _ in range(3):
        decoded = unicodedata.normalize("NFKC", html.unescape(unquote(text)))
        if decoded == text:
            return re.sub(r"[\u200b-\u200f\ufeff]", "", text)
        text = decoded
    raise AssertionError("Excessively encoded public content")


def _check_field(key):
    key = _normalize(key)
    compact = re.sub("[^a-z0-9]", "", key.casefold())
    if PRIVATE_FIELD.search(compact):
        raise AssertionError("Private field in public catalog")
    if UNSAFE_TEXT.search(key):
        raise AssertionError("Unsafe public field name")


def check_public(value, *, catalog=None):
    """Walk keys, change paths and values without echoing rejected content into CI."""
    def visit(item, path):
        if isinstance(item, dict):
            for key, child in item.items():
                if (key == "student_action_required" and isinstance(child, bool)
                        and catalog == "assignments" and path in ((), ("records", None))):
                    continue
                _check_field(key)
                if key == "field" and isinstance(child, str):
                    _check_field(child)
                if child is not None and key in {"url", "external_resource_url"}:
                    if (isinstance(child, str) and catalog == "prep" and path == ("records", None)
                            and key == "external_resource_url" and PREP_URL.fullmatch(child)):
                        continue
                    if (isinstance(child, str) and catalog == "resources" and path == ("resources", None)
                            and key == "url" and item.get("access") == "not_verified"
                            and item.get("id") == "baylor-powerpoint-templates"
                            and hashlib.sha256(child.encode()).hexdigest() == TEMPLATE_URL_SHA256):
                        continue
                    raise AssertionError("Unapproved resource link")
                visit(child, path + (key,))
        elif isinstance(item, list):
            for child in item:
                visit(child, path + (None,))
        elif isinstance(item, str):
            text = _normalize(item)
            if UNSAFE_TEXT.search(text) or re.sub("[ _-]+", " ", text.casefold().strip()) in {
                "submitted", "completed", "not started", "in progress",
                "finished but not submitted", "finished not submitted"
            }:
                raise AssertionError("Private content or unapproved link in public catalog")

    visit(value, ())
