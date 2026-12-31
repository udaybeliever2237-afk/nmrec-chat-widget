"""Small offline check that the built-in knowledge index is searchable."""
from db import database_stats, init_db, search_knowledge


def main() -> None:
    init_db()
    stats = database_stats()
    assert stats["pages"] >= 4, f"Expected the seed pages; got {stats}"
    checks = {
        "What is the college address?": "NMREC Contact Us",
        "What is B.Tech counselling code?": "NMREC Official Website and Overview",
        "Where can I find fees details?": "NMREC Academics",
        "Which departments are listed?": "NMREC Official Website and Overview",
    }
    for question, expected_title in checks.items():
        results = search_knowledge(question)
        assert results, f"No result for: {question}"
        assert any(expected_title == result["title"] for result in results), (
            f"Expected {expected_title!r} for {question!r}; got {[r['title'] for r in results]}"
        )
        print(f"PASS: {question} -> {results[0]['title']}")
    print(f"Knowledge base: {stats['pages']} pages, {stats['chunks']} chunks")


if __name__ == "__main__":
    main()
