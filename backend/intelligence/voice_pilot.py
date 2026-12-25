"""One short-lived reviewed draft per isolated operator. No text kept in the registry."""
from contextvars import ContextVar
from hashlib import sha256
import os
import re
import secrets
import threading
import time

from . import experiment

approved = ContextVar("reviewed_synthetic_digest", default=None)
_lock = threading.Lock()
_reviews = {}
_WORD = r"[a-z]+|[\u0900-\u0963]+"
# Restricted education vocabulary, not a personal data anonymizer.
_words = set(re.findall(_WORD, (" ".join(experiment.ALLOWED) + """
son daughter which how please want would like seeking required for assistance support child about higher studying student current son daughter a an our we us he she her him his i need my has have in at for with passed completed got
scored marks percent tenth eleventh twelfth secondary result is currently now last year
previous studies studying study school education fees expenses assistance financial
want require apply scholarship guidance next what can do please tell me no not available
without missing expired certificate proof document income family household per month
monthly yearly annual earns earn rupee rupees inr actually correction correct instead
one two three four five six seven eight nine ten eleven twelve twenty thirty forty
fifty sixty seventy eighty ninety lakh lakhs thousand hundred and
mera meri mere mujhe hum ham hame hamari hamara humari beta beti bete bachche uska uski uske
abhi ab woh wo hai hain haay haaee haan ji tha thi the padhta padhti padh raha rahi
class kaksha gyarvi gyarahvi gyarvin gyarahvin gyaarahaveen gyaarahaveen dasvi dasvin
dasveen dasviin das pichli mein me men ke ka ki ko se par liye padhai padhaai madad
chahiye chaiye chahta chahti kya kaise karu aage karna batao fees kharch kharche
ank pratishat mile aaye aae pratisat ghar parivar parivaar saal sal bhar saalana salana
varshik varshik aamdani amdani aay aae dedh saadhe dhai aarthik sahayata chhatravritti school skool fees
padhaai padhai hai haay haaee bara barahvin dasvi dasveen gyarahvi ladka ladki
bataiye batayein bataye mere meree hai hain varsh saal salana saalanaa aamdanee
athattar attaasi athasi ikyasi bayaasi biyasi pachasi sattar assi nabbe
आर्थिक सहायता डेढ़ ढाई साढ़े और छात्रवृत्ति पढ़ाई पढ़ता क्लास इनकम सर्टिफिकेट
स्कॉलरशिप स्कूल फ़ीस हर साल महीना सालाना साल भर परिवार वार्षिक पचास हजार
mahina mahine mahana ek do teen char chaar
paanch chhah saat aath nau lakh laakh assi hazar hazaar hajar rupaye rupay rupe
athattar athhattar bayaasi mere paas nahi nahin nhi praman pramaan patra bhi sahi
मेरा मेरी मेरे मुझे हमारे हमारा हमारी वह अभी पढ़ता पढ़ती पढ़ रहा रही है हैं था थी थे
बेटा बेटी बेटे की का के को कक्षा ग्यारहवीं दसवीं बारहवीं में अंक मिले आए प्रतिशत
पढ़ाई खर्च फीस लिए आर्थिक मदद चाहिए छात्रवृत्ति कैसे मिलेगा मिलेगी क्या आगे करना होगा
परिवार घर साल सालाना वार्षिक आमदनी आय महीने मासिक रुपये रुपए एक दो तीन चार पाँच लाख
अस्सी हजार हज़ार अठहत्तर पास नहीं प्रमाण पत्र भी उपलब्ध नहीं है कृपया बताएं
""").casefold()))


def enabled():
    return os.getenv("JANSATHI_VOICE_PILOT") == "reviewed" and experiment.configured()


def digest(text):
    return sha256(text.encode()).digest()


def screened(text):
    folded = text.casefold()
    if not text.isprintable() or re.search(r"[a-zA-Z]\d{4,}|\d{4,}[a-zA-Z]", text):
        return False
    if not 5 <= len(text) <= 700 or re.search(r"[^a-zA-Z0-9\u0900-\u0963₹% .,?!।'\-]", text):
        return False
    if re.search(r"[0-9][ -]+[0-9]|\d[.]\d|[-]\d|\d[-]", text):
        return False
    words = re.findall(_WORD, folded)
    if not words or any(word not in _words for word in words):
        return False
    # Long digit groups require nearby income context and cannot resemble phone/ID lengths.
    for m in re.finditer(r"\d+(?:,\d+)*", folded):
        digits = m[0].replace(",", "")
        if len(digits) > 6 or digits.startswith("0"):
            return False
        if len(digits) > 2 and not re.search(
            r"income|earn|₹|rupee|rupay|aamdani|aay|आय|रुप|आमदनी",
            folded[max(0, m.start()-38):m.end()+12]):
            return False
    return bool(re.search(r"class|school|income|certificate|scholarship|earn|aay|padh|aamdan|kaksha|sahayata|pramaan|marks|pratishat|कक्षा|छात्रवृत्ति|आय|पढ़|प्रमाण|अंक|फीस", folded))


def binding(req):
    return (digest(req.message), req.session_id, req.revision, req.language)


def issue(owner, req):
    with _lock:
        _reviews.pop(owner, None)
        if not enabled() or not screened(req.message):
            return None
        token = secrets.token_urlsafe(32)
        _reviews[owner] = (digest(token), binding(req), time.monotonic() + 90)
        return token


def revoke(owner):
    with _lock:
        _reviews.pop(owner, None)


def consume(owner, req):
    with _lock:
        row = _reviews.pop(owner, None)
        return bool(row and enabled() and row[2] > time.monotonic() and
                    row[1] == binding(req) and req.approval and
                    secrets.compare_digest(row[0], digest(req.approval)) and screened(req.message))


def permits(text):
    if os.getenv("JANSATHI_VOICE_PILOT") == "reviewed":
        return enabled() and approved.get() == digest(text) and screened(text)
    return text in experiment.ALLOWED
