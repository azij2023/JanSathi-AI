"""Adaptive discovery and prompts used only by the isolated interactive graph."""
import asyncio
import re

from backend.documents.resolver import get_candidate_documents
from backend.knowledge import graph_queries as graph
from backend.knowledge.graph_builder import _shared
from backend.knowledge.loader import KnowledgeUnavailableError
from backend.policy.evaluator import evaluate_service_requirements
from backend.policy.schemas import Status
from backend.retrieval.hybrid import retrieve_evidence
from .confirmation import confirm
from .recovery import STATUS, clarify_status
from .documents import observe
from .questions import ask, local

SCHOOL = re.compile(r"\b(?:student|school|education|scholarships?|class|tuition|padhai|fees?)\b"
                    r"|छात्रवृत्ति|शिक्षा|पढ़ाई|स्कूल|कक्षा|फीस", re.I)
OTHER = re.compile(r"\b(?:housing|pension|medical|healthcare|farm|agriculture|ration|jobs?(?!\s+kart[ai]\b)|employment|passport|visa)\b"
                   r"|पासपोर्ट|पेंशन|आवास|राशन|कृषि|इलाज|नौकरी", re.I)
COLLEGE = re.compile(r"\b(?:college|university|undergraduate|postgraduate)\b|कॉलेज|विश्वविद्यालय|स्नातक", re.I)


def drop_selection(t):
    t.selected_service_id = None
    t.invalidate_assessments()
    t.required_fields.clear()
    t.missing_fields.clear()
    t.retrieved_source_ids.clear()
    t.evidence_references.clear()


def stop(t, kind, message):
    t.pending_field = t.pending_question = ""
    t.confirmation_fields.clear()
    t.response_type = kind
    t.assistant_response = message
    t.workflow_status = "incomplete"
    return "finalize"


def unresolved(t):
    return stop(t, "human_referral", local(t,
        "Some details remain unclear. You can review the incomplete report or correct them later.",
        "कुछ जानकारी अस्पष्ट है। अधूरी रिपोर्ट देख सकते हैं या बाद में जानकारी सुधार सकते हैं।",
        "Kuch details clear nahi hain. Adhoori report dekhein ya baad mein details correct karein."))


def unavailable(t):
    drop_selection(t)
    t.candidate_service_ids.clear()
    t.discovery_methods.clear()
    return stop(t, "knowledge_unavailable", local(t,
        "I could not confirm the supporting sources. I’ve withheld the assessment.",
        "स्रोत की पुष्टि नहीं हो सकी। आकलन रोक दिया है।",
        "Sources confirm nahi hue. Assessment rok diya hai."))


def comparison(t, services):
    """Compare the same graph-linked requirement across competing services."""
    records = {}
    for sid in services:
        criteria = [r for r in graph.get_service_requirements(sid)
                    if r["mandatory"] and r["field_name"] == "annual_family_income"]
        if len(criteria) != 1:
            raise KnowledgeUnavailableError
        req = criteria[0]
        for kind, key in [("service", sid), ("requirement", req["requirement_id"])]:
            trace = graph.trace_evidence(sid, kind, key)
            if trace["status"] != "available" or not trace["fictional"]:
                raise KnowledgeUnavailableError
        records[sid] = req
    return records


