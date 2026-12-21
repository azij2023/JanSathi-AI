# Approved knowledge pack drop location

Do not place confidential organizer documents, source PDFs, or restricted extracted text in Git. This directory is ignored except for this README.

When an organizer-approved pack is supplied, place a complete reviewed pack in a private local directory and configure `KNOWLEDGE_MODE=approved` plus `KNOWLEDGE_PACK_PATH` to that directory. The loader requires an approved, non-fictional manifest and approved source records. It fails closed when no valid pack is configured; it does not use the fictional demonstration data.
