"""Transport-neutral turn boundary and isolated offline development entry point."""
import asyncio
from time import perf_counter
from uuid import UUID

from langsmith import tracing_context

from backend import config
from backend.database.repository import Repository
from backend.database.schemas import ResumeInfo, SavedInfo, RevisionConflict, SavedUnavailable
from backend.intelligence.llm import generate_reply
from backend.knowledge.graph_builder import _shared
from backend.knowledge.loader import KnowledgeUnavailableError
from backend.workflow.scholarships import catalog, guidance
from .graph import compile_graph
from .suggestions import expected, resolve, StaleChoice
from .memory import Sessions
from .restoration import restore_workflow_state
from .state import Session, Turn, Language


async def offline(message, language):
    return await generate_reply(message, language, allow_provider=False)


class Workflow:
    def __init__(self, generator=offline, *, development=False, interactive=False, memory=None, repository: Repository | None = None):
        if repository and repository.scope != ("demo" if development else "public"):
            raise ValueError("Workflow and storage scopes differ")
        if interactive and (not development or repository is not None):
            raise ValueError("Interactive demonstrations require temporary development storage")
        self.interactive = interactive
        self.repository = repository
        self.memory = memory or Sessions(config.SESSION_MAX_COUNT, config.SESSION_TIMEOUT_SECONDS)
        self.development = development
        self.graph = compile_graph(offline if development else generator)

    async def save_progress(self, owner, sid, *, consent):
        if not self.repository or consent is not True:
            raise SavedUnavailable
        self.memory.expire()
        entry = self.memory.entries.get(sid)
        if entry is None or entry.owner != owner:
            raise SavedUnavailable
        async with entry.lock:
            if self.memory.entries.get(sid) is not entry:
                raise SavedUnavailable
            info = await asyncio.to_thread(self.repository.save_progress, owner, entry.state, consent=consent)
            self.memory.reset(owner, sid)
            return SavedInfo(**info.model_dump(), expected_answer=expected(entry.state, info.revision))

    async def resume(self, owner, sid):
        if not self.repository:
            raise SavedUnavailable
        saved = await asyncio.to_thread(self.repository.load_saved_session, owner, sid)
        turn, summary, changed, unavailable = await asyncio.to_thread(
            restore_workflow_state, saved.state, self.development)
        info = await asyncio.to_thread(self.repository.update_session, owner, turn.snapshot(), saved.info.revision,
                                       event="resume", route="restore",
                                       outcome="knowledge_unavailable" if unavailable else "restored")
        return ResumeInfo(**info.model_dump(), summary=summary, question=turn.pending_question,
                          public_scholarship=guidance(turn, catalog.available()) if not self.development else None,
                          expected_answer=expected(turn, info.revision),
                          reassessed=changed, knowledge_unavailable=unavailable)

    async def delete_saved(self, owner, sid):
        if not self.repository:
            raise SavedUnavailable
        deleted = await asyncio.to_thread(self.repository.delete_session, owner, sid)
        if deleted:
            self.memory.reset(owner, sid)
        return deleted

    async def reset(self, owner, sid, revision=None):
        self.memory.reset(owner, sid)
        if self.repository and revision is not None and sid:
            await asyncio.to_thread(self.repository.detach, owner, sid, revision)

    async def run(self, owner: str, message: str, language: Language = "en",
                  sid: UUID | None = None, *, service_id: str | None = None, revision: int | None = None, selection=None) -> Turn:
        start = perf_counter()
        if selection and not sid:
            raise StaleChoice
        if revision is not None:
            if not self.repository or not sid:
                raise SavedUnavailable
            saved = await asyncio.to_thread(self.repository.load_saved_session, owner, sid)
            if saved.info.revision != revision:
                raise RevisionConflict
            restored, _, changed, unavailable = await asyncio.to_thread(
                restore_workflow_state, saved.state, self.development)
            if changed or (unavailable and saved.state.selected_service_id):
                # Revisit the new question before interpreting a contextual reply.
                raise RevisionConflict
            if selection:
                message = resolve(restored, selection, revision)
            t = await self._turn(restored.snapshot(), message, language, start)
            info = await asyncio.to_thread(self.repository.update_session, owner, t.snapshot(), revision,
                                           changed=t.changed, route=t.processing_route, outcome=t.response_type)
            t.saved_revision = info.revision
            return t
        if sid and self.repository and sid not in self.memory.entries and await asyncio.to_thread(
                self.repository.contains, sid):
            raise RevisionConflict
        async with self.memory.transaction(owner, sid) as entry:
            session = entry.state
            if session.knowledge_pack_id:
                try:
                    meta = _shared().graph if config.KNOWLEDGE_MODE == session.knowledge_mode else {}
                except (KnowledgeUnavailableError, ValueError, OSError):
                    meta = {}
                if (meta.get("knowledge_pack_id"), meta.get("knowledge_version")) != (
                        session.knowledge_pack_id, session.knowledge_pack_version):
                    session = Session(session_id=session.session_id, turn_id=session.turn_id)
            if not self.development and session.turn_id and (
                    (session.knowledge_mode == "public") != catalog.enabled()):
                # A caller may provide a UUID for a fresh conversation. Drop all prior context.
                session = Session(session_id=session.session_id)
            if selection:
                if not self.development and catalog.enabled():
                    pack = catalog.available()
                    if not pack or session.public_version != pack.version:
                        raise StaleChoice
                message = resolve(session, selection)
            t = await self._turn(session, message, language, start, service_id)
            entry.state = t.snapshot()
            return t

    async def _turn(self, session, message, language, start, service_id=None):
        t = Turn(**session.model_dump(exclude={"preferred_language", "interactive"}), preferred_language=language,
                 current_message=message, development=self.development, interactive=self.interactive,
                 previous_question_field=session.pending_field)
        if service_id and self.development and not session.turn_id:
            t.selected_service_id = service_id
        with tracing_context(enabled=False):
            result = await self.graph.ainvoke({"turn": t}, {"recursion_limit": 12})
        t = result["turn"]
        if not self.development and catalog.enabled():
            pack = catalog.available()
            version = pack.version if pack else ""
            if session.turn_id and session.public_version != version:
                t.public_review = True
            t.public_version = version
        t.duration_ms = round((perf_counter() - start) * 1000, 3)
        return t
