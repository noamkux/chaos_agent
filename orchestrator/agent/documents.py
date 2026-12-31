"""The company's own documents, searched by the model beside what earlier runs found (ADR-0044).

Terms used in this file:
- document: a Markdown file from the customer's Git repository, cloned into a folder by the clone-docs
  container before the run starts.
- section: the text under one heading, named by its headings from the top: "Checkout > Email".
- claim: what a document says about the application. It may be outdated or wrong; only an experiment shows it.

Flow: before the first call of the model, refresh reads the folder, removes secrets, cuts every document into
chunks, and makes the stored documents of the namespace the same as the folder: new chunks are embedded,
chunks that are gone are deleted, and the rest are left alone. When the folder cannot be read, the documents
of the last run stay and the run goes on.
"""
import os
import re
import sys
from pathlib import Path

from agent import knowledge
from storage import db

SUFFIXES = {".md", ".markdown"}
MAX_FILE_BYTES = 500_000
# More than this is a whole wiki: embedding it would hold up every first run.
MAX_CHUNKS = 2000
# The embedding model reads 512 tokens and ignores the rest: about this many characters of English.
CHUNK_CHARS = 1500
REDACTED = "[redacted]"

# Best effort, on what secrets usually look like. The value is replaced and its name stays, so the text still reads.
SECRET_PATTERNS = [
    re.compile(r"()-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)", re.DOTALL),
    # The password in a URL: postgres://user:password@host.
    re.compile(r"(\b[a-z][a-z0-9+.-]*://[^\s/:@]*:)[^\s/@]+(?=@)", re.IGNORECASE),
    re.compile(r"(\b(?:Bearer|Basic)\s+)[A-Za-z0-9+/_.~=-]{16,}", re.IGNORECASE),
    # Keys known by their prefix: AWS, GitHub, GitLab, Slack, Google, Anthropic and OpenAI, and any JWT.
    re.compile(r"()\b(?:(?:AKIA|ASIA)[A-Z0-9]{16}|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|glpat-[\w-]{20,}"
               r"|xox[abeprs]-[\w-]{10,}|AIza[\w-]{35}|sk-[\w-]{20,}|eyJ[\w-]+\.[\w-]+\.[\w-]+)"),
    # A name that says secret, then its value: DB_PASSWORD=x, "api_key": "x", or a table row | password | x |.
    re.compile(r"""([\w-]*(?:password|passwd|secret|token|api[_-]?key|access[_-]?key)[\w-]*["'`*]*[ \t]*[:=|][ \t]*["'`]?)"""
               r"""[^\s"'`|]+""", re.IGNORECASE),
]


def source():
    """Where the documents are, from the environment the chart sets, or None when no documents are configured."""
    folder = os.environ.get("DOCS_DIR")
    if not folder:
        return None
    commit_file = Path(os.environ.get("DOCS_COMMIT_FILE") or "/nonexistent")
    return {"folder": folder, "commit": commit_file.read_text().strip() if commit_file.is_file() else None}


def redact(text):
    """The text with its secrets replaced, and how many were."""
    count = 0
    for pattern in SECRET_PATTERNS:
        text, found = pattern.subn(lambda match: match.group(1) + REDACTED, text)
        count += found
    return text, count


def read_documents(folder):
    """Every Markdown file under the folder as (path, text), and the files left out with the reason. A link is
    never followed: one that points outside the folder would read the pod's own files, its API key included."""
    root = Path(folder)
    if not root.is_dir():
        raise FileNotFoundError(f"{folder} does not exist: the clone failed or the path is wrong, "
                                "see the log of the clone-docs container")
    documents, skipped = [], []
    for directory, folders, names in os.walk(root):
        folders[:] = sorted(name for name in folders if not name.startswith("."))
        for name in sorted(names):
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            if path.suffix.lower() not in SUFFIXES:
                continue
            if path.is_symlink() or not path.is_file():
                skipped.append({"file": relative, "reason": "not a regular file"})
            elif path.stat().st_size > MAX_FILE_BYTES:
                skipped.append({"file": relative, "reason": f"larger than {MAX_FILE_BYTES} bytes"})
            else:
                try:
                    # NUL is valid UTF-8, and Postgres refuses it in a text column.
                    documents.append((relative, path.read_text(encoding="utf-8").replace("\x00", "")))
                except UnicodeDecodeError:
                    skipped.append({"file": relative, "reason": "not UTF-8 text"})
    return documents, skipped


