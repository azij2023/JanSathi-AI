"""Transport-neutral turn boundary and isolated offline development entry point."""
from time import perf_counter
from uuid import UUID

from langsmith import tracing_context

from backend import config
from backend.intelligence.llm import generate_reply
from backend.knowledge.graph_builder import _shared
from backend.knowledge.loader import KnowledgeUnavailableError
from .graph import compile_graph
from .memory import Sessions
from .state import Session, Turn, Language


async def offline(message, language):
    return await generate_reply(message, language, allow_provider=False)


class Workflow:
    def __init__(self, generator=offline, *, development=False, memory=None):
        self.memory = memory or Sessions(config.SESSION_MAX_COUNT, config.SESSION_TIMEOUT_SECONDS)
        self.development = development
        self.graph = compile_graph(offline if development else generator)

    async def run(self, owner: str, message: str, language: Language = "en",
                  sid: UUID | None = None, *, service_id: str | None = None) -> Turn:
        start = perf_counter()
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
            t = Turn(**session.model_dump(exclude={"preferred_language"}), preferred_language=language,
                     current_message=message, development=self.development)
            if service_id and self.development and not session.turn_id:
                t.selected_service_id = service_id
            with tracing_context(enabled=False):
                result = await self.graph.ainvoke({"turn": t}, {"recursion_limit": 12})
            t = result["turn"]
            t.duration_ms = round((perf_counter() - start) * 1000, 3)
            entry.state = t.snapshot()
            return t
