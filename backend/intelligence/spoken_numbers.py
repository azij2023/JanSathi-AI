"""Token vocabulary. Callers decide which semantic units can become facts."""
import re
import unicodedata
from decimal import Decimal

# Alternatives separated by "/" share the same value. Position is the cardinal.
HINDI = """
शून्य/सिफर/ज़ीरो एक दो तीन चार पाँच/पांच छह/छः/छे सात आठ नौ
दस ग्यारह बारह तेरह चौदह पंद्रह/पन्द्रह सोलह सत्रह अठारह उन्नीस
बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस/अठाईस उनतीस
तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस
चालीस इकतालीस बयालीस तैंतालीस चवालीस/चौवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास
पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन/अठावन उनसठ
साठ इकसठ बासठ तिरसठ चौंसठ/चौसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर
सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर/सतत्तर अठहत्तर/अट्ठहत्तर/अठत्तर उनासी
अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी/अठासी नवासी
नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे/अठानवे निन्यानवे सौ
""".split()
ROMAN = """
shunya/shoonya ek do teen/tin char/chaar paanch/panch chhah/chhe/chah saat aath/ath nau
das gyarah/gyaarah barah/baarah terah chaudah pandrah solah satrah atharah unnis/unnees
bees/bis ikkis/ikkees bais/baais teis chaubis/chaubees pachis/pachchees chhabbis sattais atthais untis
tees/tis iktis battis taintis chauntis paintis chhattis saintis adtis untalis
chalis/chaalis iktalis bayalis taintalis chavalis paintalis chhiyalis saintalis/saintaalis adtalis unchas
pachas ikyavan/ikyawan bavan/bawan tirpan chauvan pachpan chhappan sattavan atthavan unsath
saath/sath/saathh iksath basath tirsath chausath painsath/painsaath chhiyasath sadsath adsath unhattar
sattar ikhattar bahattar tihattar chauhattar pachhattar chhihattar sathattar athattar/athhattar/atthattar/athahattar unasi
assi ikyasi bayasi/bayaasi tirasi chaurasi pachasi chhiyasi sattasi atthasi navasi
nabbe ikyanve banve tiranve chauranve pachanve chhiyanve sattanve atthanve ninyanve sau/sao
""".split()
ORDINALS = """
पहली/पहला/पहले/pehli/pahli दूसरी/दूसरा/दूसरे/dusri/doosri तीसरी/तीसरा/तीसरे/teesri/tisri
चौथी/चौथा/chauthi पाँचवीं/पांचवीं/panchvi/पाँचवी छठी/छठा/chhathi सातवीं/saatvi आठवीं/aathvi नौवीं/nauvi
दसवीं/dasvi/दसवां/dasvan
""".split() + ["ग्यारहवीं/gyarahvi/gyarvi/gyaarhvi/gyaarahvi", "बारहवीं/barahvi/baarahvi"]


def key(raw):
    return unicodedata.normalize("NFD", raw.casefold()).replace("़", "").replace("ँ", "ं")


def vocabulary(entries, start=0):
    return {key(word): i for i, group in enumerate(entries, start) for word in group.split("/")}


