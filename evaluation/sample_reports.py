"""Offline checks of Chrome's native PDF outline, links, counters and synthetic labels."""
import json
from pathlib import Path
import sys


SAMPLES = {
    "en": "01_English_Report.pdf",
    "hi": "02_Hindi_Report.pdf",
    "hinglish": "03_Hinglish_Report.pdf",
    "incomplete": "04_Incomplete_Information.pdf",
    "alternative": "05_Alternative_Documents.pdf",
    "exemption": "06_Document_Exemption.pdf",
    "missing": "07_Missing_Documents.pdf",
    "review": "08_Human_Review.pdf",
    "long": "09_Long_Report.pdf",
}


def verify(folder):
    import pymupdf

    if not __debug__:
        raise RuntimeError("Run verification without Python optimization")
    root = Path(__file__).resolve().parent
    assert {p.name for p in folder.glob("*.pdf")} == set(SAMPLES.values())
    for key, filename in SAMPLES.items():
        fixture = "en" if key == "long" else key
        case = json.loads((root / "step17_examples" / (fixture + ".json")).read_text(encoding="utf-8"))
        with pymupdf.open(folder / filename) as doc:
            assert case["metadata"]["fictional"]
            assert len(doc) == (4 if key == "long" else 3), (filename, len(doc))
            toc = doc.get_toc()
            assert {row[2] for row in toc} == set(range(1, len(doc) + 1)), (filename, toc)
            refs = {s["reference"] for s in case["evidence"]}
            destinations = {"overview": 0, "checklist": 1, "steps": 1, "sources": 2}
            if key == "long":
                destinations["index"] = 3
            targets = set()
            for source in case["evidence"]:
                assert source["section_id"] in doc[2].get_text()
                assert any("[" + source["reference"] + "]" in title and n == 3 for _, title, n in toc)

            for page in doc:
                text = page.get_text()
                assert "DEMONSTRATION ONLY" in text and case["metadata"]["case_reference"] in text
                assert ("जनसाथी" if key == "hi" else "JanSathi AI") in text
                assert f"{page.number + 1} / {len(doc)}" in text, (filename, text[-200:])
                assert abs(page.rect.width - 595) < 2 and abs(page.rect.height - 842) < 2
                assert len(text) > 350 and "�" not in text and "127.0.0.1" not in text
                assert all(35 < b[0] and b[2] < 560 for b in page.get_text("blocks"))
                links = page.get_links()
                assert set(destinations) <= {link.get("nameddest") for link in links}
                for link in links:
                    assert "uri" not in link and 0 <= link["page"] < len(doc), (filename, link)
                    target = link.get("nameddest")
                    assert target in refs or target in destinations
                    assert link["page"] == (2 if target in refs else destinations[target])
                    targets.add(target)
            assert refs <= targets, (filename, targets)
            print(filename, len(doc), "pages,", len(toc), "bookmarks,", len(refs), "sources")


if __name__ == "__main__":
    verify(Path(sys.argv[1]) if sys.argv[1:] else Path("artifacts/sample_reports"))
