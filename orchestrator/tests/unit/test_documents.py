"""The company's documents: what is read, what is removed from them, how they are cut, and what a run does when
they cannot be read."""
import pytest

from agent import documents, knowledge, loop

DOCUMENT = """Intro before any heading.

# Shop

## Checkout

### Email
The email is optional.

```bash
# not a heading
restart mail
```

## Cart
Carts live in Redis.
"""


@pytest.fixture
def folder(tmp_path):
    root = tmp_path / "docs"
    (root / "incidents").mkdir(parents=True)
    (root / "shop.md").write_text(DOCUMENT)
    (root / "incidents" / "one.markdown").write_text("# Incident\nThe cache went down.")
    return root


def test_markdown_files_are_read_and_everything_else_is_ignored(folder):
    (folder / "diagram.png").write_bytes(b"\x89PNG")
    (folder / ".github").mkdir()
    (folder / ".github" / "template.md").write_text("# Template")
    found, skipped = documents.read_documents(folder)
    assert [file for file, _ in found] == ["shop.md", "incidents/one.markdown"] and skipped == []


def test_a_link_out_of_the_folder_is_never_read(folder, tmp_path):
    (tmp_path / "environ").write_text("ANTHROPIC_API_KEY=real")
    (folder / "leak.md").symlink_to(tmp_path / "environ")
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "elsewhere" / "other.md").write_text("# Other")
    (folder / "linked").symlink_to(tmp_path / "elsewhere")
    found, skipped = documents.read_documents(folder)
    assert [file for file, _ in found] == ["shop.md", "incidents/one.markdown"]
    assert skipped == [{"file": "leak.md", "reason": "not a regular file"}]


def test_files_that_cannot_be_used_are_named(folder, monkeypatch):
    monkeypatch.setattr(documents, "MAX_FILE_BYTES", 1000)
    (folder / "big.md").write_text("x" * 1001)
    (folder / "latin.md").write_bytes(b"caf\xe9")
    _, skipped = documents.read_documents(folder)
    assert {entry["file"] for entry in skipped} == {"big.md", "latin.md"}


def test_sections_carry_their_headings_and_code_comments_are_not_headings():
    found = dict(documents.sections(DOCUMENT))
    assert list(found) == ["", "Shop > Checkout > Email", "Shop > Cart"]
    assert "# not a heading" in found["Shop > Checkout > Email"]


@pytest.mark.parametrize("secret, text", [
    ("hunter22", "DB_PASSWORD=hunter22"),
    ("hunter22", 'password: "hunter22"'),
    ("hunter22", "| **password** | `hunter22` |"),
    ("hunter22", "postgres://shop:hunter22@db:5432/shop"),
    ("AKIAABCDEFGHIJKLMNOP", "use AKIAABCDEFGHIJKLMNOP for the bucket"),
    ("ghp_abcdefghijklmnopqrstuvwxyz", "clone with ghp_abcdefghijklmnopqrstuvwxyz"),
    ("abcdefghijklmnop1234", "curl -H 'Authorization: Bearer abcdefghijklmnop1234'"),
    ("MIIEabc", "-----BEGIN RSA PRIVATE KEY-----\nMIIEabc\n-----END RSA PRIVATE KEY-----"),
])
def test_secrets_are_removed(secret, text):
    clean, count = documents.redact(text)
    assert secret not in clean and documents.REDACTED in clean and count >= 1


def test_text_with_no_secret_is_unchanged():
    text = "Rotate the password every month. Tokens expire after an hour, see https://example.com/tokens."
    assert documents.redact(text) == (text, 0)


def test_long_text_is_cut_between_paragraphs_and_nothing_is_lost():
    text = "\n\n".join(f"paragraph {number} " + "word " * 40 for number in range(20)) + "\n\n" + "x" * 4000
    pieces = documents.split(text)
    assert all(0 < len(piece) <= documents.CHUNK_CHARS for piece in pieces)
    assert "".join("".join(pieces).split()) == "".join(text.split())


def test_a_chunk_says_where_it_came_from():
    chunks = documents.document_chunks([("shop.md", DOCUMENT)])
    assert [chunk["content"].split("\n", 1)[0] for chunk in chunks] == [
        "shop.md:", 'shop.md, section "Shop > Checkout > Email":', 'shop.md, section "Shop > Cart":']
    assert chunks[1]["file"] == "shop.md" and chunks[1]["section"] == "Shop > Checkout > Email"


class Connection:
    """Only what refresh itself asks of a connection."""

    def __init__(self):
        self.rolled_back = False

    def rollback(self):
        self.rolled_back = True


@pytest.fixture
def steps(monkeypatch):
    finished = []
    monkeypatch.setattr(documents.db, "start_step", lambda *args, **kwargs: (1, 1))
    monkeypatch.setattr(documents.db, "finish_step", lambda conn, step_id, output: finished.append(output))
    monkeypatch.setattr(documents, "stored_files", lambda conn, namespace: ["stored.md"])
    return finished


def test_documents_that_could_not_be_cloned_do_not_stop_the_run(steps, tmp_path, capsys):
    conn = Connection()
    docs = {"folder": str(tmp_path / "missing"), "commit": None}
    assert documents.refresh(conn, 1, "shop", docs) == ["stored.md"]
    assert "does not exist" in steps[0]["error"] and conn.rolled_back
    assert "not refreshed" in capsys.readouterr().err


def test_a_folder_with_no_documents_keeps_the_stored_ones(steps, tmp_path, monkeypatch):
    monkeypatch.setattr(documents, "store", lambda *args: pytest.fail("the stored documents were replaced"))
    documents.refresh(Connection(), 1, "shop", {"folder": str(tmp_path), "commit": None})
    assert "no Markdown text" in steps[0]["error"]


def test_a_refresh_stores_clean_text_and_records_what_it_did(steps, folder, monkeypatch):
    (folder / "shop.md").write_text("# Shop\npassword: hunter22")
    stored = []
    monkeypatch.setattr(documents, "store", lambda conn, namespace, chunks: stored.extend(chunks) or (2, 1))
    documents.refresh(Connection(), 1, "shop", {"folder": str(folder), "commit": "abc"})
    assert steps == [{"files": 2, "chunks": 2, "added": 2, "removed": 1, "secrets_redacted": 1, "skipped": []}]
    assert "hunter22" not in "".join(chunk["content"] for chunk in stored)


def test_the_source_comes_from_the_environment(monkeypatch, tmp_path):
    monkeypatch.delenv("DOCS_DIR", raising=False)
    assert documents.source() is None
    (tmp_path / "commit").write_text("abc123\n")
    monkeypatch.setenv("DOCS_DIR", "/docs/repo")
    monkeypatch.setenv("DOCS_COMMIT_FILE", str(tmp_path / "commit"))
    assert documents.source() == {"folder": "/docs/repo", "commit": "abc123"}
    monkeypatch.setenv("DOCS_COMMIT_FILE", str(tmp_path / "missing"))
    assert documents.source()["commit"] is None


def test_the_model_hears_of_documents_only_when_there_are_some():
    assert loop.format_documents([]) == ""
    assert "- shop.md" in loop.format_documents(["shop.md"])
    assert "and 50 more" in loop.format_documents([f"{number}.md" for number in range(150)])
    assert "documents" not in str(knowledge.search_tool(["apps/Deployment/web"]))
    assert "kind doc" in knowledge.search_tool(["apps/Deployment/web"], documents=True)["description"]