def ask_income(t, records):
    facts = t.collected_facts
    if "income_amount" in t.deferred_fields or "income_period" in t.deferred_fields:
        return unresolved(t)
    if "income_amount" not in facts or facts.get("income_approximate") or (
            "income_amount" in t.uncertain_facts and facts.get("income_owner") == "family"
            and facts.get("income_period") == "annual"):
        question = next(iter(records.values()))["clarification_question"]
        prompt = local(t, question["en"], question["hi"], "Parivaar ki saalana income kitni hai?")
        if "income_amount" in facts:
            prompt = local(t, "What is the correct annual family income?", "परिवार की सही सालाना आय कितनी है?",
                           "Family ki sahi saalana income kitni hai?")
        if len(records) > 1:
            prompt = local(t, "The pathways use different income ranges. ",
                           "दोनों मार्गों की आय सीमाएँ अलग हैं। ",
                           "Dono pathways ki income ranges alag hain. ") + prompt
        if t.previous_question_field == "income_amount" and "income_amount" not in facts:
            prompt = local(t,
                "You can type the annual family income in digits, or say ‘skip’ if you don’t know it.",
                "परिवार की सालाना आय अंकों में लिखें। पता न हो तो ‘पता नहीं’ कहें।",
                "Family ki saalana income digits mein likhein. Agar nahi maloom to ‘pata nahi’ bol sakte hain.")
        ask(t, "income_amount", prompt)
    elif facts.get("income_owner") != "family":
        if facts.get("income_owner") or "income_owner" in t.deferred_fields:
            ask(t, "income_amount", local(t, "What is the total annual income of the family?",
                                          "परिवार की कुल सालाना आय कितनी है?", "Family ki total saalana income kitni hai?"))
        else:
            ask(t, "income_owner", local(t, "Is this the total family income?", "क्या यह परिवार की कुल आय है?",
                                         "Kya yeh total family income hai?"))
    elif facts.get("income_period") in {"daily", "weekly"}:
        ask(t, "income_amount", local(t, "What is the total annual family income in rupees?",
            "परिवार की कुल सालाना आय रुपये में कितनी है?", "Family ki total annual income rupees mein kitni hai?"))
    elif not facts.get("income_period"):
        ask(t, "income_period", local(t, "Is that family income monthly or annual?",
                                      "परिवार की यह आय मासिक है या सालाना?", "Yeh income mahine ki hai ya poore saal ki?"))
    elif facts["income_period"] == "monthly" and not facts.get("conversion_confirmed"):
        ask(t, "income_amount", local(t, "May I multiply the monthly family income by twelve for a year?",
                                      "सालाना आय के लिए मासिक पारिवारिक आय को बारह से गुणा करूँ?",
                                      "Saalana income ke liye monthly family income ko twelve se multiply karun?"))
        t.confirmation_fields = ["conversion_confirmed"]
    elif "income_amount" not in t.confirmed_facts:
        confirm(t, "income_amount")
    else:
        return None
    return "finalize"


async def discover(t, services):
    # Add the shared service vocabulary after the scope check. A passage is a
    # candidate only through its validated association with an active service.
    labels = [d["service_name"]["en"].rsplit(" ", 1)[0] for d in services.values()]
    topic = t.current_message + " " + " ".join(sorted(set(labels)))
    result = await asyncio.to_thread(retrieve_evidence, topic, intent=t.current_intent,
                                     entities=t.collected_facts, top_k=len(_shared()))
    if result.retrieval_status != "evidence_found":
        return []
    t.discovery_methods = result.retrieval_methods_used
    candidates = []
    for row in result.evidence_passages:
        if (not row.fictional or row.knowledge_mode != "demo" or row.knowledge_pack_id != t.knowledge_pack_id
                or row.knowledge_version != t.knowledge_pack_version):
            raise KnowledgeUnavailableError
        for sid in row.service_ids:
            if sid in services and row.source_id in services[sid]["source_ids"] and sid not in candidates:
                candidates.append(sid)
    return candidates


async def identify(t):
    try:
        return await route(t)
    except (KnowledgeUnavailableError, OSError, ValueError, RuntimeError, KeyError):
        return unavailable(t)


