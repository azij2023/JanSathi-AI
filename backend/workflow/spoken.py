"""Public profile recovery. A draft is never a fact or a comparison input."""
import re

from backend.intelligence.normalization import interpret_income, income_amount_mentions, normalize_indian_number
from . import preparation
from .confirmation import confirm
from .context import NO, YES, SKIP
from .questions import ask, local
from .state import IncomeDraft

FIELDS = {"spoken_income", "spoken_edit", "income_period", "income_owner"}
# Restrict the homophone to a possessive or time expression in a money clause.
ANCHOR = re.compile(
    r"(?P<prefix>(?:^|\s)(?:saalaana|saa?lana|annual|monthly|maasik|meri|pari[vw]aa?r ki|"
    r"family ki|सालाना|वार्षिक|मासिक|परिवार की|मेरी)\s+)(?:aae|aaye|आए|आये)(?=\s)"
)
RISK = re.compile(
    r"\b(?:if|maybe|suppose|agar|shayad|about|approx(?:imately)?|around|lagbhag|friend|dost|"
    r"neighbour|neighbor|relative|would|could|might)\b|अगर|शायद|लगभग|दोस्त|\?"
)
OTHER = re.compile(
    r"\b(?:fees?|loan|savings?|expenses?|scholarship|marks|certificate|pramaan|ya|or|not|nahi)\b|"
    r"प्रमाण|फीस|अंक|नहीं|या\s|[$€£]|\b(?:dollars?|usd|eur|gbp|dirhams?|yen)\b"
)
COMPONENTS = {
    "income_period": {"annual": "annual", "monthly": "monthly", "saalana": "annual",
                      "सालाना": "annual", "मासिक": "monthly", "mahine ki": "monthly"},
    "income_owner": {"family": "family", "personal": "personal", "parivaar": "family",
                     "परिवार": "family", "व्यक्तिगत": "personal"},
}


def prompt(t, acknowledged=False):
    d = t.income_draft
    if d.amount is None:
        ask(t, "spoken_edit", local(t, "What is the income in rupees?", "आय कितने रुपये है?",
                                    "Income kitne rupaye hai?"))
    elif not d.period or not d.owner:
        key = "income_period" if not d.period else "income_owner"
        ask(t, key, local(t, *preparation.PROMPTS[key]))
    else:
        amount = preparation.rupees(d.amount)
        period = local(t, *preparation.VALUES[d.period])
        owner = local(t, *preparation.VALUES[d.owner])
        ask(t, "spoken_income", local(t, f"Is your {period} {owner} income {amount}?",
            f"क्या {owner} {period} आय {amount} है?", f"Kya {owner} {period} income {amount} hai?"))
    if acknowledged:
        t.assistant_response = local(t, "Noted. ", "दर्ज किया। ", "Note kiya. ") + t.pending_question
    return "finalize"


def resume(t):
    if t.income_draft:
        return prompt(t)
    if t.certificate_stage or t.public_discovery:
        from .scholarships import question
        key, message = question(t)
        ask(t, key, message or local(t, "Income unchanged.", "आय नहीं बदली।", "Income nahi badli."))
        return "finalize"
    if t.support_requested:
        preparation.review(t, limit=True)
    else:
        remaining = t.collected_facts.keys() - t.confirmed_facts - t.deferred_fields - t.uncertain_facts
        for key in ("education_level", "marks_percentage"):
            if key in remaining:
                confirm(t, key)
                return "finalize"
        ask(t, "", local(t, "What would you like to add?", "और क्या जोड़ना चाहेंगे?", "Aur kya batana hai?"))
    return "finalize"


def clarify(t):
    if t.income_draft:
        t.income_draft.amount = None
        return prompt(t)
    ask(t, "", local(t, "Please state one actual income in Indian rupees.",
                     "एक वास्तविक आय भारतीय रुपये में बताएं।", "Ek actual income Indian rupees mein batayein."))
    return "finalize"


def handle(t, text):
    d = t.income_draft
    active = d and t.pending_field in FIELDS
    if active and text in YES | NO and "?" in t.current_message:
        return prompt(t)
    if active and "?" not in t.current_message:
        if text in NO | SKIP | {"shayad", "शायद", "i am not sure", "cancel", "cancel income", "रद्द", "रद्द करें", "cancel karo"}:
            t.income_draft = None
            return resume(t)
        if text in {"edit income", "change income", "badalna hai"}:
            d.amount = None
            return prompt(t)
        if text in YES:
            if t.pending_field != "spoken_income" or not (d.owner and d.period and d.amount is not None):
                return prompt(t)
            t.incoming = dict(income_amount=d.amount, income_owner=d.owner, income_period=d.period)
            t.income_draft = None
            t.pending_field = t.pending_question = ""
            t.operation, t.correction = "spoken_confirm", True
            return "merge"
        if value := COMPONENTS.get(t.pending_field, {}).get(text):
            setattr(d, t.pending_field.removeprefix("income_"), value)
            return prompt(t)

    if (not t.public_discovery and t.collected_facts.get("beneficiary")
            and re.fullmatch(r"(?:mujhe )?(?:uski |usake |uske )?padhaa?i ke liye (?:aarthik|arthik) (?:sahayata|madad) chahiye", text)):
        t.support_requested = True
        return resume(t)

    probe, count = ANCHOR.subn(r"\g<prefix>income", text)
    explicit = re.search(r"\b(?:income|aay|salary)\b|आय", text)
    # An unfamiliar currency code next to an amount must not disappear
    # when the catalog parser lowercases the rest of the utterance.
    codes = re.findall(r"\b([A-Z]{3})\b(?=\s*\d)|(?:\d|lakh|thousand|hundred|million)\s*([A-Z]{3})\b", t.current_message)
    risky = RISK.search(t.current_message.lower()) or any(
        (before or after) not in {"INR", "THE", "HAI", "WAS"} for before, after in codes)
    if risky and ((active and re.search(r"\d|lakh|रुप|लाख", text))
                  or (explicit and income_amount_mentions(text))):
        return clarify(t)
    if active and not (count or explicit) and re.fullmatch(r"[^,?.]+ (?:rupaye|rupees|रुपये|लाख|lakh)", text):
        number = normalize_indian_number(text)
        if not number or OTHER.search(text) or risky:
            return clarify(t)
        probe = "income " + text
    elif (active or (d and t.certificate_stage)) and re.fullmatch(r"(?:₹\s*)?\d[\d,]*(?:\.\d+)?", text):
        probe = "income " + text
    elif not count and not (d and explicit and income_amount_mentions(text)):
        return None
    mentions = income_amount_mentions(probe)
    if count > 1 or risky or OTHER.search(text) or len(mentions) != 1:
        return clarify(t)
    result = interpret_income(probe, mentions=mentions)
    n = result.candidate
    if (result.status != "valid" or not n or n.approximate or n.owner not in (None, "personal", "family")
            or n.period not in (None, "annual", "monthly")):
        return clarify(t)
    owner = n.owner
    if not owner and re.match(r"meri (?:saa?lana |maasik )?income ", probe):
        owner = "personal"
    t.income_draft = IncomeDraft(amount=n.amount, owner=owner or (d and d.owner),
                                 period=n.period or (d and d.period))
    return prompt(t)
