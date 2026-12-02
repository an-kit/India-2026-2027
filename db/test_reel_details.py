"""Tests for db/reel_details.py build() (OpenSpec change reel-details). No database or network.

Run from the project root: python3 -m pytest db/test_reel_details.py -q
"""
import reel_details as rd

URL = "https://www.instagram.com/reel/AAA/"


def place(name, conf="high", city="Mumbai", **kw):
    p = {"name": name, "city": city, "area": "", "type": "food", "dishes_or_things_to_try": "",
         "price": "", "hours": "", "tips": "", "confidence": conf}
    p.update(kw)
    return p


def export(*places, corrections=(), known=()):
    return {"posts": [{"url": URL, "places_known": [{"name": k} for k in known],
                       "enhance": {"places": list(places), "corrections": list(corrections)}}]}


BRIT = {"status": "matched", "google_place_id": "G1", "name": "Britannia & Co.", "type": "food",
        "city": "Mumbai", "country": "IN", "area": "Ballard Estate"}
KYANI = {"status": "matched", "google_place_id": "G2", "name": "Kyani & Co.", "type": "cafe",
         "city": "Mumbai", "country": "IN", "area": None}
GOGA = {"status": "unmatched", "name": "Bademiya"}
SITE = [{k: m[k] for k in ("google_place_id", "name", "type", "city", "country", "area")} for m in (BRIT, KYANI)]


def current(*mentions):
    return {"AAA": {"url": URL, "mentions": [dict(m) for m in mentions]}}


def test_details_attach_to_the_existing_mention_and_keep_the_others():
    d, draft, _, _, c = rd.build(export(place("Britannia and Co", dishes_or_things_to_try="Berry pulao",
                                              tips="Closed Sundays")), current(BRIT, KYANI, GOGA), SITE)
    ms = d["posts"][0]["mentions"]
    assert len(ms) == 3
    assert ms[0]["try_this"] == "Berry pulao" and ms[0]["tips"] == "Closed Sundays"
    assert "try_this" not in ms[1]
    assert draft["posts"] == [] and c["details"] == 1


def test_low_confidence_is_dropped():
    d, draft, _, sheet, c = rd.build(export(place("Britannia", conf="low", dishes_or_things_to_try="Pulao"),
                                            place("Some new cafe", conf="low")), current(BRIT), SITE)
    assert d["posts"] == [] and draft["posts"] == [] and c["low"] == 2
    assert any("DROP low confidence" in line for line in sheet)


def test_unnamed_places_are_dropped():
    _, draft, _, _, c = rd.build(export(place("Unnamed vada pav stall"), place("Cafe (ASR: 'Toplar')"),
                                        place("")), current(BRIT), SITE)
    assert draft["posts"] == [] and c["unnamed"] == 3


def test_places_outside_the_trip_are_dropped():
    _, draft, _, _, c = rd.build(export(place("Lucky Dhaba", city="Needles, CA")), current(BRIT), SITE)
    assert draft["posts"] == [] and c["other_city"] == 1


def test_new_place_becomes_a_draft_with_all_current_mentions():
    _, draft, _, _, c = rd.build(export(place("Bademiya", dishes_or_things_to_try="Seekh kebab roll"),
                                        place("Cannon Pav Bhaji", conf="medium")), current(BRIT, KYANI, GOGA), SITE)
    ms = draft["posts"][0]["mentions"]
    names = [m["name"] for m in ms]
    assert names == ["Britannia & Co.", "Kyani & Co.", "Bademiya", "Cannon Pav Bhaji"]
    assert ms[2]["status"] == "draft" and ms[2]["try_this"] == "Seekh kebab roll"
    assert c["new"] == 2 and c["new_mentions"] == 2