async def route(t):
    facts = t.collected_facts
    if facts.get("education_stage") or facts.get("course") or COLLEGE.search(t.current_message):
        drop_selection(t)
        t.candidate_service_ids.clear()
        t.explicit_path = None
        t.discovery_methods.clear()
        return stop(t, "knowledge_unavailable", local(t,
            "There is no supported college scholarship pathway in this fictional guide.",
            "इस काल्पनिक मार्गदर्शिका में कॉलेज छात्रवृत्ति का मार्ग उपलब्ध नहीं है।",
            "Is fictional guide mein college scholarship ka pathway nahi hai."))
    g = _shared()
    if not t.development or not g.graph["fictional"] or g.graph["knowledge_mode"] != "demo":
        return unavailable(t)
    services = {d["service_id"]: d for _, d in g.nodes(data=True)
                if d["node_type"] == "service" and d["active_status"] == "active"
                and "education_financial_assistance" in d["supported_intents"]}
    text = t.current_message.lower().strip(" .?!।")
    named = [sid for sid, record in services.items() if text in
             {sid.split("-")[-1], "pathway " + sid.split("-")[-1], *(x.lower() for x in record["service_name"].values())}]
    if (not named and not t.candidate_service_ids and not (
            t.current_intent == "education_financial_assistance" or "education_level" in facts
            or SCHOOL.search(text) and t.current_intent in {"document_inquiry", "service_inquiry", "provide_information"})):
        if t.documents:
            observe(t, {d["document_id"]: d for sid in services for d in graph.get_service_documents(sid)})
            if t.previous_question_field == "support":
                ask(t, "support", local(t,
                    "I've updated the document details. Which school expense is this for?",
                    "दस्तावेज़ की जानकारी बदल दी है। यह स्कूल के किस खर्च के लिए है?",
                    "Document details update ho gayi. Yeh school ke kis kharch ke liye hai?"))
                return "finalize"
            ask(t, "support", local(t,
                "I've noted your document information. What school expenses do you need help with?",
                "दस्तावेज़ की बात दर्ज कर ली है। स्कूल के किस खर्च में मदद चाहिए?",
                "Document ki baat note kar li hai. School ke kis kharch mein madad chahiye?"))
            return "finalize"
        if t.correction and "income_amount" in t.changed:
            ask(t, "support", local(t,
                "I've updated the amount. Is this for school fees or another education expense?",
                "राशि बदल दी है। क्या मदद स्कूल की फीस या पढ़ाई के दूसरे खर्च के लिए चाहिए?",
                "Amount update kar diya. Kya school fees ya padhai ke kisi aur kharch ke liye madad chahiye?"))
            return "finalize"
        if "income_amount" in facts:
            ask(t, "support", local(t,
                "I've noted the income. What help do you need with school expenses?",
                "आय दर्ज कर ली है। स्कूल के खर्च में कैसी मदद चाहिए?",
                "Income note kar li hai. School ke kharch ke liye kya madad chahiye?"))
            return "finalize"
        return stop(t, "unsupported_request", local(t,
            "This demo only covers student support. You can ask about school expenses.",
            "यह डेमो केवल विद्यार्थी सहायता के लिए है। स्कूल के खर्च के बारे में पूछ सकते हैं।",
            "Yeh demo sirf student support ke liye hai. School fees ke baare mein pooch sakte hain."))
    same_pack = (t.knowledge_pack_id, t.knowledge_pack_version) == (g.graph["knowledge_pack_id"], g.graph["knowledge_version"])
    t.knowledge_pack_id = g.graph["knowledge_pack_id"]
    t.knowledge_pack_version = g.graph["knowledge_version"]
    # A follow-up about a document cannot expand an already complete
    # candidate set in the same validated demo pack.
    if (not same_pack or set(t.candidate_service_ids) != services.keys()
            or t.current_intent == "education_financial_assistance"):
        t.candidate_service_ids = await discover(t, services)
    if not t.candidate_service_ids or not set(t.candidate_service_ids) <= services.keys():
        return unavailable(t)
    if named:
        t.explicit_path = named[0]
    elif t.correction and t.changed & {"income_amount", "income_owner", "income_period"}:
        t.explicit_path = None
    records = comparison(t, t.candidate_service_ids)
    was = t.selected_service_id
    drop_selection(t)
    pending = ask_income(t, records)
    if pending:
        observe(t, {d["document_id"]: d for sid in records for d in graph.get_service_documents(sid)})
        t.missing_fields = [key for key in ("income_amount", "income_owner", "income_period")
                            if key not in facts and (key == "income_amount" or "income_amount" in facts)]
        return pending
    if t.explicit_path in records:
        t.selected_service_id = t.explicit_path
    else:
        matches = []
        for sid, record in records.items():
            report = evaluate_service_requirements(sid, facts, conflicts=t.assessment_conflicts(), development=True)
            row = next(r for r in report.requirements if r.requirement_id == record["requirement_id"])
            if row.assessment_status == Status.APPEARS_SATISFIED and row.rules and row.evidence_references:
                matches.append(report)
        if len(matches) != 1:
            return stop(t, "human_referral", local(t,
                "The income does not identify a single pathway. Review the figures or choose a pathway to explore.",
                "आय से एक मार्ग तय नहीं हुआ। राशि जाँचें या देखने के लिए मार्ग चुनें।",
                "Income se ek pathway select nahi hua. Amount check karein ya pathway choose karein."))
        t.matched_policy = matches[0]
        t.selected_service_id = t.matched_policy.service_id
    if was != t.selected_service_id:
        t.deferred_fields.discard("academic_record_state")
    return "assess"


def check_answer(t):
    """Ask only for the specific numeric fact that remains unconfirmed."""
    facts = t.collected_facts
    for key in ("income_amount", "marks_percentage"):
        if key not in facts or key in t.confirmed_facts or key in t.deferred_fields or key in t.uncertain_facts:
            continue
        confirm(t, key)
        return True
    return False


