"""One canonical evidence unit per source or contiguous section slice."""
from functools import lru_cache
from hashlib import sha256

from backend.knowledge.graph_builder import _shared
from .normalization import alias_map, normalize
from .schemas import Passage


def chunks(text: str, size: int = 900):
    while len(text) > size:
        cut = text.rfind(" ", size // 2, size)
        cut = cut + 1 if cut >= 0 else size
        yield text[:cut]
        text = text[cut:]
    if text:
        yield text


def fingerprint(rows):
    return sha256(repr(tuple(rows)).encode()).hexdigest()


@lru_cache(maxsize=1)
def corpus(g):
    aliases = alias_map(d for _, d in g.nodes(data=True) if d["node_type"] == "document")
    services = [n for n in g if n.startswith("service:")]
    rows = []
    for n in sorted(g):
        s = g.nodes[n]
        if s["node_type"] != "source":
            continue
        links = tuple(sorted(g.predecessors(n)))
        scope = tuple(g.nodes[x]["service_id"] for x in services
                      if x in links or any(g.has_edge(x, y) for y in links))
        labels = [s["section_title"]]
        for key in links:
            d = g.nodes[key]
            name = d["display_name"]
            labels.extend(name.values() if isinstance(name, dict) else [name])
            labels.extend([d.get("field", ""), d.get("action_type", "")])
            for values in d.get("aliases", {}).values():
                labels.extend(values)
        for i, part in enumerate(chunks(s["original_text"])):
            if not part.strip():
                continue
            text = normalize(" ".join([part, *dict.fromkeys(labels)]), aliases)
            rows.append(Passage(s["source_id"], f'{s["source_id"]}:{i}', s["document_id"],
                                s["document_title"], scope, links, s["page_number"], s["section_id"],
                                s["section_title"], part, text, s["language"], s["fictional"],
                                s["knowledge_pack_id"], s["knowledge_version"], s["knowledge_mode"]))
    return tuple(rows), aliases


def build_corpus():
    return corpus(_shared())[0]
