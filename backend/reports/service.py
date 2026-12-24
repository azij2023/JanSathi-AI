"""Read-only session access. No transaction creates or resumes a conversation."""
import asyncio

from backend.database.schemas import RevisionConflict, SavedUnavailable
from .builder import build_case_file


def _check_scope(state, development):
    from backend.knowledge.public_scholarships import enabled
    if not development and ((state.knowledge_mode == "public") != enabled()):
        raise SavedUnavailable
    if not development and (
        (state.knowledge_mode == "demo" and (state.selected_service_id or state.knowledge_pack_id))
        or (state.document_checklist and state.document_checklist.fictional)
    ):
        raise SavedUnavailable


async def get_case_report(workflow, owner, sid, language=None):
    memory = workflow.memory
    memory.expire()
    entry = memory.entries.get(sid)
    if entry:
        if not owner or entry.owner != owner:
            raise SavedUnavailable
        async with entry.lock:
            state = entry.state.model_copy(deep=True)
            if not state.turn_id or memory.entries.get(sid) is not entry:
                raise SavedUnavailable
            _check_scope(state, workflow.development)
            case = await asyncio.to_thread(build_case_file, state, language, development=workflow.development)
            if memory.entries.get(sid) is not entry or memory.clock() - entry.touched >= memory.timeout:
                raise SavedUnavailable
            return case
    store = workflow.repository
    if not store or store.scope != ("demo" if workflow.development else "public"):
        raise SavedUnavailable
    saved = await asyncio.to_thread(store.load_saved_session, owner, sid)
    _check_scope(saved.state, workflow.development)
    case = await asyncio.to_thread(build_case_file, saved.state, language, revision=saved.info.revision,
                                   development=workflow.development)
    current = await asyncio.to_thread(store.load_saved_session, owner, sid)
    if current.info.revision != saved.info.revision:
        raise RevisionConflict
    return case