def sections(text):
    """The document as (title, body), one for every heading that has text of its own. A # inside a code block
    is a comment, not a heading."""
    found, headings, lines, fence = [], [], [], None

    def close():
        body = "\n".join(lines).strip()
        if body:
            found.append((" > ".join(title for _, title in headings), body))
        lines.clear()

    for line in text.splitlines():
        mark = re.match(r"\s*(```|~~~)", line)
        if mark and fence in (None, mark.group(1)):
            fence = None if fence else mark.group(1)
        heading = None if fence else re.match(r"(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if heading:
            close()
            level = len(heading.group(1))
            headings[:] = [entry for entry in headings if entry[0] < level] + [(level, heading.group(2))]
        else:
            lines.append(line)
    close()
    return found


def split(text, limit=CHUNK_CHARS, separators=("\n\n", "\n", " ")):
    """The text in pieces of at most limit characters, cut between paragraphs, then lines, then words."""
    if len(text) <= limit:
        return [text]
    if not separators:
        return [text[start:start + limit] for start in range(0, len(text), limit)]
    pieces, current = [], ""
    for part in text.split(separators[0]):
        joined = current + separators[0] + part if current else part
        if len(joined) <= limit:
            current = joined
            continue
        if current:
            pieces.append(current)
        *full, current = split(part, limit, separators[1:])
        pieces += full
    return pieces + ([current] if current.strip() else [])


def document_chunks(documents):
    """The chunks of every document, each starting with its file and section, so a chunk read alone says where
    it came from. The same text twice in one section is one chunk."""
    chunks = {}
    for file, text in documents:
        for section, body in sections(text):
            for piece in split(body):
                where = f'{file}, section "{section}"' if section else file
                content = f"{where}:\n{piece}"
                digest = knowledge.content_hash(content)
                chunks[digest] = {"file": file, "section": section, "content": content, "content_hash": digest}
    return list(chunks.values())


def store(conn, namespace, chunks, embed=knowledge.embed_passages):
    """Make the stored documents of the namespace exactly these chunks. Returns how many were added and removed."""
    from pgvector.psycopg import register_vector
    register_vector(conn)
    hashes = [chunk["content_hash"] for chunk in chunks]
    stored = {row[0] for row in conn.execute(
        "SELECT content_hash FROM knowledge_chunks WHERE namespace = %s AND kind = 'doc'", (namespace,))}
    new = [chunk for chunk in chunks if chunk["content_hash"] not in stored]
    # Embedded before anything is deleted: if it fails, the stored documents are as they were.
    vectors = embed([chunk["content"] for chunk in new]) if new else []
    removed = conn.execute(
        "DELETE FROM knowledge_chunks WHERE namespace = %s AND kind = 'doc' AND NOT content_hash = ANY(%s)",
        (namespace, hashes)).rowcount
    for chunk, vector in zip(new, vectors):
        conn.execute(
            """
            INSERT INTO knowledge_chunks (namespace, kind, file, section, content, content_hash, embedding)
            VALUES (%s, 'doc', %s, %s, %s, %s, %s::vector)
            """,
            (namespace, chunk["file"], chunk["section"], chunk["content"], chunk["content_hash"], vector))
    conn.commit()
    return len(new), removed


def stored_files(conn, namespace):
    """The files the model can search now."""
    return [row[0] for row in conn.execute(
        "SELECT DISTINCT file FROM knowledge_chunks WHERE namespace = %s AND kind = 'doc' ORDER BY file", (namespace,))]


def refresh(conn, run_id, namespace, docs):
    """Bring the stored documents up to date, recorded as a step, and return the files the model can search.
    Without documents configured, the ones an earlier run stored are removed. Best effort: documents that
    cannot be read or stored do not stop a run, which then has the documents of the last run that could."""
    if docs is None:
        conn.execute("DELETE FROM knowledge_chunks WHERE namespace = %s AND kind = 'doc'", (namespace,))
        conn.commit()
        return []
    step_id, _ = db.start_step(conn, run_id, "index_documents", docs, allowed=True)
    try:
        documents, skipped = read_documents(docs["folder"])
        redacted = 0
        for number, (file, text) in enumerate(documents):
            text, count = redact(text)
            documents[number] = (file, text)
            redacted += count
        chunks = document_chunks(documents)
        if not chunks:
            raise ValueError(f"no Markdown text in {docs['folder']}")
        if len(chunks) > MAX_CHUNKS:
            raise ValueError(f"{len(chunks)} chunks, and at most {MAX_CHUNKS} are indexed: "
                             "point orchestrator.docs.path at a smaller folder")
        added, removed = store(conn, namespace, chunks)
        output = {"files": len(documents), "chunks": len(chunks), "added": added, "removed": removed,
                  "secrets_redacted": redacted, "skipped": skipped}
    except Exception as exc:
        conn.rollback()
        output = {"error": f"{type(exc).__name__}: {exc}"}
        print(f"warning: the documents were not refreshed: {output['error']}", file=sys.stderr, flush=True)
    db.finish_step(conn, step_id, output)
    return stored_files(conn, namespace)
