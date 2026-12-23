"""Render exactly the question whose answer the session will accept."""
from .questions import ask, local, LABELS


def ask_percentage(t):
    n = f"{t.pending_percentage:g}"
    ask(t, "percentage_meaning", local(t,
        f"You mentioned {n}%. Is that an actual exam result or a target?",
        f"आपने {n} प्रतिशत बताया। क्या ये आपके प्राप्त अंक हैं या आपका लक्ष्य है?",
        f"Aapne {n} percent bataya. Kya ye actual marks hain ya aapka target hai?"),
        "percentage_meaning")


def confirm(t, key):
    facts = t.collected_facts
    value = facts[key]
    fields = [key]
    if key == "marks_percentage":
        n = f"{value:g}"
        if facts.get("marks_context") == "reported" or (t.interactive and facts.get("marks_context") != "previous"):
            ask(t, "exam_context", local(t,
                f"Was {n}% the result of the most recent exam?",
                f"क्या पिछली परीक्षा में {n} प्रतिशत अंक मिले थे?",
                f"Kya pichhli exam mein {n} percent marks aaye the?"), "exam_context")
            return
        exam = facts.get("previous_exam_level")
        if exam:
            fields.append("previous_exam_level")
        previous = facts.get("marks_context") == "previous"
        en = f"the {exam} exam" if exam else "the previous exam" if previous else "the exam"
        hi = f"कक्षा {exam.split()[-1]} की परीक्षा" if exam else "पिछली परीक्षा" if previous else "परीक्षा"
        mix = f"{exam} ki exam" if exam else "pichhli exam" if previous else "exam"
        question = local(t, f"I heard {n}% in {en}. Is that right?",
                         f"मैंने समझा कि {hi} में {n} प्रतिशत अंक मिले। क्या यह सही है?",
                         f"Maine samjha ki {mix} mein {n} percent marks aaye. Kya yeh sahi hai?")
    elif key == "income_amount":
        n = str(int(value)) if value == int(value) else str(value)
        if t.interactive:
            whole, dot, decimal = n.partition(".")
            groups = [whole[-3:]]
            whole = whole[:-3]
            while whole:
                groups.insert(0,whole[-2:])
                whole = whole[:-2]
            n = ",".join(groups) + dot + decimal
        owner = facts.get("income_owner")
        period = facts.get("income_period")
        if owner in {"family", "personal"}:
            fields.append("income_owner")
        if period:
            fields.append("income_period")
        whose = {"family": ("family ", "परिवार की ", "family ki "),
                 "personal": ("personal ", "आपकी व्यक्तिगत ", "aapki personal ")}.get(owner, ("", "", ""))
        when = {"annual": (" a year", " सालाना", " saalana"),
                "daily": (" daily", " प्रतिदिन", " daily"),
                "weekly": (" weekly", " प्रति सप्ताह", " weekly"),
                "monthly": (" a month", " प्रति माह", " har mahine")}.get(period, ("", "", ""))
        approx = ("about ", "लगभग ", "lagbhag ") if facts.get("income_approximate") else ("", "", "")
        question = local(t, f"Is the {whose[0]}income {approx[0]}₹{n}{when[0]}?",
                         f"क्या {whose[1]}आय {approx[1]}₹{n}{when[1]} है?",
                         f"Kya {whose[2]}income {approx[2]}₹{n}{when[2]} hai?")
    elif key == "education_level":
        question = local(t, f"Is the student currently in {value}?",
                         f"क्या अभी कक्षा {value.split()[-1]} में पढ़ रहे हैं?",
                         f"Kya abhi {value} mein padh rahe hain?")
    else:
        label = local(t, *LABELS[key])
        question = local(t, f"Did I get the {label} right ({value})?",
                         f"क्या मैंने {label} सही समझा ({value})?",
                         f"Kya maine {label} sahi samjha ({value})?")
    t.pending_field = key
    t.pending_question = t.assistant_response = question
    t.confirmation_fields = fields
    t.response_type = "confirmation"


def acknowledge_percentage(t):
    p = t.percentages[0]
    n = f"{p.mention.value:g}"
    if p.kind == "target":
        return local(t, f"I understand that {n}% is your goal.",
                     f"समझ गया कि आपका लक्ष्य {n} प्रतिशत है।",
                     f"Samajh gaya ki aapka target {n} percent hai.")
    if p.kind in {"predicted", "expected"}:
        return local(t, f"I understand that {n}% is an estimate. I’ll leave the result open.",
                     f"{n} प्रतिशत एक अनुमान है। वास्तविक अंक अभी दर्ज नहीं किए हैं।",
                     f"{n} percent ek estimate hai. Actual marks abhi record nahi kiye hain.")
    return local(t, "I’ll leave the exam result open.", "परीक्षा के अंक अभी दर्ज नहीं किए हैं।",
                 "Exam ke marks abhi record nahi kiye hain.")
