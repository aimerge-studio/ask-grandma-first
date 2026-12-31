"""python3 -m unittest discover -s tests   (no internet, no packages, a few seconds)"""
import contextlib
import copy
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import family  # noqa: E402
import listen  # noqa: E402
import strips  # noqa: E402

JPEG = b"\xff\xd8" + b"\xff\xe0\x00\x10JFIF\0\1\1\0\0\1\0\1\0\0" + b"\xff\xda\x00\x02 no real picture \xff\xd9"
BASE = {
    "title": "Test family", "start": "me", "living_ok": ["me", "gran"], "can_ask": ["gran"],
    "people": {"me": {"name": "Tina Test", "born": "2000"}, "dad": {"name": "Udo Test", "born": "1970"}, "mum": {"name": "Vera Probe", "born": "1972"},
               "gran": {"name": "Aldona Old", "born": "1938"}, "grandpa": {"name": "Willi Test", "born": "1940", "died": "1999"},
               "great": {"name": "Bronius Old", "born": "1915", "died": "1990"}, "wmother": {"name": "Xenia Farm", "born": "1912", "died": "1980"},
               "other": {"name": "Zita Probe", "born": "1944", "died": "2001"}},
    "links": [{"child": "me", "parent": "dad", "role": "father", "sure": "known", "source": "own"},
              {"child": "me", "parent": "mum", "role": "mother", "sure": "known", "source": "own"},
              {"child": "dad", "parent": "gran", "role": "mother", "sure": "known", "source": "own"},
              {"child": "dad", "parent": "grandpa", "role": "father", "sure": "known", "source": "own"},
              {"child": "mum", "parent": "other", "role": "mother", "sure": "known", "source": "own"},
              {"child": "grandpa", "parent": "wmother", "role": "mother", "sure": "record", "source": "birth", "says": "son of Xenia"},
              {"child": "gran", "parent": "great", "role": "father", "sure": "told", "source": "c1#1"}],
    "sources": {"birth": {"kind": "record", "title": "Birth entry", "where": "Invented archive, book 1, page 2", "seen": "2026-12-01"}},
    "calls": {"c1": {"with": "gran", "date": "2026-12-12", "folder": "calls/one"}},
}
for _p in BASE["people"].values():
    _p["years_from"] = ["own"]
TRANSCRIPT = [{"start": 0, "end": 5, "text": "May I record this?"}, {"start": 60, "end": 66, "text": "My father was Bronius. He was a carpenter."}]
CLAIMS = [{"n": 1, "at": "01:01", "says": "My father was Bronius", "means": "Bronius is the father of Aldona", "answer": "right"},
          {"n": 2, "at": "01:03", "says": "He was a carpenter", "means": "Bronius was a carpenter", "answer": "waiting"}]


