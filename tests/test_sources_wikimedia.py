from specint.records import License, SourceQuery
from specint.sources.wikimedia import WikimediaCommonsSource


def test_wikimedia_parse_filters_non_video_and_classifies_license(load_json):
    raw = load_json("wikimedia/search_pasta.json")
    src = WikimediaCommonsSource()
    records = src.parse(raw, SourceQuery(terms=["pasta"], max_results=10))
    assert {r.source for r in records} == {"wikimedia"}
    titles = {r.title for r in records}
    assert "Cooking pasta carbonara" in titles
    assert "Knife skills demo" in titles
    # The image must be filtered out and the raw `File:` prefix stripped.
    assert "File:Some_image.jpg" not in titles
    assert not any(t.startswith("File:") for t in titles)

    by_title = {r.title: r for r in records}
    pasta = by_title["Cooking pasta carbonara"]
    assert pasta.license is License.CC_BY_SA
    assert pasta.duration_s == 312.4
    assert pasta.height == 1080
    assert pasta.media_url is not None  # license is redistributable
    assert pasta.author == "Jane Cook"

    knife = by_title["Knife skills demo"]
    assert knife.license is License.CC0
    assert knife.media_url is not None


def test_wikimedia_parse_handles_empty():
    src = WikimediaCommonsSource()
    assert src.parse({}, SourceQuery(terms=["x"])) == []
    assert src.parse({"query": {"pages": {}}}, SourceQuery(terms=["x"])) == []
