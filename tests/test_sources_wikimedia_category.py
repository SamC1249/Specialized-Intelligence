from specint.records import License, SourceQuery
from specint.sources.wikimedia_category import WikimediaCategorySource


def test_wikimedia_category_parse_classifies_and_rewrites_slug(load_json):
    raw = load_json("wikimedia_category/category_videos_of_cooking.json")
    src = WikimediaCategorySource()
    records = src.parse(raw, SourceQuery(terms=["cooking"], max_results=10))

    assert {r.source for r in records} == {"wikimedia_category"}
    assert all(r.id.startswith("wikimedia_category:") for r in records)

    by_title = {r.title: r for r in records}
    assert "File:Saute onions tutorial.webm" in by_title
    assert by_title["File:Saute onions tutorial.webm"].license is License.CC_BY
    assert by_title["File:Deglaze a pan demo.webm"].license is License.CC0


def test_wikimedia_category_parse_empty():
    src = WikimediaCategorySource()
    assert src.parse({}, SourceQuery(terms=["x"])) == []