class Kit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = family.new(Path(self.tmp.name) / "Our family")
        (self.folder / "calls/one").mkdir()
        self.put("calls/one/first.json", TRANSCRIPT)
        self.put("calls/one/compared.md", [])
        self.put("calls/one/claims.json", CLAIMS)
        self.data = {**json.loads((self.folder / "family.json").read_text()), **copy.deepcopy(BASE)}

    def put(self, name, value):
        (self.folder / name).write_text(json.dumps(value), encoding="utf-8")

    def family(self):
        self.put("family.json", self.data)
        return family.Family(self.folder)

    def wrong(self, text):
        found = family.check(self.family())[0]
        self.assertTrue(any(text in line for line in found), f"expected “{text}” in {found}")

    def link(self, child, role="father"):
        return next(l for l in self.data["links"] if l["child"] == child and l["role"] == role)

    def test_good_family_has_no_errors(self):
        self.assertEqual(family.check(self.family()), ([], []))

    # --- the mistakes this kit exists to prevent ---
    def test_a_count_from_somebodys_tree(self):
        self.data["people"]["count"] = {"name": "Count Old", "born": "1650", "years_from": ["cousin"]}
        self.data["sources"]["cousin"] = {"kind": "tree", "title": "A cousin's tree"}
        self.data["links"].append({"child": "great", "parent": "count", "role": "father", "sure": "told", "source": "cousin"})
        self.wrong("only a hint")
        self.wrong("does not fit, 265 years")

    def test_fixed_only_puts_heard_words_right(self):
        self.put("calls/one/claims.json", [{**CLAIMS[0], "fixed": "My father was Bronis"}])
        self.assertEqual(family.check(self.family())[0], [])
        self.assertIn("My father was Bronis (heard as “My father was Bronius”)", self.page())
        self.put("calls/one/claims.json", [{**CLAIMS[0], "fixed": "He owned three farms and a mill near the river"}])
        self.assertTrue(any("needs its own source" in line for line in family.check(self.family())[1]))
        self.put("calls/one/first.json", [{"start": 60, "end": 66, "text": "He was born in 1919 in the village."}])
        self.put("calls/one/claims.json", [{**CLAIMS[0], "says": "He was born in 1919 in the village.", "fixed": "He was born in 1899 in the village."}])
        self.wrong("not change a number")

    def test_family_never_inside_a_code_folder(self):
        (Path(self.tmp.name) / ".git").mkdir()
        self.wrong("inside a code folder")
        with self.assertRaises(family.Problem):
            family.new(Path(self.tmp.name) / "Second")

    def test_words_nobody_said(self):
        self.put("calls/one/claims.json", [{**CLAIMS[0], "says": "My father was Bronius from Riga"}])
        self.wrong("are in no transcript")

    def test_words_at_another_minute(self):
        self.put("calls/one/claims.json", [{**CLAIMS[0], "at": "25:00"}])
        self.wrong("are in no transcript")

    def test_unconfirmed_line_cannot_be_used(self):
        self.data["facts"] = [{"person": "great", "text": "A carpenter.", "source": "c1#2"}]
        self.wrong("not confirmed yet")

    def test_same_surname_is_not_kinship(self):
        self.link("gran").update(sure="likely", fits=["place"], against="nothing found")
        self.wrong("same surname is not proof")

    def test_question_about_the_other_side(self):
        for about in ("other", "wmother"):  # the other grandmother, and the husband's mother
            self.data["questions"] = [{"text": "Who was she?", "about": about, "ask": "gran"}]
            self.wrong("side of the family")
        for about in ("great", "grandpa", "gran", "dad"):
            self.data["questions"] = [{"text": "Who was he?", "about": about, "ask": "gran"}]
            self.assertEqual(family.check(self.family())[0], [])

    def test_years_without_source(self):
        del self.data["people"]["great"]["years_from"]
        self.wrong("The years of Bronius Old: it does not say where this comes from")

    def test_fact_without_source(self):
        self.data["facts"] = [{"person": "great", "text": "Born in Riga."}]
        self.wrong("does not say where this comes from")

    def test_record_needs_its_words(self):
        self.link("grandpa", "mother")["says"] = ""
        self.wrong("write down the words in the record")

    def test_own_knowledge_ends_with_grandparents(self):
        self.link("gran").update(sure="known", source="own")
        self.wrong("only for your own parents, grandparents and children")

    def test_impossible_dates(self):
        self.data["people"]["great"]["born"] = "1933"
        self.wrong("does not fit, only 5 years")

    def test_dates_that_cannot_be(self):
        great = self.data["people"]["great"]
        for born in ("31 February 1915", "31.04.1915", "1915-13-01", "31 апреля 1915"):
            great["born"] = born
            self.wrong("there is no such day")
        for born in ("29 February 1900", "3/4/1915", "4/30/1915", "about 31 February 1915"):  # the old calendar; day or month first
            great["born"] = born
            self.assertEqual(family.check(self.family())[0], [], born)
        great.update(born="12 May 1915", died="3 February 1915")
        self.wrong("died before being born")
        great.update(born="1915", died="1 May 2098")
        self.wrong("lies in the future")
        great["died"] = "1990"
        self.data["people"]["dad"]["born"] = "12 May 1970"
        self.data["people"]["gran"]["died"] = "3 February 1970"
        self.wrong("before the child was born")

    def test_thirteen_days_between_the_two_calendars_only_warn(self):
        for child, mother, wrong in (("10 February 1912", "30 January 1912", False), ("10 January 1912", "31 December 1911", False),
                                     ("14 February 1912", "30 January 1912", True), ("10 February 1950", "30 January 1950", True)):
            self.data["people"]["grandpa"]["born"], self.data["people"]["grandpa"]["died"] = child, "1999"
            self.data["people"]["wmother"].update(born="1880", died=mother)
            bad, look = family.check(self.family())
            self.assertEqual(any("before the child was born" in line for line in bad), wrong, child)
            self.assertEqual(any("old calendar" in line for line in look), not wrong, child)
        self.data["people"]["other"].update(born="10 February 1912", died="30 January 1912")  # a baby, two calendars
        self.assertFalse(any("died before being born" in line for line in family.check(self.family())[0]))

    def test_the_same_person_twice(self):
        self.data["people"]["again"] = {"name": "Bronius Óld", "born": "1916", "years_from": ["own"]}
        self.assertTrue(any("One person or two?" in line for line in family.check(self.family())[1]))
        self.data["people"]["again"]["born"] = "1950"  # a grandson with the same name
        self.assertFalse(any("One person or two?" in line for line in family.check(self.family())[1]))

    def test_circle(self):
        self.data["links"].append({"child": "great", "parent": "me", "role": "father", "sure": "told", "source": "c1#1"})
        self.wrong("their own ancestor")
        next(family.next_steps(self.family()))  # must end

    def test_picture_of_another_village(self):
        (self.folder / "pictures/p.jpg").write_bytes(JPEG)
        self.data["places"] = [{"name": "Millbrook", "lat": 55.0, "lon": 25.0, "source": "own", "picture": {"file": "pictures/p.jpg", "lat": 55.2, "lon": 25.0}}]
        self.wrong("shows another place")
        del self.data["places"][0]["picture"]["lat"]
        self.wrong("where the picture was taken")

    def test_face_is_not_enough(self):
        (self.folder / "pictures/p.jpg").write_bytes(JPEG)
        self.data["pictures"] = [{"file": "pictures/p.jpg", "people": ["great"]}]
        self.wrong("A face is never enough")
        self.data["pictures"][0]["said_by"] = "claude"
        self.wrong("A face is never enough")
        self.data["pictures"][0]["said_by"] = "gran"
        self.assertEqual(family.check(self.family())[0], [])

    def order(self, **more):
        return {"archive": "Invented archive", "link": "https://example.org", "checked": "2026-12-29", "limit": 2, "status": "draft",
                "files": [{"ref": "1/2/3", "what": "births", "person": "gran", "read_at": "https://example.org/3"}], **more}

    def test_order_is_fixed_once_sent(self):
        self.data["orders"] = {"o1": self.order()}
        self.family()
        self.assertEqual(family.main(["sent", str(self.folder), "o1"]), 0)
        self.data = json.loads((self.folder / "family.json").read_text())
        self.assertEqual(family.check(self.family())[0], [])
        self.data["orders"]["o1"]["files"].append({"ref": "1/2/4", "read_at": "x"})
        self.wrong("was already sent")

    def test_order_limit_and_nothing_from_memory(self):
        self.data["orders"] = {"o1": self.order(files=[{"ref": str(i)} for i in range(3)], checked="")}
        for text in ("takes 2 at a time", "does not say where its number was read", "the day it was read"):
            self.wrong(text)

    # --- the page ---
    def page(self, share=False):
        return family.write_page(self.family(), share).read_text(encoding="utf-8")

    def test_page_hides_the_living_unless_they_agreed(self):
        text = self.page()
        self.assertIn("Aldona Old", text)          # agreed
        self.assertNotIn("Udo Test", text)       # did not
        self.assertIn("Bronius Old", text)
        self.assertTrue(list((self.folder / "backup").glob("family *.json")))

    def test_shared_page_has_no_living_person(self):
        self.data["questions"] = [{"text": "Ask Aldona about the house", "about": "great", "ask": "gran"}]
        for old, new in (("me", "tina"), ("dad", "udo"), ("gran", "aldona")):  # ids are often first names
            self.data = json.loads(json.dumps(self.data).replace(f'"{old}"', f'"{new}"'))
        text = self.page(share=True)
        for name in ("tina", "udo", "vera", "aldona"):
            self.assertNotIn(name, text.casefold())
        self.assertIn("Bronius Old", text)

    def test_shared_page_stops_at_a_title_or_a_full_name(self):
        self.data["title"] = "Tina's family"
        with self.assertRaises(family.Problem):
            self.page(share=True)
        self.data["title"] = "Test family"
        self.data["people"]["dad"]["name"] = "Bronius Test"  # an ancestor is called Bronius too
        self.data["facts"] = [{"person": "great", "text": "Bronius was a carpenter.", "source": "own"}]
        self.page(share=True)
        self.data["facts"] = [{"person": "great", "text": "He looked like Bronius Test.", "source": "own"}]
        with self.assertRaises(family.Problem):
            self.page(share=True)

    def test_shared_page_stops_when_a_text_names_the_living(self):
        self.data["facts"] = [{"person": "great", "text": "He taught Aldonas brother to plane.", "source": "own"}]
        with self.assertRaises(family.Problem):
            self.page(share=True)

    def test_shared_page_lists_every_name_at_once(self):
        self.data["facts"] = [{"person": "great", "text": "Tina remembers him.", "source": "own"}, {"person": "great", "text": "He carried Aldona.", "source": "own"}]
        with self.assertRaises(family.Problem) as e:
            self.page(share=True)
        self.assertEqual(len(str(e.exception).splitlines()), 2)

    def test_a_long_date_does_not_shrink_the_name(self):
        self.data["people"]["great"].update(born="29 March 1915", died="about 1990")
        card = family.model(self.family())["people"]["great"]
        self.assertEqual((card["years"], card["brief"]), ("b. 29 March 1915, d. about 1990", "b. 1915, d. about 1990"))

    def test_page_cannot_be_broken_by_text(self):
        self.data["facts"] = [{"person": "great", "text": "</script><script>alert(1)</script>", "source": "own"}]
        text = self.page()
        self.assertEqual(text.count("</script>"), 2)
        data = re.search(r'type="application/json">(.*?)</script>', text, re.S).group(1)
        self.assertIn("alert(1)", next(p["facts"][0]["text"] for p in json.loads(data)["people"].values() if p["name"] == "Bronius Old"))

    def test_weak_step_makes_everybody_behind_it_pale(self):
        self.data["people"]["old"] = {"name": "Ignas Old", "born": "1885", "died": "1940", "years_from": ["own"]}
        self.data["links"].append({"child": "great", "parent": "old", "role": "father", "sure": "record", "source": "birth", "says": "son of Ignas"})
        m = family.model(self.family())
        card = m["people"]["old"]
        self.assertIn(next(int(n) for n, p in m["tree"].items() if p == "old"), m["pale"])
        self.assertEqual(card["weakest"], "Bronius Old → Aldona Old")

    def test_unknown_birth_is_judged_by_the_children(self):
        self.data["people"]["old"] = {"name": "Ignas Old"}
        self.data["links"].append({"child": "great", "parent": "old", "role": "father", "sure": "told", "source": "c1#1"})
        self.assertFalse(self.family().living("old"))
        self.data["people"]["lost"] = {"name": "Nobody Knows"}
        self.assertTrue(self.family().living("lost"))

    # --- found by the review: each of these once went wrong ---
    def refused(self, text):
        with self.assertRaises(family.Problem) as e:
            self.family()
        self.assertIn(text, str(e.exception))

    def kinds(self, text, living):
        self.data["people"]["gran"]["name"] = living
        fam = self.family()
        return {kind for kind, _, whom, _ in family.Names(fam, fam.hidden(True)).look(text) if whom == living}

    def leaks(self, text, living):
        return "stop" in self.kinds(text, living)

    def test_born_after_a_year_may_be_alive(self):
        for born, alive in (("after 1900", True), ("после 1900", True), ("1900 or later", True), ("about 1900", False), ("before 1900", False)):
            self.data["people"]["other"] = {"name": "Zita Probe", "born": born, "years_from": ["own"]}
            self.data["links"] = [l for l in self.data["links"] if l["parent"] != "other"]
            self.assertEqual(self.family().living("other"), alive, born)

    def test_no_year_is_no_death(self):
        for died in ("unknown", "?", "still alive", "тірі 2020", "тирүү 2020", "здравствует в 2020"):
            self.data["people"]["gran"]["died"] = died
            self.assertTrue(self.family().living("gran"))
            self.assertTrue(any("still counts as living" in line for line in family.check(self.family())[1]))
            self.assertNotIn("Aldona", self.page(share=True))
        self.data["people"]["gran"]["living"] = False
        self.assertFalse(self.family().living("gran"))

    def test_wrong_form_is_said_in_words(self):
        good = copy.deepcopy(self.data)
        for change, text in ((lambda d: d["people"]["gran"].update(living=None), "true or false"), (lambda d: d["people"]["gran"].update(share="false"), "true or false"),
                             (lambda d: d["people"]["gran"].pop("name"), "“name” is missing"), (lambda d: d["people"]["gran"].update(born=1945), "text in quotes"),
                             (lambda d: d["links"][0].pop("parent"), "“parent” is missing"), (lambda d: d.update(facts=[{"person": "gran"}]), "“text” is missing"),
                             (lambda d: d.update(stories=[{"text": "x"}]), "“title” is missing"), (lambda d: d["links"][0].update(source=["own"]), "text in quotes"),
                             (lambda d: d.update(orders={"o": self.order(limit="10")}), "whole number"),
                             (lambda d: d["labels"].update(fit_words="place"), "group of fields"), (lambda d: d["labels"].update(visit_steps="Ask first"), "must be a list")):
            self.data = copy.deepcopy(good)
            change(self.data)
            self.refused(text)
        self.data = good
        self.data["people"]["great"]["shared"] = False
        self.assertTrue(any("Is it misspelt?" in line for line in family.check(self.family())[1]))
        (self.folder / "family.json").write_bytes('{"title": "Žemaitis"}'.encode("cp1257"))
        with self.assertRaises(family.Problem) as e:
            family.Family(self.folder)
        self.assertIn("UTF-8", str(e.exception))

    def test_unknown_ids_are_found(self):
        for field in ("can_ask", "living_ok"):
            self.data[field].append("grandma")
            self.wrong(f"{field}: 'grandma' is not in the file")
            self.data[field].pop()
        self.data["searches"] = [{"person": "nobody", "result": "found"}]
        self.wrong("'nobody' is not in the file")
        self.data["orders"] = {"o": self.order(status="Sent")}
        self.wrong("the status must be")

    def test_names_of_the_living_in_every_form(self):
        for living in ("Aldóna Salna", "Grandma Aldona Salna", "Anna Aldona Salna"):
            self.assertTrue(self.leaks("He built the house for Aldona, born 1948.", living), living)
        self.data["people"]["great"]["name"] = "Karl Lorenz"
        self.assertTrue(self.leaks("He looked like Karl Falk.", "Karl Otto Falk"))
        self.assertFalse(self.leaks("Karl was a baker.", "Karl Otto Falk"))   # the ancestor
        self.assertTrue(self.leaks("Čia yra Jono sodyba", "Jonas Kalnas"))
        self.assertEqual(self.kinds("Jono sodyba", "Jonas Kalnas"), {"maybe"})  # the first word of a sentence: only to be read
        self.assertFalse(self.leaks("The town of Jonava", "Jonas Kalnas"))
        self.assertFalse(self.leaks("One will be enough, she said. It may rain.", "Will May"))
        self.assertTrue(self.leaks("רותי באה", "רותי כהן"))

    def test_shared_page_searches_every_text(self):
        (self.folder / "pictures/p.jpg").write_bytes(JPEG)
        good = copy.deepcopy(self.data)
        for change in (lambda d: d.update(places=[{"name": "Millbrook", "source": "own", "lat": 55.0, "lon": 25.0, "picture": {"file": "pictures/p.jpg", "lat": 55.0, "lon": 25.0, "credit": "Photo: Aldona Old"}}]),
                       lambda d: d["people"]["great"].update(name="Bronius Old (father of Aldona)"), lambda d: d["people"]["great"].update(born="1915, like Aldonas aunt"),
                       lambda d: d["calls"]["c1"].update(date="Aldona's birthday"), lambda d: d["labels"].update(tree="Aldona's tree")):
            self.data = copy.deepcopy(good)
            change(self.data)
            with self.assertRaises(family.Problem):
                self.page(share=True)

    def test_home_and_story_of_the_living_stay_out(self):
        self.data["places"] = [{"name": "Dock Street 5", "text": "Grandmother has lived here alone since 1990.", "people": ["gran"], "source": "own"}]
        self.data["stories"] = [{"title": "My first school day", "text": "It rained.", "people": ["gran"], "sources": ["c1#1"]}]
        self.assertIn("Dock Street", self.page())
        text = self.page(share=True)
        self.assertNotIn("Dock Street", text)
        self.assertNotIn("first school day", text)
        self.assertNotIn("My father was Bronius", text)  # her words stay at home

    def test_names_that_belong_to_nobody_are_listed(self):
        self.data["facts"] = [{"person": "great", "text": "The plane went to Vytenis Salna in Riga.", "source": "own"}]
        fam = self.family()
        found = family.names_on(fam, family.without_ids(family.model(fam, True)), True)
        self.assertEqual(found["stop"] + found["maybe"], [])
        self.assertEqual(found["name"], ["Vytenis Salna: “The plane went to Vytenis Salna in Riga.”"])
        self.assertIn("Riga", found["word"])
        self.data["facts"][0]["text"] = "Der Bäcker kam mit seinem Bruder Vytenis aus der Mühle."
        fam = self.family()
        self.assertTrue(family.names_on(fam, family.without_ids(family.model(fam, True)), True)["name"][0].endswith("Vytenis aus der Mühle.”"))

    def test_a_birth_date_the_program_cannot_read_is_found_word_for_word(self):
        for born in ("1938 m. gegužės 19 d.", "19 maja 1938"):
            self.data["people"]["gran"]["born"] = born
            self.data["sources"]["birth"]["title"] = f"Įrašas, {born}"
            with self.assertRaises(family.Problem, msg=born):
                self.page(share=True)
        for born, text in (("1938 m.", "Nuo 1938 m. kaime"), ("9 maja 1938", "19 maja 1938")):  # a year alone, another day
            self.data["people"]["gran"]["born"], self.data["sources"]["birth"]["title"] = born, text
            self.page(share=True)

    def test_after_a_stop_the_old_shared_file_is_named(self):
        self.family()
        runs = ((["page", str(self.folder), "--share"], "Family page to share.html"), (["gedcom", str(self.folder)], "Family tree to share.ged"))
        for args, _ in runs:
            self.assertEqual(family.main(args), 0)
        self.data["facts"] = [{"person": "great", "text": "He carried Aldona.", "source": "own"}]
        for broken in (False, True):
            self.family()
            if broken:
                (self.folder / "family.json").write_text("{", encoding="utf-8")
            for args, name in runs:
                before = (self.folder / name).read_bytes()
                with self.assertRaises(family.Problem) as e:
                    family.main(args)
                self.assertIn(f"DO NOT SEND “{name}”", str(e.exception))
                self.assertEqual((self.folder / name).read_bytes(), before)

    def test_a_living_birth_date_stops_both_shared_files(self):
        self.data["people"]["gran"]["born"] = "19 May 1938"
        for written in ("19 May 1938", "19. May 1938", "19th May 1938", "May 19, 1938", "19 May, 1938", "1938-05-19", "19.05.1938", "19/05/1938", "5/19/1938", "19 мая 1938", "19.05.38", "19/05/38", "1938.05.19", "1938/5/19"):
            self.data["sources"]["birth"]["title"] = f"Birth certificate, {written}"
            for build in (lambda: self.page(share=True), self.ged):
                with self.assertRaises(family.Problem, msg=written):
                    build()
        self.data["sources"]["birth"]["title"] = "Birth certificate, 1938"  # the year alone is no full date
        self.page(share=True)
        self.data["people"]["gran"]["born"] = "3/4/1938"  # March or April: both are stopped
        self.data["sources"]["birth"]["title"] = "Birth certificate, 4 March 1938"
        with self.assertRaises(family.Problem):
            self.ged()

    def the_ivanovs(self):
        """Invented: twelve people with one surname, six living, and only men among the dead."""
        self.data["people"] = {pid: {"name": name, "born": born, **({"died": died} if died else {}), "years_from": ["own"]} for pid, name, born, died in (
            ("me", "Ольга Иванова", "1995", ""), ("bro", "Алексей Иванов", "1998", ""), ("dad", "Сергей Иванов", "1968", ""), ("aunt", "Елена Иванова", "1971", ""),
            ("cousin", "Дмитрий Иванов", "2001", ""), ("gran", "Мария Иванова", "1944", ""), ("grandpa", "Николай Иванов", "1941", "2001"),
            ("uncle", "Виктор Иванов", "1938", "1999"), ("great", "Иван Иванов", "1910", "1975"), ("grig", "Григорий Иванов", "1912", "1980"),
            ("elder", "Пётр Иванов", "1880", "1942"), ("fedor", "Фёдор Иванов", "1908", "1950"))}
        self.data["links"] = [{"child": c, "parent": p, "role": r, "sure": "known" if c in ("me", "bro", "dad") else "told", "source": "own"} for c, p, r in (
            ("me", "dad", "father"), ("bro", "dad", "father"), ("dad", "grandpa", "father"), ("dad", "gran", "mother"), ("aunt", "grandpa", "father"),
            ("cousin", "aunt", "mother"), ("grandpa", "great", "father"), ("uncle", "great", "father"), ("great", "elder", "father"),
            ("fedor", "elder", "father"), ("grig", "elder", "father"))]
        titles = ["Метрика Ивана Иванова", "Свидетельство о смерти Петра Иванова", "Брак Григория Иванова", "Письмо Фёдора Иванова", "Книга семьи Ивановых"]
        self.data["sources"] = {f"s{i}": {"kind": "record", "title": t, "where": "Выдуманный архив, дело 1", "seen": "2026-12-01"} for i, t in enumerate(titles, 1)}
        self.data["facts"] = [{"person": p, "text": t, "source": f"s{i % 5 + 1}"} for i, (p, t) in enumerate((
            ("great", "Ивана Иванова в селе звали мельником."), ("grandpa", "Он был сыном Петра Иванова."), ("fedor", "Фёдора Иванова призвали в 1941 году."),
            ("grig", "Дом Григория Иванова стоял у реки."), ("fedor", "Брат Ивана, Фёдор Иванов, уехал в Томск."), ("great", "Ивану Иванову дали землю."),
            ("elder", "Семья Ивановых держала пчёл."), ("great", "У Иванова была кузница.")))]
        self.data.update(title="Семья Ивановых", calls={}, start="me", living_ok=["me"])
        return titles

    def test_a_family_with_one_surname_is_not_stopped_by_its_ancestors(self):
        titles = self.the_ivanovs()
        with contextlib.redirect_stdout(io.StringIO()) as said:
            page = self.page(share=True)
            self.ged()
        self.assertEqual([t for t in titles if t not in page], [])
        self.assertEqual(said.getvalue().count("Is this "), 4 + 3)  # page and GEDCOM file: a few questions, no stop
        self.assertNotIn("Left out", said.getvalue())
        self.data["facts"].append({"person": "great", "text": "Ольга Иванова нашла это письмо.", "source": "own"})
        with self.assertRaises(family.Problem):  # a living person's full name still stops
            self.page(share=True)

    def test_a_daughter_named_after_her_father_is_asked_about(self):
        for pid, name in (("gran", "Иванова Александра"), ("great", "Иванов Александр"), ("wmother", "Смирнов Александр")):
            self.data["people"][pid]["name"] = name
        fam = self.family()
        for text, kinds in (("Он жил у Александры.", {"maybe"}), ("Приехала Александра.", {"stop"})):
            self.assertEqual({k for k, _, whom, _ in family.Names(fam, fam.hidden(True)).look(text) if whom == "Иванова Александра"}, kinds, text)
        for name in ("Александра", "Валентина", "Евгения"):  # "Александры Ивановой" is also a form of her dead father's full name
            self.data["people"]["gran"]["name"], self.data["people"]["great"]["name"] = f"{name} Иванова", f"{name[:-1] + ('й' if name[-1] == 'я' else '')} Иванов"
            fam = self.family()
            text = f"Он жил у {name[:-1] + ('и' if name[-1] == 'я' else 'ы')} Ивановой в Омске."
            self.assertIn(f"{name} Иванова", {whom for _, _, whom, _ in family.Names(fam, fam.hidden(True)).look(text)}, text)

    def test_an_initial_and_a_surname_are_asked_about(self):
        self.the_ivanovs()
        self.data["people"]["anna"] = {"name": "Анна Иванова", "born": "1912", "died": "1980", "years_from": ["own"]}  # "Иванова" alone is now quiet
        fam = self.family()
        look = lambda text: family.Names(fam, fam.hidden(True)).look(text)
        ask = lambda text: {whom for _, _, whom, _ in look(text) if whom}
        self.assertIn(("maybe", "О. Иванова", "Ольга Иванова", "Иванова живёт в Омске."), look("О. Иванова живёт в Омске."))
        for text in ("О. Иванова живёт в Омске.", "Живёт у О. П. Ивановой.", "Иванова О. живёт в Омске."):
            self.assertIn("Ольга Иванова", ask(text), text)
        self.assertEqual(ask("П. Иванов был мельником."), {"Дмитрий Иванов"})  # the surname alone: no living П.

    def test_a_possible_married_name_is_asked_about(self):
        for text in ("Внучка мастера, теперь Сидорова, живёт в Омске.", "Она по мужу Сидорова.", "She is now Sidorova."):
            self.data["facts"] = [{"person": "great", "text": text, "source": "own"}]
            with contextlib.redirect_stdout(io.StringIO()) as said:
                self.page(share=True)
            self.assertIn("Is this a married name?", said.getvalue().partition("Other words")[0], text)

    def test_a_title_left_out_is_always_named(self):
        self.data["sources"]["birth"]["title"] = "Aldona's birth entry"
        for share in (True, False):
            self.data["living_ok"] = ["me"]
            self.data["sources"]["birth"]["where"] = "Kept by Aldona"
            fam = self.family()
            with contextlib.redirect_stdout(io.StringIO()) as said:
                self.assertNotIn("Aldona's birth entry", family.write_page(fam, share).read_text(encoding="utf-8"))
            self.assertIn("Left out, because it may name somebody hidden:\n- Aldona's birth entry\n- Kept by Aldona", said.getvalue())

    def test_a_surname_written_first_hides_nobody(self):
        fam = self.family()
        self.assertEqual({x[2] for x in family.Names(fam, fam.hidden(True)).look("The Test family moved.")}, {""})  # three carry it: nobody is asked about
        for dead, kinds in (("Смирнова Ольга", {"maybe"}), ("Bronius Old", {"stop"})):
            self.data["people"]["great"]["name"] = dead  # in the father's place too
            for living in ("Иванова Ольга", "Ольга Иванова"):
                self.assertEqual(self.kinds("Он жил у Ольги в Алматы.", living), kinds, living)
        for child, father, asked in (("Иванова Анна", "Иванов Пётр", True), ("Анна Иванова", "Пётр Иванов", False), ("Jonė Petraitytė", "Jonas Petraitis", False),
                                     ("Jonas Petraitis", "Jonas Petraitis", False), ("Петрова Анна", "Петров Иван", True), ("Petraitis Jonas", "Petraitis Antanas", True),
                                     ("Асан кызы Айгүл", "Асан Бакыт уулу", False)):
            self.data["people"]["gran"]["name"], self.data["people"]["great"]["name"] = child, father
            self.assertEqual(any("surname written first" in line for line in family.check(self.family())[1]), asked, child)

    def test_grandchildren_named_after_the_dead(self):
        self.data["people"]["great"]["name"] = "Martin Falk"
        self.assertTrue(self.leaks("His granddaughter Martina, born 1972, lives in Bonn.", "Martina Falk"))
        self.assertFalse(self.kinds("Martin Falk was a baker. Martin baked bread.", "Martina Falk") & {"stop"})
        self.data["people"]["great"]["name"] = "Мирослав Лось"
        self.assertTrue(self.leaks("Его внучка Мирослава живёт в Минске.", "Мирослава Лось"))
        self.data["people"]["great"]["name"] = "Bronius Salna"
        self.data["people"]["grandpa"]["name"] = "Karl Falk"
        self.assertTrue(self.leaks("The house belongs to Bronius Falk.", "Bronius Falk"))
        self.assertTrue(self.leaks("The house belongs to Falk Bronius.", "Bronius Falk"))
        self.assertFalse(self.leaks("Karl Falk, Bronius Salna and a neighbour.", "Bronius Falk"))
        self.assertEqual(self.kinds("Karl lives next door.", "Karl Meyer"), {"maybe"})
        self.assertEqual(self.kinds("Karl Falk was a baker.", "Karl Meyer"), set())

    def test_ordinary_sentences_are_not_stopped(self):
        for text, living in (("A ship's cook who came home every winter.", "John A. Smith"), ("De familie woonde hier.", "Jan de Vries"), ("Von 1912 bis 1920 war er Bäcker.", "Karl von Berg"),
                             ("Very little is known.", "Vera Stein"), ("They had five children.", "Theo Stein"), ("Tada jis išvyko.", "Tadas Stein"), ("Ryte jis kepė duoną.", "Rytis Stein"),
                             ("b. 12 June 1944", "June Stein"), ("He died in May 1950.", "May Stein"), ("12. August 1926", "Augusta Stein"), ("he built it for aldona", "Aldona Stein")):
            self.assertFalse(self.leaks(text, living), text)
        self.assertEqual(self.kinds("he built it for aldona", "Aldona Stein"), {"maybe"})

    def test_changed_names_are_at_least_listed(self):
        self.data["people"]["great"]["name"] = "Zenon Lipa"
        for text, living in (("Onos namas", "Ona Stein"), ("To jest dom Jana", "Jan Stein"), ("Письмо Еве", "Ева Штейн"), ("Dom Pawła", "Paweł Stein"), ("Dom Marka", "Marek Stein"),
                             ("O Małgorzacie", "Małgorzata Stein"), ("Дом Павлу", "Павел Штейн")):
            self.assertTrue(self.kinds(text, living) & {"maybe", "close"}, text)
            self.assertFalse(self.leaks(text, living), text)
        self.assertTrue(self.leaks("Он жил с Анной.", "Анна Штейн"))
        self.assertTrue(self.leaks("The house of Max Bauer.", "Max Bauer"))
        self.assertTrue(self.leaks("Er war Bauer in Livland.", "Max Bauer"))  # "Bauer Max" is written so too

    def test_the_telling_sentence_is_never_lost(self):
        self.data["facts"] = [{"person": "great", "text": t, "source": "own"} for t in ("Vytenis kept bees.", "His brother Vytenis lives at 5 Dock Street.")]
        fam = self.family()
        self.assertTrue(any("brother Vytenis lives" in line for line in family.names_on(fam, family.without_ids(family.model(fam, True)), True)["name"]))

    def test_scripts_without_capitals(self):
        for text, living in (("הבית של רותי.", "רותי כהן"), ("ეს ნინო არის", "ნინო ბერიძე"), ("他为王小明盖了房子", "王小明"), ("他为王芳盖了房子", "王芳"), ("यह सीता है", "सीता शर्मा"), ("U\u0304 ir Aldo\u0301na.", "Aldóna Kalnė")):
            self.assertTrue(self.leaks(text, living), text)
        for text, living in (("היו להם עשרה ילדים", "שרה כהן"), ("הוא בנה לרותי", "רותי כהן"), ("민수가 왔다", "김민수")):  # inside a longer word: only listed
            self.assertEqual(self.kinds(text, living), {"maybe"}, text)

    def test_rough_births_count_from_the_latest_year(self):
        for born, living in (("1912 or 1950", True), ("between 1910 and 1950", True), ("about 1880", False), ("1905", False), ("1950", True)):
            self.data["people"]["lost"] = {"name": "Nobody Knows", "born": born, "years_from": ["own"]}
            self.assertEqual(self.family().living("lost"), living, born)
        self.data["people"]["lost"] = {"name": "Nobody Knows", "born": "1950", "died": "alive in 2024", "years_from": ["own"]}
        self.assertTrue(self.family().living("lost"))

    def test_next_step_never_repeats_itself(self):
        self.put("calls/one/claims.json", [CLAIMS[0]])
        self.data["people"]["gran"]["died"] = "2020"
        self.data["searches"] = [{"person": "gran", "result": "found"}]
        self.link("gran").update(sure="likely", source="birth", fits=["place", "age"], against="nothing found")
        self.assertFalse([s for s in family.next_steps(self.family()) if "that was found" in s[1]])  # it was read already
        self.data["orders"] = {"o": self.order(files=[{"ref": "1", "read_at": "x"}])}
        self.wrong("whose record it asks for")
        self.data.update(orders={}, searches=[], links=[], can_ask=[], calls={})
        self.assertEqual(next(family.next_steps(self.family())), ("search", "Find the parents of Tina Test."))

    def test_share_false_works_everywhere(self):
        self.data["people"]["wmother"]["share"] = False
        self.data["sources"]["birth"]["share"] = False
        self.assertIn("Xenia", self.page())
        text = self.page(share=True)
        self.assertNotIn("Xenia", text)
        self.assertNotIn("book 1, page 2", text)
        self.assertIn("Not shown here", text)

    def test_own_page_keeps_quiet_about_who_did_not_agree(self):
        self.data["living_ok"] = []
        self.data["sources"]["visit"] = {"kind": "told", "title": "Aldona, visit of 3 May", "who": "gran", "date": "3 May 2026"}
        self.data["facts"] = [{"person": "great", "text": "A carpenter.", "source": "visit"}]
        self.data["questions"] = [{"text": "Which tools did he have?", "about": "great", "ask": "gran"}]
        text = self.page()
        self.assertNotIn("Aldona", text)
        self.assertIn("A relative, 3 May 2026", text)

    def test_told_source_is_never_empty(self):
        self.data["sources"]["visit"] = {"kind": "told", "who": "gran", "date": "3 May 2026"}
        self.data["facts"] = [{"person": "great", "text": "A carpenter.", "source": "visit"}]
        self.assertEqual(family.model(self.family())["people"]["great"]["facts"][0]["source"], "Aldona Old, 3 May 2026")

    def test_comment_marks_do_not_empty_the_page(self):
        self.data["facts"] = [{"person": "great", "text": "a <!-- b <script> c", "source": "own"}]
        data = re.search(r'type="application/json">(.*?)</script>', self.page(), re.S).group(1)
        self.assertNotIn("<", data)
        self.assertIn("a <!-- b <script> c", json.dumps(json.loads(data)))

    def test_relative_who_stands_alone_in_the_file_can_be_asked(self):
        self.data["people"]["aunt"] = {"name": "Krystyna Old", "born": "1940", "years_from": ["own"]}
        self.data["questions"] = [{"text": "What was your brother like?", "about": "great", "ask": "aunt"}]
        bad, look = family.check(self.family())
        self.assertEqual(bad, [])
        self.assertTrue(any("side of the family" in line for line in look))

    def test_rough_dates_are_doubtful_but_never_impossible(self):
        self.data["people"]["great"].update(born="after 1935", died="after 1910")
        bad, look = family.check(self.family())
        self.assertEqual(bad, [])
        self.assertTrue(any("does not fit" in line for line in look))
        for text, ok in (("1915", True), ("19 May 1927", True), ("1927-05-19", True), ("19.05.1927", True), ("about 1915", False), ("1915?", False), ("", False)):
            self.assertEqual(family.exact(text), ok, text)

    def test_own_child_is_known(self):
        self.data["people"]["kid"] = {"name": "Kim Test", "born": "2024", "years_from": ["own"]}
        self.data["links"].append({"child": "kid", "parent": "me", "role": "mother", "sure": "known", "source": "own"})
        self.assertEqual(family.check(self.family())[0], [])

    def test_pictures_carry_nothing_hidden(self):
        (Path(self.tmp.name) / "secret.txt").write_text("secret")
        for name, mark, body in (("gps", b"\xe1", b"Exif\0\0 55.1"), ("caption", b"\xed", b"Photoshop 3.0\0 Aldona"), ("comment", b"\xfe", b"at Aldona's")):
            (self.folder / f"pictures/{name}.jpg").write_bytes(JPEG[:2] + b"\xff" + mark + (len(body) + 2).to_bytes(2, "big") + body + JPEG[2:])
        (self.folder / "pictures/film.jpg").write_bytes(JPEG + b"ftypmp42 a film behind the picture")
        (self.folder / "pictures/second.jpg").write_bytes(JPEG + JPEG)
        (self.folder / "pictures/note.jpg").write_text("not a picture")
        for file, text in (("../secret.txt", "missing in the folder"), ("/etc/hosts", "missing in the folder"), ("pictures/gps.jpg", "hidden data"), ("pictures/note.jpg", "no JPEG"),
                           ("pictures/caption.jpg", "hidden data"), ("pictures/comment.jpg", "hidden data"), ("pictures/film.jpg", "hidden data"), ("pictures/second.jpg", "hidden data")):
            self.data["pictures"] = [{"file": file, "people": ["great"], "said_by": "gran"}]
            self.wrong(text)

    def test_cousins_who_married_are_judged_line_by_line(self):
        self.data["people"]["shared"] = {"name": "Olga Shared", "born": "1890", "died": "1950", "years_from": ["own"]}
        self.data["links"] += [{"child": "wmother", "parent": "shared", "role": "mother", "sure": "record", "source": "birth", "says": "daughter of Olga"},
                               {"child": "great", "parent": "shared", "role": "mother", "sure": "told", "source": "c1#1"}]
        m = family.model(self.family())
        places = [int(n) for n, p in m["tree"].items() if p == "shared"]
        self.assertEqual(sorted(n in m["pale"] for n in places), [False, True])

    def test_visit_where_pictures_are_forbidden(self):
        self.data["orders"] = {"o1": self.order(photos=False)}
        text = family.visit(self.family(), "o1").read_text(encoding="utf-8")
        self.assertIn("Own pictures are not allowed here", text)
        self.assertNotIn("Photograph the cover", text)

    # --- paper and next step ---
    def test_sheets(self):
        self.data["questions"] = [{"text": "Who <was> he?", "about": "great", "ask": "gran"}, {"text": "Done", "about": "great", "ask": "gran", "answer": "yes"}]
        self.data["orders"] = {"o1": self.order(day="2027-01-12", bring=["ID"])}
        text = family.sheet(self.family(), "gran").read_text(encoding="utf-8")
        self.assertIn("Who &lt;was&gt; he?", text)
        self.assertNotIn("Done", text)
        self.assertIn("1/2/3", family.visit(self.family(), "o1").read_text(encoding="utf-8"))

    def test_next_step_moves_on(self):
        self.assertEqual(next(family.next_steps(self.family()))[0], "call")            # one line is waiting
        self.put("calls/one/claims.json", [CLAIMS[0]])
        skill, step = next(family.next_steps(self.family()))
        self.assertEqual((skill, "birth certificate" in step), ("search", True))  # gran is alive
        self.data["searches"] = [{"person": "gran", "result": "not searched"}]
        self.assertIn("birth certificate", next(family.next_steps(self.family()))[1])
        self.data["searches"] = [{"person": "gran", "result": "not found"}]
        self.assertFalse([s for s in family.next_steps(self.family()) if s[0] == "archive"])  # no archive for the living
        self.data["people"]["gran"]["died"] = "2020"
        self.assertEqual(next(family.next_steps(self.family()))[0], "archive")
        self.data["searches"][0]["result"] = "found"
        self.assertIn("Read the record of Aldona Old that was found", next(family.next_steps(self.family()))[1])
        self.data["searches"][0]["result"] = "not found"
        for status in ("sent", "answered"):  # asked without a file number: not again
            self.data["orders"] = {"o": self.order(status=status, person="gran", files=[], sent_files=[])}
            self.assertFalse([s for s in family.next_steps(self.family()) if s[0] == "archive"])
        steps = list(family.next_steps(self.family()))
        self.assertEqual(steps[-1][0], "page")
        self.data["links"] = [l for l in self.data["links"] if l["parent"] != "mum"]  # nobody knows the mother
        self.assertNotEqual(next(family.next_steps(self.family()))[0], "start")
        self.data["start"] = ""
        self.assertEqual(next(family.next_steps(self.family()))[0], "start")

    def test_every_word_can_be_translated(self):
        self.link("gran").update(sure="likely", fits=["place", "age"], against="nothing found")
        self.data["labels"] = {"fit_words": {"place": "vieta", "age": "amžius"}}
        self.assertEqual(family.model(self.family())["people"]["great"]["fits"], "vieta, amžius")

    def test_ready_russian_labels_are_complete(self):
        russian = json.loads((ROOT / "templates/labels.ru.json").read_text(encoding="utf-8"))
        self.assertEqual(set(russian), set(family.LABELS))
        for key, english in family.LABELS.items():
            self.assertEqual(type(russian[key]), type(english), key)
            self.assertEqual(sorted(re.findall(r"\{\w+\}", str(russian[key]))), sorted(re.findall(r"\{\w+\}", str(english))), key)
            if not isinstance(english, str):
                self.assertEqual(len(russian[key]), len(english), key)
        self.assertEqual(set(russian["fit_words"]), family.FITS)

    def test_russian_page_and_sheet_need_no_translating(self):
        self.data.update(language="ru", labels={"tree": "Наше дерево"})  # the family's own word wins
        self.data["questions"] = [{"text": "Кем он был?", "about": "great", "ask": "gran"}]
        m = family.model(self.family())
        self.assertEqual((m["labels"]["people"], m["labels"]["tree"]), ("Люди", "Наше дерево"))
        self.assertEqual(m["people"]["me"]["years"], "род. 2000")
        self.assertIn("Вопросы для беседы: Aldona Old", family.sheet(self.family(), "gran").read_text(encoding="utf-8"))
        self.page(share=True)  # no built-in word is taken for a living person
        self.data.update(language="../../ru", labels={})
        self.assertEqual(family.model(self.family())["labels"]["people"], "People")

    def test_both_readmes_name_the_version_before_the_install_line(self):
        for name in ("README.md", "README.ru.md"):
            before, found, _ = (ROOT / name).read_text(encoding="utf-8").partition("claude plugin install ")
            self.assertTrue(found and "2.1.292" in before and "claude update" in before, name)

    def test_labels_have_every_word_the_page_uses(self):
        page = (ROOT / "templates/family-page.html").read_text(encoding="utf-8")
        self.assertEqual({k for k in re.findall(r"\bL\.(\w+)", page)} - set(family.LABELS), set())

    def test_narrow_screen_rules_never_reach_the_printer(self):
        page = (ROOT / "templates/family-page.html").read_text(encoding="utf-8")  # once printed a tree without a single name
        narrow = [rule for rule in re.findall(r"@media([^{]*)\{", page) if "max-width" in rule]
        self.assertTrue(narrow and all("screen" in rule for rule in narrow), narrow)

    # --- the file for other programs ---
    def ged(self, share=True):
        return family.write_gedcom(self.family(), share).read_text(encoding="utf-8")

    def test_gedcom_has_no_living_person_unless_asked(self):
        for old, new in (("me", "tina"), ("dad", "udo"), ("gran", "aldona")):  # ids are often first names
            self.data = json.loads(json.dumps(self.data).replace(f'"{old}"', f'"{new}"'))
        text = self.ged()
        for word in ("tina", "udo", "vera", "aldona", "2000", "1970", "1972", "1938"):
            self.assertNotIn(word, text.casefold())
        self.assertIn("1 NAME Living\n", text)
        self.assertIn("1 NAME Bronius /Old/\n1 SEX M\n1 BIRT\n2 DATE 1915\n1 DEAT\n2 DATE 1990\n", text)
        self.assertEqual(family.main(["gedcom", str(self.folder)]), 0)  # the command shares nothing living by default
        self.assertFalse((self.folder / "Family tree, only for me.ged").exists())
        self.assertNotIn(family.LABELS["own_file"], text)
        own = self.ged(share=False)
        self.assertTrue((self.folder / "Family tree, only for me.ged").exists())
        self.assertIn(f"1 NOTE {family.LABELS['own_file']}\n0 @U1@ SUBM", own)
        self.assertIn("Aldona /Old/", own)  # said yes
        self.assertNotIn("Udo", own)        # did not

    def test_gedcom_stops_when_a_text_names_the_living(self):
        good = copy.deepcopy(self.data)
        for change in (lambda d: d.update(facts=[{"person": "great", "text": "He carried Aldona.", "source": "own"}]),
                       lambda d: d["people"]["great"].update(born="1915, like Aldonas aunt")):
            self.data = copy.deepcopy(good)
            change(self.data)
            with self.assertRaises(family.Problem):
                self.ged()
            self.assertFalse(list(self.folder.glob("*.ged")))

    def test_gedcom_links_fit_together(self):
        shutil.copytree(ROOT / "example", Path(self.tmp.name) / "example")
        fam = family.Family(Path(self.tmp.name) / "example")
        back = {"FAMC": ("CHIL",), "FAMS": ("HUSB", "WIFE"), "CHIL": ("FAMC",), "HUSB": ("FAMS",), "WIFE": ("FAMS",)}
        for share in (True, False):
            records = {}
            for line in family.write_gedcom(fam, share).read_text(encoding="utf-8").splitlines():
                level, rest = line.split(" ", 1)
                if level == "0":
                    current = records.setdefault(rest.split()[0], [])
                elif level == "1":
                    current.append(rest)
            links = [(name, *row.split(" ")) for name, rows in records.items() for row in rows if row.split(" ")[0] in back]
            self.assertGreater(len(links), 40)
            for name, tag, other in links:
                self.assertTrue(any(f"{b} {name}" in records[other] for b in back[tag]), (name, tag, other))

    def test_gedcom_dates_invent_nothing(self):
        for text, want in (("1915", "1915"), ("19 May 1927", "19 MAY 1927"), ("19.05.1927", "19 MAY 1927"), ("19 мая 1927", "19 MAY 1927"), ("about 1915", "ABT 1915"),
                           ("около 1915", "ABT 1915"), ("1915?", "ABT 1915"), ("after 1910", "AFT 1910"), ("before 1910", "BEF 1910"), ("between 1910 and 1950", "BET 1910 AND 1950"),
                           ("1912 or 1950", "(1912 or 1950)"), ("3/4/1927", "(3/4/1927)"), ("31 February 1915", "(31 February 1915)")):
            self.assertEqual(family.ged_date(text), want, text)

    def test_gedcom_names_and_long_lines(self):
        for name, want in (("Jan de Vries", "Jan /de Vries/"), ("Anna Maria Falk", "Anna Maria /Falk/"), ("Aldona", "Aldona"),
                           *((n, n) for n in ("Айгүл Серік қызы", "Бакыт Асан уулу", "Алия Нурлан кызы", "Ерлан Серік ұлы", "Рашад Али оглы"))):
            self.assertEqual(family.ged_name(name), want)
        text = "He kept bees @ home. " * 30 + "\nAnd a goat."
        lines = family.ged_lines(1, "NOTE", text)
        self.assertTrue(all(len(line) <= 255 for line in lines))
        back = "".join(("\n" if " CONT " in line else "") + line.split(" ", 2)[2] for line in lines)
        self.assertEqual(back.replace("@@", "@"), text)

    # --- transcripts and strips ---
    def test_compare_shows_the_differing_name(self):
        rows = listen.compare(TRANSCRIPT, [{"start": 0, "end": 5, "text": "May I record this?"}, {"start": 60, "end": 66, "text": "My father was Bronis, he was a carpenter."}])
        self.assertEqual([r["same"] for r in rows], [True, False])
        self.assertEqual(rows[1]["second"], "My father was Bronis, he was a carpenter.")
        rows = listen.compare(TRANSCRIPT, [{"start": 0, "end": 5, "text": "May I record this please?"}, TRANSCRIPT[1]])
        self.assertEqual([r["same"] for r in rows], [False, True])
        self.assertEqual(listen.compare(TRANSCRIPT, [])[0]["same"], False)

    def test_transcript_made_by_a_phone(self):
        (self.folder / "phone.txt").write_text("00:05 Hello\nand welcome\n[1:02:03] The end\n", encoding="utf-8")
        listen.from_text(self.folder / "phone.txt", self.folder / "out.json")
        rows = json.loads((self.folder / "out.json").read_text())
        self.assertEqual([(r["start"], r["text"]) for r in rows], [(5, "Hello and welcome"), (3723, "The end")])

    def test_other_kinds_of_transcripts(self):
        for text, want in (("1\n00:00:05,000 --> 00:00:09,000\nHello\n\n2\n00:01:10,000 --> 00:01:12,000\n1948\n", [(5, "Hello"), (70, "1948")]),
                           ("WEBVTT\n\n00:05.000 --> 00:09.000\nHello\n", [(5, "Hello")]),
                           ("Speaker 1 00:05\nWe met at 10:30\nSpeaker 2 01:10\nYes\n", [(5, "Speaker 1: We met at 10:30"), (70, "Speaker 2: Yes")]),
                           ("\ufeff(00:05) Hello\n", [(5, "Hello")]),
                           ("Anna 00:05\nHello\nJan 00:20\n5:30 every day\nAnna 01:10\nYes\n", [(5, "Anna: Hello"), (20, "Jan: 5:30 every day"), (70, "Anna: Yes")])):
            (self.folder / "t.txt").write_text(text, encoding="utf-8")
            listen.from_text(self.folder / "t.txt", self.folder / "out.json")
            self.assertEqual([(r["start"], r["text"]) for r in json.loads((self.folder / "out.json").read_text())], want)

    def test_what_only_one_program_heard_keeps_its_minute(self):
        second = [*TRANSCRIPT, {"start": 300, "end": 304, "text": "She was called Urte."}]
        self.assertEqual(listen.compare(TRANSCRIPT, second)[-1], {"at": "05:00", "first": "", "second": "She was called Urte.", "same": False})
        self.assertEqual(listen.compare([{"start": 0, "end": 1, "text": " "}], second)[0]["at"], "00:00")

    def test_strips_cover_the_page_and_overlap(self):
        cut = [b for _, b in strips.boxes(1000, 1200, 6, False)]
        self.assertEqual((cut[0][1], cut[-1][3]), (0, 1200))
        self.assertTrue(all(a[3] > b[1] for a, b in zip(cut, cut[1:])))
        self.assertEqual(len(strips.boxes(1000, 1200, 6, True)), 12)

    # --- what is in the repository ---
    def test_example_is_in_order(self):
        fam = family.Family(ROOT / "example")
        self.assertTrue(fam.data["invented"])
        self.assertEqual(family.check(fam)[0], [])


if __name__ == "__main__":
    unittest.main()
