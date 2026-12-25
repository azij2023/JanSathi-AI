"""Readable local Hindi script rendering. Never used as a fact source behind an edit."""
import re
import unicodedata

from backend.intelligence.spoken_numbers import HINDI, ROMAN, key

_WORDS = {key(word): roman.split("/")[0] for group, roman in zip(HINDI, ROMAN, strict=True)
          for word in group.split("/")}
_WORDS.update({key(word): latin for word, latin in (pair.split("=") for pair in """
क्लास=class नाइन=nine इलेवन=eleven टेन=ten ट्वेल्व=twelve इनकम=income सर्टिफिकेट=certificate मार्कशीट=marksheet
स्कॉलरशिप=scholarship अप्रूव=approve फैमिली=family मंथली=monthly पर्सेंट=percent परसेंट=percent मार्क्स=marks आइडेंटिटी=identity प्रूफ=proof जी=ji लेकिन=lekin
मेरा=mera मेरी=meri मेरे=mere मुझे=mujhe बेटा=beta बेटे=bete बेटी=beti उसकी=uski उसके=uske
कक्षा=kaksha में=mein पढ़ता=padhta पढ़ती=padhti पढ़ाई=padhai है=hai हैं=hain हूँ=hoon
दसवीं=dasvin ग्यारहवीं=gyarahvin बारहवीं=barahvin परिवार=parivaar की=ki सालाना=saalana
आय=aay डेढ़=dedh ढाई=dhai साढ़े=saadhe लाख=lakh हजार=hazar रुपये=rupaye रुपए=rupaye
को=ko प्रतिशत=pratishat अंक=ank मिले=mile के=ke लिए=liye आर्थिक=aarthik सहायता=sahayata
चाहिए=chahiye प्रमाण=pramaan पत्र=patra नहीं=nahi पास=paas और=aur हाँ=haan छात्रवृत्ति=chhatravritti
""".split())})
_SOUNDS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह",
                   "k kh g gh ng ch chh j jh ny t th d dh n t th d dh n p ph b bh m y r l v sh sh s h".split(), strict=True))
_VOWELS = dict(zip("अआइईउऊऋएऐओऔऑ", "a aa i ee u oo ri e ai o au o".split(), strict=True))
_SIGNS = dict(zip("ािीुूृेैोौॉंँः्", "aa i i u oo ri e ai o au o n n h".split() + [""], strict=True))


def _render(match):
    raw = match[0]
    if key(raw) in _WORDS:
        return _WORDS[key(raw)]
    word = unicodedata.normalize("NFD", raw)
    result = []
    for i, ch in enumerate(word):
        if ch == "़":
            continue
        if ch in _SOUNDS:
            tail = word[i+1:]
            sound = _SOUNDS[ch]
            if tail.startswith("़"):
                sound = {"ज": "z", "फ": "f", "क": "q", "ड": "r", "ढ": "rh"}.get(ch, sound)
                tail = tail[1:]
            result.append(sound + ("a" if tail and tail[0] in _SOUNDS else ""))
        else:
            result.append(_VOWELS.get(ch, _SIGNS.get(ch, ch)))
    return "".join(result)


def roman_hindi(text: str) -> str | None:
    from .quality import scripts_in
    if scripts_in(text) & {"Arabic", "other"}:
        return None
    if not re.search(r"[\u0904-\u0939\u0958-\u095f]", text):
        return None
    def render(match):
        word = _render(match)
        prefix = text[:match.start()].rstrip()
        if not prefix or prefix[-1] in ".!?।":
            return word[:1].upper() + word[1:]
        return word

    return re.sub(r"[\u0900-\u0963]+", render, text).replace("।", ".")