def test_a_place_on_the_site_is_linked_not_drafted():
    d, draft, _, _, c = rd.build(export(place("Kyani and Co", dishes_or_things_to_try="Bun maska")),
                                 current(BRIT), SITE)
    assert draft["posts"] == [] and c["linked"] == 1
    ms = d["posts"][0]["mentions"]
    assert [m["google_place_id"] for m in ms] == ["G1", "G2"] and ms[1]["try_this"] == "Bun maska"


def test_corrections_are_listed_in_the_sheet():
    _, _, _, sheet, _ = rd.build(export(place("Rawat Mishthan Bhandar", city="Jaipur"),
                                        corrections=["Transcript 'Robert hotel' is a mishearing of 'Rawat'"]),
                                 current(BRIT), SITE)
    assert any(line.startswith("- CORRECTION") and "Robert hotel" in line for line in sheet)
    assert any("NEW Jaipur" in line and "see correction" in line for line in sheet)


def test_area_from_reel_only_for_places_without_one():
    _, _, areas, _, _ = rd.build(export(place("Kyani & Co.", area="Dhobi Talao"), place("Britannia", area="Fort")),
                                 current(BRIT, KYANI), SITE)
    assert areas["Mumbai"]["areas"] == [{"place": "Kyani & Co.", "google_place_id": "G2", "area": "Dhobi Talao",
                                         "source": "reel", "note": "reel AAA"}]


def test_long_details_are_shortened_to_the_limits():
    d, _, _, _, _ = rd.build(export(place("Britannia", tips="x " * 200, price="Rs 100 " * 20)),
                             current(BRIT), SITE)
    m = d["posts"][0]["mentions"][0]
    assert len(m["tips"]) <= 200 and m["tips"].endswith("…") and len(m["price"]) <= 60


def test_captions_and_notes_are_never_written():
    e = export(place("Britannia", dishes_or_things_to_try="Pulao"))
    e["posts"][0]["caption"] = "SECRET CAPTION"
    e["posts"][0]["enhance"]["notes"] = "SECRET NOTE"
    d, draft, areas, sheet, _ = rd.build(e, current(BRIT), SITE)
    blob = str(d) + str(draft) + str(areas) + "\n".join(sheet)
    assert "SECRET" not in blob


def test_not_a_place_and_vague_names_are_dropped():
    _, draft, _, _, c = rd.build(export(place("Juhu Beach stalls"), place("Mithibai College area"),
                                        place("Jaipur - UNESCO World Heritage City", city="Jaipur"), place("MM"),
                                        place("Dhaba (Samrat Palace or similar)", city="Jaipur")), current(BRIT), SITE)
    assert draft["posts"] == [] and c["unnamed"] == 5


def test_annotations_are_removed_and_repeats_share_one_name():
    e = {"posts": [
        {"url": URL, "enhance": {"places": [place("Raghuvir Dosa (referred to as 'Raghu Dosa')")]}},
        {"url": "https://www.instagram.com/reel/BBB/", "enhance": {"places": [place("Raghuvir Dosa Center", area="CSMT")]}}]}
    cur = {**current(BRIT), "BBB": {"url": "https://www.instagram.com/reel/BBB/", "mentions": []}}
    _, draft, _, _, c = rd.build(e, cur, SITE)
    names = [m["name"] for p in draft["posts"] for m in p["mentions"] if m["status"] == "draft"]
    assert names == ["Raghuvir Dosa", "Raghuvir Dosa"] and c["new"] == 1 and c["new_mentions"] == 2


def test_junk_details_are_dropped():
    d, _, _, _, _ = rd.build(export(place("Britannia", tips="Franchise enquiry 9099448866", hours="Day 2 morning",
                                          dishes_or_things_to_try="Berry pulao")), current(BRIT), SITE)
    m = d["posts"][0]["mentions"][0]
    assert m["try_this"] == "Berry pulao" and "tips" not in m and "hours" not in m


def test_a_short_generic_name_does_not_link_to_a_longer_one():
    assert not rd.same_name("Dhaba", "Khandelwal Dhaba")
    assert rd.same_name("Kyani & Co.", "Kyani and Co")