VALUES = vocabulary(HINDI) | vocabulary(ROMAN)
VALUES.update(vocabulary("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()))
TENS = {word: i * 10 for i, word in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
VALUES.update(TENS)
VALUES.update({"hundred": 100, "sawa": 1.25, "सवा": 1.25, "dedh": 1.5, "derh": 1.5, "डेढ": 1.5, "dhai": 2.5, "ढाई": 2.5,
               "आधा": 0.5, "half": 0.5, "aadha": 0.5})
SCHOOL = vocabulary(ORDINALS, 1)
for word, level in list(SCHOOL.items()):
    if word.endswith("vi"):
        for suffix in ("vin", "vee", "veen", "vii", "wi", "win"):
            SCHOOL[word[:-2] + suffix] = level
    if word.endswith("वीं"):
        for suffix in ("वी", "वां", "वा", "वें"):
            SCHOOL[word[:-3] + suffix] = level
SCHOOL.update({"gyarhvi": 11, "gyarhvin": 11, "पाँचवीं": 5, "पाँचवी": 5})


def choices(words):
    return "(?:" + "|".join(re.escape(w) for w in sorted(words, key=lambda w: (-len(w), w))) + ")"


_DIGITS = r"(?:\d{1,2}(?:,\d{2})+,\d{3}|\d{1,3}(?:,\d{3})+|\d{1,12})(?:\.\d+)?"
# Match original spellings without changing offsets for combining marks.
_WORD = choices(set(VALUES) | {"डेढ़", "डेढ़"} | {w for group in HINDI for w in group.split("/")})
_SMALL = choices("one two three four five six seven eight nine".split())
_DECIMAL = choices({w for w, v in VALUES.items() if v in range(10)} | {"पाँच", "ज़ीरो"})
_HUNDREDS = rf"(?:{_SMALL}|\d{{1,2}})\s+hundred(?:\s+(?:and\s+)?(?:{choices(TENS)}(?:[- ]{_SMALL})?|{_SMALL}|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen))?"
_SCALAR = (rf"(?:one and a half|{_HUNDREDS}|{choices(TENS)}[- ]{_SMALL}|"
           rf"(?:साढ़े|साढे|साढ़े|saa?dhe|सवा|sava|पौने|paune)\s+(?:{_WORD}|\d+)|"
           rf"(?:{choices(w for w, v in VALUES.items() if isinstance(v, int))}|\d{{1,6}})\s+(?:point|दशमलव|dashamlav)\s+(?:{_DECIMAL}|\d)(?:\s+(?:{_DECIMAL}|\d))?|"
           rf"{_DIGITS}|{_WORD})")
_SCALE = r"hundred|crores?|करोड़|करोड|karod|laakhs?|lakhs?|lacs?|लाख|thousand|हज़ार|हजार|hazaar|hazar|k"
_PERCENT = r"%|percentage|percent|per\s+cent|प्रतिशत|परसेंट|पर्सेंट|पर्सेन्ट|pratishat|pratishath|फीसदी|फ़ीसदी|fisadi"
# English number words written in Devanagari only count here with an explicit
# percentage unit. Keep these out of standalone answers and income parsing.
_LOAN_TENS = {w: i*10 for i, w in enumerate("ट्वेंटी थर्टी फोर्टी फिफ्टी सिक्सटी सेवेंटी एटी नाइंटी".split(), 2)}
_LOAN_TENS.update({"सेवेन्टी": 70, "ट्वेन्टी": 20})
_LOAN_ONES = vocabulary("वन टू थ्री फोर फाइव सिक्स सेवन एट नाइन".split(), 1)
_LOAN_PERCENT = rf"{choices(_LOAN_TENS)}(?:\s+{choices(_LOAN_ONES)})?(?=\s*(?:{_PERCENT}))"
# Only expressions carrying a unit are scanned in prose. Standalone cardinals
# are handled separately for short answers to a numeric question.
QUANTITY = re.compile(rf"(?<!\d,)(?<![\w.\u0900-\u0963])(?P<scalar>{_LOAN_PERCENT}|{_SCALAR})\s*(?P<unit>{_SCALE}|{_PERCENT}|rupees?|रुपये|रुपए|rupaye)(?![\w\u0900-\u0963])", re.I)
SCALAR = re.compile(_SCALAR, re.I)


def scalar(raw):
    text = key(raw).replace(",", "")
    if text in VALUES:
        return VALUES[text]
    if " hundred" in text:
        head, tail = text.split(" hundred", 1)
        tail = tail.strip().removeprefix("and ")
        return scalar(head)*100 + (scalar(tail) if tail else 0)
    if re.fullmatch("one and a half", text):
        return 1.5
    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        value = Decimal(text)
        return int(value) if value == int(value) else float(value)
    first, *rest = re.split(r"[-\s]+", text)
    if first in TENS:
        return TENS[first] + scalar(rest[0])
    if rest[0] in {"point", "दशमलव", "dashamlav"}:
        if not isinstance(scalar(first), int):
            raise ValueError("Decimal already has a fraction")
        return float(str(scalar(first)) + "." + "".join(str(scalar(d)) for d in rest[1:]))
    return scalar(rest[0]) + (0.25 if first in {"सवा", "sava"} else -0.25 if first in {"पौने", "paune"} else 0.5)


def quantities(source):
    pending = None
    for match in QUANTITY.finditer(source):
        word, unit = match["scalar"], match["unit"].casefold()
        power = (10000000 if re.fullmatch("crores?|करोड़|करोड|karod", unit) else
                 100000 if re.fullmatch("laakhs?|lakhs?|lacs?|लाख", unit) else
                 1000 if re.fullmatch("thousand|हज़ार|हजार|hazaar|hazar|k", unit) else 100 if unit == "hundred" else 1)
        kind = "percent" if re.fullmatch(_PERCENT, unit) else "rupees"
        words = word.split()
        if kind == "percent" and words[0] in _LOAN_TENS:
            value = Decimal(_LOAN_TENS[words[0]] + (_LOAN_ONES[words[1]] if len(words) == 2 else 0))
        elif kind == "percent" and source[max(0, match.start()-20):match.start()].strip().rsplit(" ", 1)[-1] in _LOAN_TENS:
            # An unresolved mixed compound must not turn into its last digit.
            continue
        else:
            value = Decimal(str(scalar(word))) * power
        start, end = match.span()
        if pending:
            prev, old_kind, left, right, scale = pending
            if (kind == old_kind == "rupees" and power < scale and value < scale
                    and not source[right:start].strip()):
                start, value = left, Decimal(str(prev)) + value
            else:
                yield pending[:4]
        pending = (float(value) if value != int(value) else int(value), kind, start, end, power)
    if pending:
        yield pending[:4]