def study_summary(t):
    facts = t.collected_facts
    if (t.conflicting_facts or "education_level" not in t.changed or not t.pending_question
            or t.uncertain_facts & {"marks_percentage", "education_level"}):
        return ""
    grade = facts["education_level"]
    exam, score = facts.get("previous_exam_level"), facts.get("marks_percentage")
    if not exam or score is None or facts.get("marks_context") != "previous":
        return ""
    who = {"son": ("Your son", "आपका बेटा", "Aapka beta"),
           "daughter": ("Your daughter", "आपकी बेटी", "Aapki beti")}.get(
               facts.get("beneficiary"), ("The student", "विद्यार्थी", "Student"))
    return local(t,
        f"{who[0]} is in {grade} and scored {score:g}% in {exam}. ",
        f"{who[1]} अभी कक्षा {grade.split()[-1]} में है। कक्षा {exam.split()[-1]} में {score:g} प्रतिशत अंक मिले। ",
        f"{who[2]} abhi {grade} mein hai. {exam} mein {score:g}% marks mile. ")


def finish(t):
    if t.response_type in {"authority_boundary", "unsupported_request", "greeting", "human_referral"} or (
            t.response_type == "information_summary" and "question" not in t.nodes):
        t.current_stage = t.response_type
        if t.pending_question:
            t.assistant_response += " " + t.pending_question
        return
    if t.pending_field in STATUS and t.previous_question_field in STATUS and not t.changed:
        if t.operation != "status_review":
            clarify_status(t)
        t.question_attempts = min(20, t.question_attempts + 1)
        t.current_stage = t.response_type
        return
    if t.pending_field and t.pending_field == t.previous_question_field and not t.changed:
        t.question_attempts += 1
    else:
        t.question_attempts = 0
    if t.question_attempts >= 2 and (t.pending_field.startswith("document:") or t.confirmation_fields):
        t.question_attempts = min(t.question_attempts, 20)
        t.assistant_response = local(t, "Choose an answer below or review the partial report.",
            "नीचे उत्तर चुनें या अभी तक की रिपोर्ट देखें।",
            "Neeche jawab chunein ya ab tak ki report dekhein.")
        t.current_stage = "clarification"
        return
    if t.question_attempts >= 2 and not (t.operation == "repeat" and not t.clarification_required):
        t.deferred_fields.add(t.pending_field)
        unresolved(t)
        t.current_stage = t.response_type
        return
    if t.pending_question and t.response_type == "information_summary":
        t.assistant_response = t.pending_question
    if t.selected_service_id and t.requirement_assessments:
        service = graph.get_node_summary("service", t.selected_service_id)["service_name"]
        name = service["hi" if t.preferred_language == "hi" else "en"]
        if not t.pending_question and t.document_checklist and t.response_type == "information_summary":
            checklist = t.document_checklist
            score = checklist.readiness.document_readiness
            count = f"{score.numerator}/{score.denominator}" if score.denominator else local(
                t, "not assessed", "आकलन नहीं हुआ", "assessment nahi hua")
            if score.unresolved:
                count += local(t, " (provisional)", " (अस्थायी)", " (provisional)")
            action = checklist.primary_action
            label = action.label[t.preferred_language]
            if action.document_id:
                document = get_candidate_documents(t.selected_service_id)[action.document_id]
                label += " — " + document["document_name"]["hi" if t.preferred_language == "hi" else "en"]
            t.assistant_response = name + local(t,
                f" · Self-reported documents {count}. ", f" · बताए गए दस्तावेज़ {count}। ",
                f" · Bataye gaye documents {count}. ") + label + "."
            if any(r.assessment_status == Status.HUMAN_REVIEW for r in t.requirement_assessments):
                t.assistant_response += local(t, " Some requirements need human review. See the report.",
                    " कुछ शर्तों की मानव समीक्षा ज़रूरी है। रिपोर्ट देखें।",
                    " Kuch requirements ko human review chahiye. Report dekhein.")
        if any(r.assessment_status == Status.APPEARS_UNSATISFIED and r.evidence_references
               for r in t.requirement_assessments):
            t.assistant_response = local(t, "A reported value falls outside a demo rule. See the report. ",
                "बताई गई जानकारी डेमो की एक शर्त से मेल नहीं खाती। रिपोर्ट देखें। ",
                "Ek detail demo rule se match nahi karti. Report dekhein. ") + t.assistant_response
    t.current_stage = t.response_type
    t.assistant_response = study_summary(t) + t.assistant_response
