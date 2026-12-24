"""Short-lived public certificate questions. Never store the source transcript."""
import re

from . import public_context
from .questions import local

# Python word boundaries split combining marks in Devanagari. Treat the script's
# letters and marks as part of a token, while permitting punctuation as a gap.
LEFT = r"(?<![\w\u0900-\u0963])"
RIGHT = r"(?![\w\u0900-\u0963])"
GAP = r"[\s,.:–—-]+"
NAME = r"(?:certificate|pram+a+n" + GAP + r"patra?|प्रमाण\s*पत्र)"
INCOME = LEFT + r"(?:family )?(?:income|aa[ey]|aay|aai|आय)(?: ka)?" + GAP + NAME + RIGHT
CERTIFICATE = re.compile(LEFT + NAME + RIGHT)
POSSIBLE = re.compile(LEFT + r"(?:ha+y|haa+e+|high|हाई|हाय)" + GAP + NAME + RIGHT)
YES = {"yes", "haan", "han", "हाँ", "हां", "ji haan", "confirm missing income"}
STOP = {"cancel", "cancel please", "cancel karo", "रद्द", "रद्द करें", "not sure", "unsure",
        "pata nahi", "पता नहीं", "cancel certificate", "unknown"}


def prompt(t):
    if t.certificate_stage == "missing_income":
        return local(t, "Are you saying the family income certificate is missing?",
                     "क्या आप कह रहे हैं कि परिवार का आय प्रमाण पत्र नहीं है?",
                     "Kya aap keh rahe hain ki parivaar ka aay pramaan patra nahi hai?")
    if t.certificate_stage == "income":
        return local(t, "Do you mean the family income certificate?",
                     "क्या आप परिवार के आय प्रमाण पत्र की बात कर रहे हैं?",
                     "Kya aap parivaar ke aay pramaan patra ki baat kar rahe hain?")
    return local(t, "Which document do you mean? Type its name.",
                 "कौन सा दस्तावेज़? उसका नाम लिखें।", "Kaunsa document? Uska naam likhein.")


def transition(t, text, documents):
    """Return an instruction for the existing public document handler."""
    stage = t.certificate_stage
    if stage == "status":
        if text in STOP:
            t.certificate_stage = t.public_document = ""
            return "restore"
        if text in {"available", "missing", "pending", "expired"}:
            t.certificate_stage = ""
            return "status"
        if not CERTIFICATE.search(text) and not public_context.clauses(text, documents):
            return "ask"
        t.certificate_stage = t.public_document = ""
        stage = ""
    if stage and text in STOP:
        t.certificate_stage = ""
        return "restore"
    if stage and text in {"another document", "no", "nahi", "नहीं", "दूसरा दस्तावेज़", "doosra document"}:
        t.certificate_stage = "name"
        return "ask"
    if stage and text in YES and "?" not in t.current_message:
        if stage == "name":
            return "ask"
        if stage == "missing_income":
            t.certificate_stage = ""
            return "missing"
        t.certificate_stage = "status"
        t.public_document = "income certificate"
        return "ask"
    if re.search(r"\bincome cert(?:ifcate|if[iy]cate?)?\b", text) and (
            "income certificate" not in text or re.search(r"\bmising\b", text)):
        t.certificate_stage = ""
        return None
    known = public_context.clauses(text, documents)
    if known:
        t.certificate_stage = ""
        if stage == "missing_income" and re.fullmatch(INCOME, text) and "?" not in t.current_message:
            return "missing"
        return None
    if CERTIFICATE.search(text):
        t.certificate_stage = "name"
        if POSSIBLE.search(text):
            status, _ = public_context.observation(t.current_message.casefold())
            if re.search(r"\b(if|might|perhaps|maybe|agar|shayad|suppose|unsure)\b|अगर|शायद", text):
                status = None
            t.certificate_stage = "missing_income" if status == "missing" else "income"
        return "ask"
    return "ask" if stage else None
