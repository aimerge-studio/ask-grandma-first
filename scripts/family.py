#!/usr/bin/env python3
"""Ask Grandma First: checks a family folder and builds its pages. Needs only Python 3.9+, no internet.

  family.py new FOLDER             make an empty family folder
  family.py check FOLDER           find mistakes before anybody sees them
  family.py next FOLDER            say the one next step
  family.py page FOLDER [--share]  build the family page (--share: without living people)
  family.py gedcom FOLDER [--own]  a file for other genealogy programs, without living people (--own: as on your page)
  family.py sheet FOLDER PERSON    print the questions for one relative
  family.py visit FOLDER ORDER     print the one-page sheet for a day at an archive
  family.py sent FOLDER ORDER      an order went out: from now on its file list is fixed

The format of family.json is described in docs/family-file.md.
"""
import base64
import datetime
import difflib
import functools
import html
import json
import math
import os
import re
import shutil
import sys
import unicodedata
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
THIS_YEAR = datetime.date.today().year
SHARE_PAGE, SHARE_TREE = "Family page to share.html", "Family tree to share.ged"
FITS = {"place", "age", "husband or wife", "parent", "child", "brother or sister", "work", "neighbour", "date"}
LABELS = {
    "tree": "Tree", "places": "Places", "stories": "Stories", "people": "People", "questions": "Open questions",
    "heading": "{name}: the ancestors", "heading_shared": "Our ancestors", "middle": "{name} is in the middle.",
    "intro": "Every ring is one generation: the further out, the longer ago. Left of the middle are the father's ancestors, right of it the mother's.",
    "count": "{known} of {all} found so far.",
    "paler": "Paler: told by the family or likely, no record all the way yet.",
    "unknown_note": "A “?”: still to be found.", "tap": "Tap a name to see what we know and how we know it.",
    "unknown": "Not found yet", "living": "Living", "private": "Not shown here", "born": "b.", "died": "d.", "further": "Further back", "others": "Others in the family",
    "generations": ["", "Parents", "Grandparents", "Great-grandparents", "Great-great-grandparents"],
    "generation_n": "{n} generations back",
    "sure": "How sure are we", "known": "Known first-hand.", "record": "A record shows it.",
    "likely": "Likely, not proven.", "told": "Told by the family. No record yet.", "weakest": "Not proven yet on the way here",
    "fits": "What fits", "fit_words": {w: w for w in sorted(FITS)}, "against": "What speaks against it",
    "why": "How we know", "child": "Child", "parents": "Parents", "open": "Still open", "call": "call of", "relative": "A relative", "a_paper": "A paper in the family", "a_record": "A record", "heard": "heard as",
    "ask": "Ask", "archive": "Look for in an archive", "map": "Show on a map", "invented": "Invented family, example only",
    "own_file": "This file names living people. Keep it at home, do not send it.",
    "updated": "Updated", "close": "Close", "nothing": "Nothing here yet.",
    "sheet_title": "Questions for {name}",
    "sheet_open": "Before you start, ask: “May I record our talk, so that I get everything right?” If they would rather not, write down what you hear. If they don't want that either, just talk.",
    "sheet_close": "At the end, ask: “What did I forget to ask? Who else could know?” Then say thank you.",
    "visit_when": "When", "visit_where": "Where", "visit_open": "Open", "visit_phone": "Phone", "visit_bring": "Bring", "visit_papers": "Papers to sign",
    "visit_file": "File", "visit_what": "What it is", "visit_why": "What to look for", "visit_done": "Done",
    "visit_photo": "How to take pictures",
    "visit_steps": ["Ask the staff first: may you take pictures here, and how?", "Begin with the cover: it tells you later which book this was. Then take each page that has one of your names, and its neighbours on both sides.",
                    "All four corners belong in the picture, and no shadow on the text. Enlarge your first picture before you go on: can you read it?",
                    "Keep a list of the pages you had no time for. They count as “not read”, never as “nothing there”."],
    "visit_no_photo": "Own pictures are not allowed here. Order copies of the pages with your names, or write them down word for word.",
    "visit_checked": "Address, hours and rules were read here",
}


NUMBER = (int, float)
PICTURE = {"file": str, "caption?": str, "credit?": str, "lat?": NUMBER, "lon?": NUMBER}
FILE = {  # what family.json may hold; "?": may be missing, "*": any id
    "title?": str, "language?": str, "invented?": bool, "start?": str, "living_ok?": [str], "can_ask?": [str], "labels?": {"*": str, "generations": [str], "visit_steps": [str], "fit_words": {"*": str}},
    "people?": {"*": {"name": str, "born?": str, "died?": str, "years_from?": [str], "living?": bool}},
    "links?": [{"child": str, "parent": str, "role": str, "sure": str, "source?": str, "says?": str, "fits?": [str], "against?": str}],
    "facts?": [{"person": str, "text": str, "source?": str}],
    "stories?": [{"title": str, "text": str, "people?": [str], "sources?": [str]}],
    "places?": [{"name": str, "then?": str, "text?": str, "lat?": NUMBER, "lon?": NUMBER, "people?": [str], "source?": str, "picture?": PICTURE}],
    "pictures?": [{**PICTURE, "people?": [str], "said_by?": str}],
    "questions?": [{"text": str, "about?": str, "ask?": str, "answer?": str}],
    "sources?": {"*": {"kind": str, "title?": str, "where?": str, "seen?": str, "who?": str, "date?": str}},
    "calls?": {"*": {"with": str, "folder": str, "date?": str}},
    "searches?": [{"person": str, "result": str, "what?": str, "where?": str, "years?": str, "date?": str, "note?": str}],
    "orders?": {"*": {"archive": str, "status?": str, "person?": str, "limit?": int, "link?": str, "checked?": str, "address?": str, "open?": str, "phone?": str,
                      "day?": str, "bring?": [str], "papers?": [str], "photos?": bool, "sent?": str, "sent_files?": list,
                      "files?": [{"ref": str, "what?": str, "why?": str, "person?": str, "read_at?": str}]}},
}
CLAIMS = [{"n": (int, str), "at": str, "says": str, "answer": str, "means?": str, "fixed?": str}]
TRANSCRIPT = [{"start": NUMBER, "end": NUMBER, "text": str}]
IN_WORDS = {str: "text in quotes", bool: "true or false, without quotes", int: "a whole number, without quotes", NUMBER: "a number, without quotes",
            list: "a list", (int, str): "a number"}


class Problem(Exception):
    """Something the person has to put right; shown without a traceback."""


def shape(value, kind, what, odd):
    """Sentences about everything that is missing or has the wrong form. Fields nobody knows go into `odd`: a misspelt "share" would do nothing."""
    if isinstance(kind, list):
        if not isinstance(value, list):
            return [f"{what}: this must be a list."]
        return [line for i, v in enumerate(value, 1) for line in shape(v, kind[0], f"{what} {i}", odd)]
    if not isinstance(kind, dict):
        good = isinstance(value, kind) and (kind is bool or not isinstance(value, bool))
        return [] if good else [f"{what}: this must be {IN_WORDS[kind]}."]
    if not isinstance(value, dict):
        return [f"{what}: this must be a group of fields in curly brackets."]
    if "*" in kind:
        return [line for k, v in value.items() for line in shape(v, kind.get(k, kind["*"]), f"{what} '{k}'", odd)]
    known = {k.rstrip("?"): (v, k.endswith("?")) for k, v in {**kind, "share?": bool}.items()}
    empty = lambda k: value.get(k) is None or (value[k] == "" and k != "text")
    out = [f"{what}: “{k}” is missing." for k, (_, free) in known.items() if not free and empty(k)]
    for k, v in value.items():
        if k not in known:
            odd.append(f"{what}: “{k}” is no field of this file, so it does nothing. Is it misspelt?")
        elif known[k][1] or not empty(k):
            out += shape(v, known[k][0], f"{what}, {k}", odd)
    return out


# ---------- reading ----------

def load(path, default=None):
    path = Path(path)
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        if default is not None:
            return default
        raise Problem(f"There is no {path.name} in {path.parent}.")
    except ValueError as e:
        why = f"line {e.lineno}, {e.msg}" if isinstance(e, json.JSONDecodeError) else "it was not saved as UTF-8 text"
        copies = path.name == "family.json" and list(path.parent.glob("backup/family *.json"))
        raise Problem(f"{path.name} cannot be read: {why}." + (" The last good copy is in the folder 'backup'." if copies else ""))


def year(text):
    m = re.search(r"\b(1[4-9]\d\d|20\d\d)\b", str(text or ""))
    return int(m.group(1)) if m else None


def dead_since(text):
    """Is this the year of a death? "unknown" and "alive in 2024" are not."""
    return bool(year(text)) and len(words(text)) <= 5 and not re.search(r"(?i)\b(alive|liv|still|leb|gyv|żyj|жив|здравств|тірі|тирүү)", text)


def exact(text):
    """A plain year or a full date. "about 1915" and "after 1910" are not exact, so they can be doubtful but never impossible."""
    return bool(re.fullmatch(r"\d{4}|\d{4}-\d\d-\d\d|\d{1,2}[./]\d{1,2}[./]\d{4}|\d{1,2}\.? \w+ \d{4}", str(text or "").strip()))


MONTHS = {name: n for n, names in enumerate(("jan january января", "feb february февраля", "mar march марта", "apr april апреля", "may мая", "jun june июня",
          "jul july июля", "aug august августа", "sep sept september сентября", "oct october октября", "nov november ноября", "dec december декабря"), 1) for name in names.split()}


def day_of(text):
    """(year, month, day) of a date written as 19 May 1927, 1927-05-19 or 19.05.1927; None for everything else."""
    t = str(text or "").strip().casefold()
    if m := re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", t):
        return int(m[1]), int(m[2]), int(m[3])
    if m := re.fullmatch(r"(\d{1,2})([./])(\d{1,2})\2(\d{4})", t):
        day, month = int(m[1]), int(m[3])
        if m[2] == "/":
            if day <= 12 and month <= 12 and day != month:
                return None  # 3/4/1927: March or April? Never guessed
            if month > 12:
                day, month = month, day  # the month first, as in the US
        return int(m[4]), month, day
    m = re.fullmatch(r"(\d{1,2})\.? (\w+) (\d{4})", t)
    return (int(m[3]), MONTHS[m[2]], int(m[1])) if m and m[2] in MONTHS else None


def days_in(text):
    """{(year, month, day): as written} for every full date anywhere in a text. 3/4/1927 counts both ways round."""
    text = re.sub(r"(?<=\d)(st|nd|rd|th)\b|,(?= \d{4}\b)", "", " ".join(str(text or "").split()))
    text = re.sub(r"\b([^\W\d_]+) (\d{1,2}) (?=\d{4})", r"\2 \1 ", text)  # May 19, 1938
    out = {}
    for m in re.finditer(r"(?<!\d)\d{1,2}\.? [^\W\d_]+ \d{4}(?!\d)", text):
        if day := day_of(m[0]):
            out[day] = m[0]
    for m in re.finditer(r"(?<!\d)(\d\d?)([./-])(\d\d?)\2(\d{4}|\d\d)(?!\d)|(?<!\d)(\d{4})([./-])(\d\d?)\6(\d\d?)(?!\d)", text):
        if m[5]:  # 1938.05.19
            out[int(m[5]), int(m[7]), int(m[8])] = m[0]
            continue
        a, month, year_ = int(m[1]), int(m[3]), int(m[4])
        for y in [year_] if len(m[4]) == 4 else [1900 + year_, 2000 + year_]:  # 19.05.38: either century
            out[y, month, a] = m[0]
            if m[2] == "/":  # 3/4/1927: March or April? Both
                out[y, a, month] = m[0]
    return out


def birth_date_in(born, text):
    """The hidden person's birth date as it stands in the text, or None."""
    written = days_in(text)
    for day in days_in(born):
        if day in written:
            return written[day]
    own = " ".join(str(born).casefold().split())  # a date nobody taught the program ("19 maja 1938") is found word for word
    if re.search(r"(?<!\d)\d{1,2}(?!\d)", own) and re.search(rf"(?<!\d){re.escape(own)}(?!\d)", " ".join(text.casefold().split())):
        return str(born)


def no_such_day(day):
    try:
        datetime.date(*day)
    except ValueError:
        y, month, d = day
        return not ((month, d) == (2, 29) and y % 4 == 0 and y < 1940)  # the old calendar had a 29 February 1900
    return False


def words(text):
    return re.findall(r"\w+", str(text or "").casefold())


def seconds(at):
    parts = [int(x) for x in re.findall(r"\d+", str(at))]
    return sum(v * 60 ** i for i, v in enumerate(reversed(parts))) if parts else None


class Family:
    def __init__(self, folder):
        self.folder = Path(folder).expanduser().resolve()
        self.data = load(self.folder / "family.json")
        self.odd = []
        self.right_form("family.json", self.data, FILE)
        d = self.data
        self.people = d.get("people", {})
        self.links = d.get("links", [])
        self.sources = d.get("sources", {})
        self.calls = d.get("calls", {})
        self.start = d.get("start", "")
        code = d.get("language", "").split("-")[0].lower()
        ready = KIT / "templates" / f"labels.{code}.json"
        self.labels = {**LABELS, **(load(ready) if re.fullmatch("[a-z]{2}", code) and ready.is_file() else {}), **d.get("labels", {})}
        self.parents, self.children = {}, {}
        for link in self.links:
            self.parents.setdefault(link.get("child"), {}).setdefault(link.get("role"), link)
            self.children.setdefault(link.get("parent"), []).append(link.get("child"))
        self.claims = {}
        self.transcripts = {}
        for cid, call in self.calls.items():
            where = self.folder / call.get("folder", "")
            claims = self.right_form(f"claims.json of '{cid}', line", load(where / "claims.json", []), CLAIMS)
            self.claims[cid] = {str(c["n"]): c for c in claims}
            if len(self.claims[cid]) < len(claims):
                raise Problem(f"claims.json of '{cid}': two lines have the same number.")
            self.transcripts[cid] = [self.right_form(f"{n} of '{cid}', line", load(where / n), TRANSCRIPT) for n in ("first.json", "second.json") if (where / n).exists()]

    def right_form(self, what, value, kind):
        wrong = shape(value, kind, what, self.odd)
        if wrong:
            raise Problem("\n".join(f"PUT RIGHT: {line}" for line in wrong))
        return value

    def name(self, pid):
        return self.people.get(pid, {}).get("name", pid)

    def ancestors(self, pid, seen=None):
        seen = set() if seen is None else seen
        for link in self.parents.get(pid, {}).values():
            if link["parent"] not in seen:
                seen.add(link["parent"])
                self.ancestors(link["parent"], seen)
        return seen

    def kin(self, pid):
        """Everybody this person can be asked about: own blood relatives, and husband or wife, but never the in-laws' family."""
        roots = self.ancestors(pid) | {pid}
        found, todo = set(roots), list(roots)
        while todo:
            for child in self.children.get(todo.pop(), []):
                if child not in found:
                    found.add(child)
                    todo.append(child)
        partners = {link["parent"] for c in self.children.get(pid, []) for link in self.parents.get(c, {}).values()}
        return found | partners

    def born_by(self, pid, depth=0):
        """The birth year, or the latest it can have been, judged by the words and the children."""
        text = self.people.get(pid, {}).get("born", "")
        own = [int(y) for y in re.findall(r"\b(?:1[4-9]|20)\d\d\b", text)]
        if exact(text) or depth > 30:
            return own[0] if own else None
        kids = [y for y in (self.born_by(c, depth + 1) for c in self.children.get(pid, [])) if y]
        if re.search(r"(?i)\b(after|since|later|nach|po|après|после|позже|кейін|кийин)\b|>|\+", text):
            own = []  # "after 1900" sets no latest year
        latest = [y + 10 for y in own[-1:] and [max(own)]] + [min(kids) - 15 for _ in kids[:1]]  # "about 1915" may be 1920, "1912 or 1950" may be 1950
        return min(latest) if latest else None

    def living(self, pid):
        """Anybody who could still be alive counts as living."""
        p = self.people.get(pid, {})
        if "living" in p:
            return p["living"]
        if p.get("died") and dead_since(p["died"]):
            return False
        born = self.born_by(pid)
        return born is None or born > THIS_YEAR - 110

    def hidden(self, share):
        """Who gets no name: the living who did not say yes, and in the version for sharing all of them, and everybody with "share": false."""
        ok = [] if share else self.data.get("living_ok", [])
        return {p for p, x in self.people.items() if (self.living(p) and p not in ok) or (share and x.get("share") is False)}

    def generations(self):
        """{ahnen number: person}. Start is 1, the father of n is 2n, the mother 2n+1."""
        out, todo = {}, [(1, self.start)]
        while todo:
            n, pid = todo.pop()
            if n > 2 ** 40:  # a circle in the links; check() reports it
                break
            out[n] = pid
            for role, k in (("father", 0), ("mother", 1)):
                if role in self.parents.get(pid, {}):
                    todo.append((2 * n + k, self.parents[pid][role]["parent"]))
        return out


# ---------- checking ----------

def inside_repo(folder):
    return next((p for p in [folder, *folder.parents] if (p / ".git").exists()), None)


def km(a, b):
    la1, lo1, la2, lo2 = (math.radians(float(v)) for v in (a["lat"], a["lon"], b["lat"], b["lon"]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def said(fam, cid, claim):
    """Are these words really in one of the transcripts, near that minute?"""
    want, at = words(claim.get("says")), seconds(claim.get("at"))
    if not want or at is None:
        return False
    for transcript in fam.transcripts.get(cid, []):
        near = [w for s in transcript if s["start"] - 30 <= at <= s["end"] + 30 for w in words(s["text"])]
        if any(near[i:i + len(want)] == want for i in range(len(near) - len(want) + 1)):
            return True
    return False


def alike(a, b):
    """One surname, also as father and daughter carry it: Ivanov and Ivanova, Petraitis and Petraitytė."""
    return a == b or len(os.path.commonprefix([a, b])) >= max(4, min(len(a), len(b)) - 2)


def two_calendars(born, died):
    """Before 1940 one date may be in the old calendar and the other in the new, up to 13 days apart."""
    if not born or not died or max(born[0], died[0]) >= 1940:
        return False
    try:
        return 0 < (datetime.date(*born) - datetime.date(*died)).days <= 13
    except ValueError:
        return False


def check(fam):
    """Returns (errors, warnings), each a list of plain sentences."""
    bad, look = [], list(fam.odd)
    d, people = fam.data, fam.people

    def judge(sentence, *dates):
        (bad if all(map(exact, dates)) else look).append(sentence)

    def judge_order(sentence, born, died):
        """A death before a birth, unless the two calendars explain it."""
        if two_calendars(day_of(born), day_of(died)):
            look.append(f"{sentence} One date in the old calendar and one in the new would explain it.")
        else:
            judge(sentence, born, died)

    def in_file(ids, what):
        bad.extend(f"{what}: '{p}' is not in the file." for p in ids if p not in people)

    repo = inside_repo(fam.folder)
    if repo and not d.get("invented"):
        bad.append(f"The family folder is inside a code folder ({repo}). Move it out, so that it can never be uploaded by accident.")
    if fam.start not in people:
        bad.append("Nobody is set as the start of the tree.")
    in_file(d.get("living_ok", []), "living_ok")
    in_file(d.get("can_ask", []), "can_ask")

    def source_ok(ref, what):
        """Every statement says where it comes from. A line from a call counts only after the person said 'right'."""
        if ref == "own":
            return True
        if not ref:
            bad.append(f"{what}: it does not say where this comes from.")
            return False
        cid, _, n = str(ref).partition("#")
        if cid in fam.calls:
            claim = fam.claims[cid].get(n)
            if not claim:
                bad.append(f"{what}: line {n or '?'} of the call '{cid}' does not exist.")
            elif claim.get("answer") != "right":
                bad.append(f"{what}: line {n} of the call '{cid}' is not confirmed yet.")
            else:
                return True
            return False
        if ref not in fam.sources:
            bad.append(f"{what}: the source '{ref}' does not exist.")
            return False
        if fam.sources[ref].get("kind") == "tree":
            bad.append(f"{what}: a tree that somebody made is only a hint. Find out how they know it, or write it down as an open question.")
            return False
        return True

    # Steps from child to parent
    seen_roles = set()
    up = lambda ids: {l["parent"] for c in ids for l in fam.parents.get(c, {}).values()}
    first_hand = {fam.start} | up([fam.start]) | up(up([fam.start])) | up(fam.children.get(fam.start, []))  # me, parents, grandparents, husband or wife
    for link in fam.links:
        c, p, role, sure = (link.get(k) for k in ("child", "parent", "role", "sure"))
        what = f"{fam.name(p)} as {role} of {fam.name(c)}"
        if c not in people or p not in people or role not in ("father", "mother"):
            bad.append(f"{what}: child, parent or role is missing in the file.")
            continue
        if (c, role) in seen_roles:
            bad.append(f"{fam.name(c)} has two entries for {role}. Keep one, and write the other down as an open question.")
        seen_roles.add((c, role))
        fine = source_ok(link.get("source"), what)
        kind = fam.sources.get(link.get("source"), {}).get("kind")
        if sure == "known":
            if p not in first_hand:
                bad.append(f"{what}: 'known' is only for your own parents, grandparents and children. Use 'told', 'likely' or 'record'.")
        elif sure == "record":
            if fine and kind not in ("record", "paper"):
                bad.append(f"{what}: 'record' needs a record or a paper from home as its source.")
            if not link.get("says"):
                bad.append(f"{what}: write down the words in the record that name the parent.")
        elif sure == "likely":
            fits = set(link.get("fits", []))
            if len(fits & FITS) < 2:
                bad.append(f"{what}: 'likely' needs two details that fit besides the name ({', '.join(sorted(FITS))}). The same surname is not proof.")
            if not link.get("against"):
                bad.append(f"{what}: write down what speaks against it, or 'nothing found'.")
        elif sure != "told":
            bad.append(f"{what}: say how sure it is: known, record, likely or told.")
        if role == "father":
            child, dad = ([w for w in words(plain(people[x]["name"])) if len(w) > 1] for x in (c, p))
            if len(child) > 1 and len(dad) > 1 and alike(child[0], dad[0]) and not alike(child[-1], dad[-1]) and not PATRONYMIC & {*child, *dad}:
                look.append(f"{fam.name(c)} and the father {fam.name(p)} begin alike and end differently. Is the surname written first? It goes last.")
        dates = people[c].get("born"), people[p].get("born")
        (b_child, b_parent), d_parent = map(year, dates), year(people[p].get("died"))
        if b_child and b_parent:
            gap = b_child - b_parent
            if gap < 12:
                judge(f"{what}: this does not fit, only {gap} years between them.", *dates)
            elif gap > (60 if role == "mother" else 90):
                judge(f"{what}: this does not fit, {gap} years between them. Somebody is missing in between, or it is another family.", *dates)
            elif gap < 16 or gap > (50 if role == "mother" else 70):
                look.append(f"{what}: {gap} years between them. Possible, but look again.")
        born_on, died_on = day_of(dates[0]), day_of(people[p].get("died"))
        too_late = role == "mother" and born_on and died_on and died_on < born_on
        if b_child and d_parent and (d_parent < b_child - (1 if role == "father" else 0) or too_late):
            judge_order(f"{what}: died {people[p]['died']}, before the child was born ({people[c]['born']}).", people[c]["born"], people[p]["died"])
    for pid in people:
        if pid in fam.ancestors(pid):
            bad.append(f"{fam.name(pid)} is their own ancestor. One of the steps is wrong.")
            break

    for pid, p in people.items():
        if p.get("born") or p.get("died"):
            for ref in p.get("years_from") or [None]:
                source_ok(ref, f"The years of {p.get('name')}")
        for text in (p.get("born"), p.get("died")):
            day = day_of(text)
            if day and no_such_day(day):
                bad.append(f"{p.get('name')}: there is no such day as “{text}”.")
            if (year(text) or 0) > THIS_YEAR or (day and day > datetime.date.today().timetuple()[:3]):
                judge(f"{p.get('name')}: “{text}” lies in the future.", text)
        b, x = year(p.get("born")), year(p.get("died"))
        born_on, died_on = day_of(p.get("born")), day_of(p.get("died"))
        if (b and x and x < b) or (born_on and died_on and died_on < born_on):
            judge_order(f"{p['name']}: died before being born.", p["born"], p["died"])
        if b and x and x - b > 105:
            look.append(f"{p.get('name')}: {x - b} years old. Possible, but look again.")
        if p.get("died") and "living" not in p and fam.living(pid):
            look.append(f"{p['name']}: “{p['died']}” is not clearly the year of a death, so this person still counts as living. If the death is certain, add \"living\": false.")

    named = {}
    for pid, p in people.items():
        if year(p.get("born")):
            named.setdefault(plain(p["name"]), []).append((year(p["born"]), pid))
    for rows in named.values():
        rows.sort()
        for (b, pid), (later, _) in zip(rows, rows[1:]):
            if later - b <= 1:
                look.append(f"{fam.name(pid)} ({b}) stands twice in the file. One person or two? Compare parents and place before you go on.")

    # Calls: only words that were really said
    for cid, claims in fam.claims.items():
        in_file([fam.calls[cid]["with"]], f"Call '{cid}'")
        for n, claim in claims.items():
            if claim.get("answer") not in ("right", "wrong", "not sure", "waiting"):
                bad.append(f"Call '{cid}', line {n}: the answer must be right, wrong, not sure or waiting.")
            if claim.get("fixed"):
                numbers, new_numbers = (re.findall(r"\d+", claim[k]) for k in ("says", "fixed"))
                if numbers and numbers != new_numbers:
                    bad.append(f"Call '{cid}', line {n}: 'fixed' may only put wrongly heard words right, not change a number. A new statement needs its own source.")
                elif difflib.SequenceMatcher(None, claim["says"].casefold(), claim["fixed"].casefold()).ratio() < .5:
                    look.append(f"Call '{cid}', line {n}: is “{claim['fixed']}” really what was said? If it is a new statement, it needs its own source.")
            if not said(fam, cid, claim):
                bad.append(f"Call '{cid}', line {n}: the words “{claim.get('says', '')}” are in no transcript near {claim.get('at')}.")

    for i, f in enumerate(d.get("facts", []), 1):
        what = f"Fact {i} about {fam.name(f.get('person'))}"
        in_file([f["person"]], what)
        source_ok(f.get("source"), what)
    for s in d.get("stories", []):
        what = f"Story “{s.get('title')}”"
        for ref in s.get("sources", []) or [None]:
            source_ok(ref, what)
        in_file(s.get("people", []), what)
        if len(s.get("text", "")) > 1500:
            look.append(f"{what} is long. Two short stories read better than one long one.")
    for sid, s in fam.sources.items():
        if s.get("kind") not in ("record", "paper", "told", "tree"):
            bad.append(f"Source '{sid}': the kind must be record, paper, told or tree.")
        if s.get("who") and s["who"] not in people:
            look.append(f"Source '{sid}': '{s['who']}' is not the id of anybody in the file. The page says “{fam.labels['relative']}”.")
        if s.get("kind") == "record" and not (s.get("where") and s.get("seen")):
            bad.append(f"Source '{sid}': say where the record is (archive, file, page or link) and on which day it was read.")

    for s in d.get("searches", []):
        in_file([s["person"]], "A search")
        if s["result"] not in ("found", "not found", "not searched"):
            bad.append(f"The search for {fam.name(s['person'])}: the result must be found, not found or not searched.")

    # Pictures: the right place, and nobody recognised by a program
    for pic in d.get("pictures", []):
        in_file(pic.get("people", []), f"Picture {pic['file']}")
        if pic.get("people") and pic.get("said_by") not in people:
            bad.append(f"Picture {pic.get('file')}: which person in the file said that this is {', '.join(fam.name(p) for p in pic['people'])}? A face is never enough.")
        bad += picture_faults(fam, pic["file"])
    for place in d.get("places", []):
        pic, what = place.get("picture"), f"Place {place.get('name')}"
        source_ok(place.get("source"), what)
        in_file(place.get("people", []), what)
        if ("lat" in place) != ("lon" in place):
            bad.append(f"{what}: 'lat' and 'lon' belong together.")
        if pic:
            bad += picture_faults(fam, pic["file"])
            if not all(k in x for x in (place, pic) for k in ("lat", "lon")):
                bad.append(f"{what}: write down where the village is and where the picture was taken (lat, lon). Villages often share a name.")
            elif km(place, pic) > 5:
                bad.append(f"{what}: the picture was taken {km(place, pic):.0f} km away. It shows another place.")

    # Questions: never about the other side of the family
    for q in d.get("questions", []):
        ask, about = q.get("ask"), q.get("about")
        if ask != "archive" and ask not in people:
            bad.append(f"Question “{q.get('text')}”: say whom to ask.")
        elif about not in people:
            bad.append(f"Question “{q.get('text')}”: say which person it is about.")
        elif ask != "archive" and about not in fam.kin(ask):
            alone = ask not in fam.parents and ask not in fam.children  # a great-aunt, for example: the file can't know her side
            (look if alone else bad).append(f"Question “{q.get('text')}”: {fam.name(about)} is not from {fam.name(ask)}'s side of the family.")

    # Archives: a fixed list, inside the limit, nothing from memory
    for oid, o in d.get("orders", {}).items():
        what, files = f"Order '{oid}'", o.get("files", [])
        in_file([x["person"] for x in [o, *files] if x.get("person")], what)
        if o.get("status", "draft") not in ("draft", "sent", "answered"):
            bad.append(f"{what}: the status must be draft, sent or answered.")
        if not any(x.get("person") for x in [o, *files]):
            bad.append(f"{what}: write down whose record it asks for ('person').")
        if not (o.get("link") and o.get("checked")):
            bad.append(f"{what}: address, hours and rules need the archive's own page and the day it was read.")
        if o.get("limit") and len(files) > o["limit"]:
            bad.append(f"{what}: {len(files)} files, but this archive takes {o['limit']} at a time.")
        bad += [f"{what}: file {f.get('ref')} does not say where its number was read." for f in files if not f.get("read_at")]
        if o.get("status") in ("sent", "answered") and o.get("sent_files") != files:
            bad.append(f"{what} was already sent. Its list of files must stay as it was; put new files into a new order.")
    return bad, look


# ---------- the family page ----------

RANK = {"known": 3, "record": 3, "likely": 2, "told": 1}


def short(date):
    """A full date becomes its year, so that the name stays large in the tree. "about 1915" stays as it is."""
    y = year(date)
    return str(y) if y and re.search(r"\d", str(date).replace(str(y), "", 1)) else date


def years(fam, p, brief=False):
    b, x = p.get("born", ""), p.get("died", "")
    if brief:
        b, x = short(b), short(x)
    if b and x and re.fullmatch(r"\d{4}", b) and re.fullmatch(r"\d{4}", x):
        return f"{b}–{x}"
    return ", ".join(t for t in (f"{fam.labels['born']} {b}" if b else "", f"{fam.labels['died']} {x}" if x else "") if t)


WORD = re.compile(r"[^\W\d_]+")
ENDINGS = """a e i o u y s n as es is us ys os ai ei oi ui au iu io ia ie ies iai iui iaus ams ems oms en ens ns em iem om owi owie ow ach ami
а е и о у ы ю я ь й ой ей ом ем ою ею ью ам ям ах ях ами ями ов ев ых ым ыми""".split()


def plain(word):
    """Without accents and capitals: Zoé and Zoe are the same name."""
    word = unicodedata.normalize("NFKD", word.casefold().translate(str.maketrans("łøđı", "lodi")))
    return "".join(c for c in word if not unicodedata.combining(c))


ENDINGS = {plain(e) for e in ENDINGS}


@functools.lru_cache(None)
def stem(name):
    short = re.sub("[aeiouy]s$", "", name) if len(name) > 4 else name
    return short if short != name else re.sub("[aeiouyаеиоуыюяьй]$", "", name)


def form_of(word, name):
    """Is this word the name, perhaps with the ending of another grammatical case (Rutos, Jonui)?"""
    if len(name) < 4:
        return word in (name, name + "s")
    return word == name or (word.startswith(stem(name)) and word[len(stem(name)):] in ENDINGS)


def close_to(word, name):
    """Less certain: short names with an ending (Onos), names that change inside (Marek, Marka; Małgorzata, Małgorzacie)."""
    if word[0] != name[0] or abs(len(word) - len(name)) > 3:
        return False
    bones = lambda w: re.sub("[aeiouyаеиоуыэюяьй]", "", w)
    return (word.startswith(stem(name)) and word[len(stem(name)):] in ENDINGS) or (len(bones(name)) > 1 and bones(word) == bones(name)) or (len(name) > 6 and word[:5] == name[:5])


OTHER_SCRIPT, NO_SPACES = "\u0590", "\u2e80"  # from here on there are no capitals to go by (Hebrew, Georgian ...), and no spaces (Chinese, Japanese ...)
NEW_NAME = set("теперь ныне мужу замужестве now married dabar teraz jetzt".split())  # "теперь Сидорова", "по мужу Сидорова"
KIN = [plain(w) for w in """brother sister son daughter uncle aunt cousin nephew niece grandson granddaughter wife husband friend neighbour neighbor
bruder schwester sohn tochter onkel tante enkel enkelin neffe nichte frau mann brolis sesuo sūnus dukra dėdė teta anūkas anūkė pusbrolis pusseserė žmona vyras
brat siostra syn córka wujek ciocia wnuk wnuczka kuzyn kuzynka żona mąż брат сестра сын дочь дядя тётя внук внучка жена муж""".split()]


class Names:
    """Finds people who must not be named, in any text. It knows words, not people, so the person still has to read the page."""

    def __init__(self, fam, hidden):
        def parts(name):  # without initials and the small words in "Jan de Vries"
            return [plain(w) for w in WORD.findall(unicodedata.normalize("NFC", name)) if len(w) > 1 and w[0].isupper()]
        self.other = {fam.name(p): [w for w in self.other_words(fam.name(p)) if w[0] >= OTHER_SCRIPT and len(w) > 1] for p in hidden}
        self.other_shown = {w for p in fam.people if p not in hidden for w in self.other_words(fam.name(p))}
        self.hidden = {fam.name(p): parts(fam.name(p)) for p in fam.people if p in hidden}  # file order: the same questions every run
        # a note in a name, "Domicele Girule (mother of Aldona)", does not make Aldona a name of the dead
        self.shown = [parts(re.split(r"[(\[,]", fam.name(p))[0]) for p in fam.people if p not in hidden]
        ends = [n[-1] for n in [*self.hidden.values(), *self.shown] if n]
        self.surname, self.common = {}, {}  # quiet: "the Falk family" is no question. common: ancestors carry it too, so only ask
        for p in hidden:
            own, dad = (parts(fam.name(x)) for x in (p, fam.parents.get(p, {}).get("father", {}).get("parent", "")))
            # the father's last word, unless the first words are alike too: then "Александра" may be her first name, written last
            same = own and dad and alike(own[-1], dad[-1]) and not (min(len(own), len(dad)) > 1 and alike(own[0], dad[0]))
            self.surname[fam.name(p)] = (own[-1], dad[-1]) if same and sum(alike(own[-1], e) for e in ends) > 2 else ()
            self.common[fam.name(p)] = bool(own) and (same or not dad) and any(n and alike(own[-1], n[-1]) for n in self.shown)

    @staticmethod
    def other_words(text):
        return [w.strip(".,;:!?()\"'“”„«»。，、：；！？") or " " for w in unicodedata.normalize("NFC", plain(text)).split()]

    def look(self, text):
        """A list of (kind, words, whom it may mean, sentence). Kinds: stop = names somebody hidden; maybe = could mean them; close = resembles them;
        name = belongs to nobody on the page and looks like a person; word = any other word with a capital letter."""
        text, out = unicodedata.normalize("NFC", text), []
        tokens, exact_shown = [*WORD.finditer(text), None], {x for name in self.shown for x in name}

        def note(kind, what, whom, m):
            start = max(text.rfind(c, 0, m.start()) for c in ".!?\n") + 1
            end = min((i for i in (text.find(c, m.end()) for c in ".!?\n") if i >= 0), default=len(text)) + 1
            out.append((kind, what, whom, text[max(start, m.start() - 60):min(end, m.end() + 60)].strip()))

        def pair(name, a, b):
            return any(form_of(a, x) and form_of(b, y) for i, x in enumerate(name) for j, y in enumerate(name) if i != j)

        if any(self.other.values()):
            there = self.other_words(text)
            for full, name in self.other.items():
                for part in name:
                    if part in there or (part[0] >= NO_SPACES and part in "".join(there)):
                        out.append(("maybe" if part in self.other_shown else "stop", part, full, text[:120]))
                    elif any(part in w for w in there) or (part[0] >= NO_SPACES and len(part) > 2 and part[1:] in "".join(there)):
                        out.append(("maybe", part, full, text[:120]))
        run = []
        for i, m in enumerate(tokens[:-1]):
            word, gap = plain(m[0]), text[tokens[i - 1].end() if i else 0:m.start()]
            follows = i > 0 and not gap.strip(" ,") and tokens[i - 1][0][0].isupper()
            if run and not (follows and "," not in gap and m[0][0].isupper()):
                run = self.close(run, note)
            if not m[0][0].isupper():
                for full, name in self.hidden.items():
                    if word in name and word not in exact_shown:
                        note("maybe", m[0], full, m)
                continue
            begins = i == 0 or bool(re.search(r"[^\w\s,()'’-]", gap))
            in_date = re.match("apr|avr|ma[jiyr]|ju[nl]|aug|jan|feb|sep|o[ck]t|nov|de[csz]", word) and (re.search(r"\d\.?\s*$", text[:m.start()]) or re.match(r"\.?\s*\d", text[m.end():]))
            known_shown = any(form_of(word, x) for name in self.shown for x in name)
            sides = [plain(t[0]) for t, space in ((tokens[i - 1] if i else None, gap), (tokens[i + 1], text[m.end():tokens[i + 1].start()] if tokens[i + 1] else "-"))
                     if t and t[0][0].isupper() and not space.strip()]
            whole_shown = any(pair(name, word, x) for name in self.shown for x in sides)
            # "О. П. Иванова", "Иванова О.": the single letters standing beside the word
            beside = re.search(r"(?:\b[^\W\d_]\. ?)*$", text[max(0, m.start() - 12):m.start()])[0] + re.match(r"(?: [^\W\d_]\.)*", text[m.end():])[0]
            initials = [plain(c) for c in re.findall(r"[^\W\d_]", beside) if c.isupper()]
            hit = False
            for full, name in self.hidden.items():
                if follows and pair(name, plain(tokens[i - 1][0]), word) and not any(pair(x, plain(tokens[i - 1][0]), word) for x in self.shown):
                    note("maybe" if "," in gap else "stop", f"{tokens[i - 1][0]} {m[0]}", full, m)
                if not any(form_of(word, x) for x in name):  # every word counts: papers put the surname first
                    if not known_shown and any(close_to(word, x) for x in name):
                        note("close", m[0], full, m)
                    continue
                hit = True
                if any(x.startswith(c) for c in initials for x in name if not form_of(word, x)):
                    note("maybe", " ".join([*beside.split(), m[0]]), full, m)
                if whole_shown and not any(pair(name, word, x) for x in sides):
                    continue  # with its neighbour this is an ancestor's full name, and not this person's
                only_family = self.common[full] and form_of(word, name[-1])
                if in_date or (begins and word in ("will", "may")):
                    note("maybe", m[0], full, m)
                elif word in name and word not in exact_shown:
                    note("maybe" if only_family else "stop", m[0], full, m)
                elif not known_shown:
                    note("maybe" if begins or only_family else "stop", m[0], full, m)
                elif any(pair(name, word, x) for x in sides) or (not whole_shown and not any(form_of(word, x) for x in self.surname[full])):  # both full names fit: ask
                    note("maybe", m[0], full, m)
            kin = i > 0 and any(form_of(plain(tokens[i - 1][0]), k) for k in KIN)
            run.append((m, not hit and not known_shown, kin, i > 0 and plain(tokens[i - 1][0]) in NEW_NAME))
        self.close(run, note)
        return list(dict.fromkeys(out))

    @staticmethod
    def close(run, note):
        """A run is a row of words with capital letters, such as a full name."""
        if any(new for _, new, _, _ in run):
            married = any(new and renamed for _, new, _, renamed in run)
            note("name" if married or len(run) > 1 or run[0][2] else "word", " ".join(r[0][0] for r in run), "a married name" if married else "", run[0][0])
        return []


def all_texts(value):
    if isinstance(value, str):
        if not value.startswith("data:"):
            yield value
    elif isinstance(value, (dict, list)):
        for v in value.values() if isinstance(value, dict) else value:
            yield from all_texts(v)


def picture_faults(fam, file):
    """The page carries its pictures inside, so nothing else may get in: no other file, and no hidden note of who, where and when."""
    path = (fam.folder / file).resolve()
    if fam.folder not in path.parents or not path.is_file():
        return [f"Picture {file} is missing in the folder."]
    data, i, clean = path.read_bytes(), 2, False
    if data.startswith(b"\xff\xd8") and len(data) < 3_000_000:
        while i + 4 < len(data) and data[i] == 0xFF:
            mark, body = data[i + 1], data[i + 4:i + 2 + int.from_bytes(data[i + 2:i + 4], "big")]
            i += 4 + len(body)
            if mark == 0xDA:  # the picture itself: the next mark has to be the end of the file
                end = re.compile(rb"\xff[^\x00\xd0-\xd7\xff]").search(data, i)
                clean = bool(end) and end[0] == b"\xff\xd9" and end.end() == len(data)
                break
            tables = mark in (0xC0, 0xC1, 0xC2, 0xC4, 0xDB, 0xDD)
            if not (tables or (mark == 0xE0 and body.startswith(b"JFIF") and len(body) == 14) or (mark == 0xE2 and body.startswith(b"ICC_PROFILE"))):
                break  # a comment, or place, time, camera, caption
    return [] if clean else [f"Picture {file} is too large, no JPEG, or carries hidden data such as the place where it was taken. Make a small copy with strips.py --small, and use that."]


def picture(fam, file):
    return f"data:image/jpeg;base64,{base64.b64encode((fam.folder / file).read_bytes()).decode()}"


def model(fam, share=False):
    """What the page shows. All decisions are made here; the template only draws."""
    L, d = fam.labels, fam.data
    hidden = fam.hidden(share)
    names = Names(fam, hidden)

    def shown(item):
        """In the version for sharing, what belongs to the living alone stays out: their home, their story."""
        ids = item.get("people")
        return not share or (item.get("share") is not False and not (ids and set(ids) <= hidden))

    dropped = []  # said aloud by say_names: nothing goes missing without a word

    def safe(value):
        if value and any(x[0] == "stop" for x in names.look(value)):
            dropped.append(value)
            return ""
        return value or ""

    def who(pid):
        return fam.name(pid) if pid in fam.people and pid not in hidden else L["relative"]

    def call_line(cid, minutes):
        return f"{who(fam.calls[cid]['with'])}, {L['call']} {fam.calls[cid].get('date', '')}, {minutes}"

    def source(ref, says=""):
        if ref == "own" or not ref:
            return L["known"]
        cid, _, n = ref.partition("#")
        if cid in fam.calls:
            claim = fam.claims[cid][n]
            heard = f"“{claim['says']}”"
            said_there = "" if share else safe(f"{claim['fixed']} ({L['heard']} {heard})" if claim.get("fixed") else heard)  # a living person's words stay at home
            return call_line(cid, claim["at"]) + (f": {said_there}" if said_there else "")
        s = fam.sources[ref]
        if share and s.get("share") is False:
            return L["private"]
        without_title = ", ".join(t for t in (who(s.get("who")), s.get("date")) if t) if s["kind"] == "told" else L["a_" + s["kind"]]
        line = ". ".join(t for t in (safe(s.get("title")), safe(s.get("where"))) if t) or without_title
        return line + (f": “{says}”" if safe(says) else "")

    def told_where(refs):
        """The sources of a story. Its text is already in the teller's words, so only the minutes are named."""
        minutes = {}
        for ref in refs:
            cid, _, n = ref.partition("#")
            minutes.setdefault(cid if cid in fam.calls else ref, []).append(fam.claims[cid][n]["at"] if cid in fam.calls else "")
        return [call_line(ref, ", ".join(at)) if ref in fam.calls else source(ref) for ref, at in minutes.items()]

    tree = fam.generations()
    numbers = {}
    for n in sorted(tree):
        numbers.setdefault(tree[n], n)

    def weakest(n):
        """The least certain step between this ancestor and the start: (rank, child, parent)."""
        steps = []
        while n > 1:
            child = tree[n // 2]
            link = fam.parents[child]["mother" if n % 2 else "father"]
            steps.append((RANK.get(link.get("sure"), 0), child, tree[n]))
            n //= 2
        return min(steps, key=lambda s: s[0]) if steps else (3, None, None)

    people = {}
    for pid, p in fam.people.items():
        if pid in hidden:
            people[pid] = {"name": L["living"] if fam.living(pid) else L["private"], "years": "", "hidden": True, "generation": numbers[pid].bit_length() - 1 if pid in numbers else None}
            continue
        n = numbers.get(pid)
        card = {"name": p["name"], "years": years(fam, p), "brief": years(fam, p, True), "generation": n.bit_length() - 1 if n else None, "why": []}
        facts = [f for f in d.get("facts", []) if f["person"] == pid and shown(f)]
        came_from = [r for r in p.get("years_from", []) if r not in [f.get("source") for f in facts]]
        if n and n > 1:
            link = fam.parents[tree[n // 2]]["mother" if n % 2 else "father"]
            rank, c, q = weakest(n)
            card.update(sure=L[link["sure"]], child=tree[n // 2], why=[source(link.get("source"), link.get("says", "") if shown(link) else "")])
            came_from = [r for r in came_from if r != link.get("source")]
            if link["sure"] == "likely":
                card["fits"] = ", ".join(L["fit_words"].get(f, f) for f in link["fits"])
                card["against"] = link["against"] if shown(link) else ""
            if rank < 3 and q != pid:
                card["weakest"] = " → ".join(L["living"] if x in hidden else fam.name(x) for x in (q, c))
        card["why"] += [source(r) for r in came_from]
        card["facts"] = [{"text": f["text"], "source": source(f.get("source"))} for f in facts]
        card["parents"] = [l["parent"] for l in fam.parents.get(pid, {}).values()]
        card["pictures"] = [{"src": picture(fam, x["file"]), "caption": " · ".join(t for t in (x.get("caption"), x.get("credit")) if t)}
                            for x in d.get("pictures", []) if pid in x.get("people", []) and shown(x) and not hidden & set(x["people"])]
        people[pid] = card

    stories = [{"title": x["title"], "text": x["text"], "people": [p for p in x.get("people", []) if p not in hidden], "sources": told_where(x["sources"])}
               for x in d.get("stories", []) if shown(x)]
    places = [{"name": p["name"], "then": p.get("then", ""), "text": p.get("text", ""),
               "people": [x for x in p.get("people", []) if x not in hidden], "source": source(p.get("source")),
               "map": f"https://www.openstreetmap.org/?mlat={p['lat']}&mlon={p['lon']}#map=12/{p['lat']}/{p['lon']}" if "lat" in p else "",
               "picture": {"src": picture(fam, p["picture"]["file"]), "caption": " · ".join(t for t in (p["picture"].get("caption"), p["picture"].get("credit")) if t)}
               if p.get("picture") else None} for p in d.get("places", []) if shown(p)]
    questions = [] if share else [{"text": q["text"], "about": q["about"], "ask": q["ask"], "who": L["archive"] if q["ask"] == "archive" else f"{L['ask']}: {who(q['ask'])}"}
                                  for q in d.get("questions", []) if not q.get("answer")]
    return {"title": d.get("title", ""), "language": d.get("language", "en"), "labels": L, "invented": bool(d.get("invented")), "share": share,
            "start": fam.start, "tree": {str(n): p for n, p in tree.items()}, "pale": [n for n in tree if weakest(n)[0] < 3], "people": people,
            "stories": stories, "places": places, "questions": questions,
            "left_out": [x.get("title") or x.get("name") for x in d.get("stories", []) + d.get("places", []) if not shown(x)], "dropped": dropped, "updated": datetime.date.today().isoformat()}


def without_ids(m):
    """The ids in family.json are often first names. The page gets numbers instead, so that hidden people stay hidden."""
    new = {pid: f"p{i}" for i, pid in enumerate(m["people"], 1)}
    for card in m["people"].values():
        if card.get("child"):
            card["child"] = new[card["child"]]
        card["parents"] = [new[p] for p in card.get("parents", [])]
    for part in m["stories"] + m["places"]:
        part["people"] = [new[p] for p in part["people"]]
    for q in m["questions"]:
        q.update(about=new[q["about"]], ask="")
    return {**m, "start": new[m["start"]], "tree": {n: new[p] for n, p in m["tree"].items()}, "people": {new[p]: card for p, card in m["people"].items()}}


def names_on(fam, m, share):
    """Reads every text of the finished page. Returns {"stop": lines, "maybe": lines, "name": lines, "word": words}."""
    names, texts = Names(fam, fam.hidden(share)), list(all_texts({**m, "labels": fam.data.get("labels", {})}))
    everyday = {plain(w) for t in all_texts(fam.labels) for w in WORD.findall(t)} | {plain(w) for t in texts for w in WORD.findall(t) if w[0].islower()}
    out, seen = {k: [] for k in ("stop", "maybe", "name", "word")}, set()
    born = [(fam.name(p), fam.people[p].get("born", "")) for p in fam.hidden(share)]
    for t in dict.fromkeys(texts):
        out["stop"] += [f"“{t[:80]}” has {date}, the birth date of {who}" for who, text in born if (date := birth_date_in(text, t))]
        for kind, what, whom, sentence in names.look(t):
            if kind in ("word", "close") and all(plain(w) in everyday for w in WORD.findall(what)):
                continue
            kind = "maybe" if kind == "close" else kind
            if kind in ("name", "maybe"):
                key = what if kind == "name" else (what, sentence)
                if key in seen:
                    continue  # once is enough to ask about it
                seen.add(key)
            out[kind].append(what if kind == "word" else f"“{sentence}” names {whom}" if kind == "stop" else f"{what}: “{sentence}”" + (f" Is this {whom}?" if whom else ""))
    out["maybe"] += [f"{full} is also the name of somebody who is hidden." for full, name in names.hidden.items() if sorted(name) in map(sorted, names.shown)]
    out["name"].sort(key=lambda line: not any(form_of(plain(w), k) for w in WORD.findall(line) for k in KIN))  # "his brother Antanas" first
    return {k: list(dict.fromkeys(v)) for k, v in out.items()}


def say_names(found, share, left_out=(), dropped=()):
    """Stops a version for sharing that names a living person, and lists what only a person can judge."""
    if share and found["stop"]:
        raise Problem("\n".join(f"PUT RIGHT: {line}, who may be living or is marked as private. Write it without the name or the date, or add \"share\": false to it. If the word is no name here, take another word (farmer instead of Bauer)." for line in found["stop"]))
    for line in found["stop"]:
        print(f"LOOK AGAIN: {line}, who has not said yes to being on the page.")
    if dropped:
        print("Left out, because it may name somebody hidden:", *dict.fromkeys(dropped), sep="\n- ")
    if share:
        if left_out:
            print("Left out of this version:", ", ".join(left_out))
        if found["maybe"] or found["name"]:
            print("READ THESE: is one of them a living person?", *found["maybe"], *found["name"], sep="\n- ")
        print("Other words with a capital letter:", ", ".join(found["word"]) or "none")


def write_page(fam, share=False):
    m = without_ids(model(fam, share))
    left_out, dropped = m.pop("left_out"), m.pop("dropped")
    say_names(names_on(fam, m, share), share, left_out, dropped)  # numbers instead of ids by now: an id is often a first name
    text = (KIT / "templates" / "family-page.html").read_text(encoding="utf-8")
    data = json.dumps(m, ensure_ascii=False).replace("<", "\\u003c")
    text = text.replace("__LANG__", html.escape(m["language"], quote=True)).replace("__TITLE__", html.escape(m["title"])).replace("__DATA__", data)
    out = fam.folder / (SHARE_PAGE if share else "Family page.html")
    out.write_text(text, encoding="utf-8")
    if not fam.data.get("invented"):
        backup = fam.folder / "backup"
        backup.mkdir(exist_ok=True)
        shutil.copy2(fam.folder / "family.json", backup / f"family {datetime.datetime.now():%Y-%m-%d %H%M}.json")
    return out


# ---------- GEDCOM: a file for other genealogy programs ----------

GED_MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
ROUGH = {"": "", "about": "ABT ", "abt": "ABT ", "circa": "ABT ", "ca.": "ABT ", "around": "ABT ", "около": "ABT ", "примерно": "ABT ",
         "after": "AFT ", "после": "AFT ", "before": "BEF ", "до": "BEF "}


def ged_date(text):
    """The date as GEDCOM writes it. What can't be read stays in the family's own words: no precision is invented."""
    day = day_of(text)
    if day and not no_such_day(day):
        return f"{day[2]} {GED_MONTHS[day[1] - 1]} {day[0]}"
    said = str(text).strip().casefold()
    m = re.fullmatch(r"(?:(\S+) )?(\d{4})( ?\?)?", said)
    if m and (m[1] or "") in ROUGH:
        return (ROUGH[m[1] or ""] or ("ABT " if m[3] else "")) + m[2]
    m = re.fullmatch(r"(?:between|между) (\d{4}) (?:and|и) (\d{4})", said)
    return f"BET {m[1]} AND {m[2]}" if m else f"({str(text).strip()})"


PATRONYMIC = set("кызы уулу оглы қызы ұлы kyzy uulu ogly oglu qyzy uly".split())  # "daughter of", "son of"


def ged_name(name):
    """shortcut: the last word is the surname, or all from the first small word on ("Jan de Vries"). family.json keeps the surname last."""
    parts = name.replace("/", " ").split()
    if len(parts) < 2 or PATRONYMIC & {w.casefold() for w in parts}:
        return " ".join(parts)  # "Айгүл Серік қызы" has no surname to mark
    cut = next((i for i in range(1, len(parts)) if parts[i][0].islower()), len(parts) - 1)
    return f"{' '.join(parts[:cut])} /{' '.join(parts[cut:])}/"


def ged_lines(level, tag, text):
    """One value as GEDCOM lines: a new line is CONT, a long one goes on as CONC, cut inside a word so that no space gets lost."""
    out = []
    for i, line in enumerate(str(text).splitlines() or [""]):
        head = f"{level} {tag}" if not i else f"{level + 1} CONT"
        while len(line) > 100:  # 255 is the limit, and every @ is written twice
            cut = 100
            while cut > 1 and " " in line[cut - 1:cut + 1]:
                cut -= 1
            out.append(f"{head} {line[:cut]}")
            head, line = f"{level + 1} CONC", line[cut:]
        out.append(f"{head} {line}")
    return [x.replace("@", "@@") for x in out]


def write_gedcom(fam, share=True):
    """One .ged file. Who is hidden, and what is left out, is decided by model(), exactly as for the page."""
    m = model(fam, share)
    L, cards = m["labels"], m["people"]
    boxes = set(m["tree"].values())  # a hidden person is in the file only where the page shows a box for them
    ids = {p: f"@I{i}@" for i, p in enumerate((p for p in cards if p in boxes or not cards[p].get("hidden")), 1)}
    families, sex, texts = {}, {}, []  # texts: every word of the family that goes into the file, for the search for living people
    for child, links in fam.parents.items():
        parents = {role: link for role, link in links.items() if link["parent"] in ids}
        if child not in ids or not parents:
            continue
        key = tuple(parents.get(role, {}).get("parent") for role in ("father", "mother"))
        kids, notes = families.setdefault(key, ([], []))
        kids.append(child)
        for role, link in parents.items():
            sex[link["parent"]] = "M" if role == "father" else "F"
            note = f"{cards[link['parent']]['name']}: {L[link['sure']]}"
            if note not in notes:
                notes.append(note)
                texts.append(note)
    family_ids = {key: f"@F{i}@" for i, key in enumerate(families, 1)}
    head_note = [L["invented"]] * m["invented"] + [L["own_file"]] * (not share)  # a header takes one NOTE
    out = ["0 HEAD", "1 SOUR ASKGRANDMAFIRST", "2 NAME Ask Grandma First", "1 SUBM @U1@", "1 GEDC", "2 VERS 5.5.1", "2 FORM LINEAGE-LINKED", "1 CHAR UTF-8",
           *(ged_lines(1, "NOTE", "\n".join(head_note)) if head_note else []), "0 @U1@ SUBM", "1 NAME Family"]
    for pid, xref in ids.items():
        card, p = cards[pid], fam.people[pid]
        hidden = card.get("hidden")
        out += [f"0 {xref} INDI", f"1 NAME {card['name'] if hidden else ged_name(card['name'])}", *([f"1 SEX {sex[pid]}"] if pid in sex else [])]
        if not hidden:
            texts.append(p["name"])
            if p.get("born"):
                out += ["1 BIRT", *ged_lines(2, "DATE", ged_date(p["born"]))]
                texts.append(p["born"])
            if not fam.living(pid):  # without DEAT another program takes them for living
                out += ["1 DEAT", *ged_lines(2, "DATE", ged_date(p["died"]))] if p.get("died") else ["1 DEAT Y"]
                texts.append(p.get("died", ""))
            notes = [f"{L['why']}: {w}" for w in card.get("why", [])] + [f"{L[k]}: {card[k]}" for k in ("fits", "against") if card.get(k)]
            notes += [f"{f['text']} ({f['source']})" for f in card.get("facts", [])]
            texts += notes
            out += [line for note in notes for line in ged_lines(1, "NOTE", note)]
        out += [f"1 FAMS {family_ids[key]}" for key in families if pid in key]
        out += [f"1 FAMC {family_ids[key]}" for key, (kids, _) in families.items() if pid in kids]
    for key, (kids, notes) in families.items():
        out += [f"0 {family_ids[key]} FAM", *(f"1 {tag} {ids[p]}" for tag, p in zip(("HUSB", "WIFE"), key) if p), *(f"1 CHIL {ids[c]}" for c in kids)]
        out += [line for note in notes for line in ged_lines(1, "NOTE", note)]
    say_names(names_on(fam, {"gedcom": texts}, share), share, dropped=m["dropped"])  # stops before anything is written
    path = fam.folder / (SHARE_TREE if share else "Family tree, only for me.ged")
    path.write_text("\n".join([*out, "0 TRLR"]) + "\n", encoding="utf-8")
    return path


# ---------- paper: question sheet and visit sheet ----------

def paper(fam, name, title, body):
    css = """body{font:15pt/1.45 Georgia,serif;color:#1d1b18;max-width:180mm;margin:12mm auto;padding:0 6mm}h1{font-size:22pt;font-weight:500;margin:0 0 6mm}
p,li{margin:0 0 3mm}ol{padding-left:9mm}ol.q li{margin:0 0 13mm;break-inside:avoid}.s{font:10.5pt/1.45 -apple-system,"Segoe UI",Arial,sans-serif}
table{border-collapse:collapse;width:100%;margin:4mm 0}td,th{border-bottom:1px solid #cfc8ba;text-align:left;vertical-align:top;padding:1.6mm 3mm 1.6mm 0;font-weight:400}td:first-child{white-space:nowrap}
th{color:#6d675d}.small h1{font-size:17pt;margin-bottom:3mm}@page{size:A4;margin:12mm}@media print{body{margin:0;padding:0;max-width:none}}"""
    out = fam.folder / (re.sub(r'[\\/:*?"<>|]', " ", name).strip() + ".html")
    out.write_text(f'<!doctype html><html lang="{html.escape(fam.data.get("language", "en"), quote=True)}"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
                   f"<style>{css}</style></head>{body}</html>", encoding="utf-8")
    return out


def sheet(fam, pid):
    if pid not in fam.people:
        raise Problem(f"'{pid}' is not in the file.")
    L, e = fam.labels, html.escape
    todo = [q for q in fam.data.get("questions", []) if q.get("ask") == pid and not q.get("answer")]
    if not todo:
        raise Problem(f"There are no open questions for {fam.name(pid)}.")
    if len(todo) > 12:
        raise Problem(f"{len(todo)} questions for {fam.name(pid)} are too many for one talk. Keep the twelve best ones, the most important first.")
    title = L["sheet_title"].replace("{name}", fam.name(pid))
    items = "".join(f"<li>{e(q['text'])}</li>" for q in todo)
    return paper(fam, f"Questions for {fam.name(pid)}", title,
                 f'<body><h1>{e(title)}</h1><p class="s">{e(L["sheet_open"])}</p><ol class="q">{items}</ol><p class="s">{e(L["sheet_close"])}</p></body>')


def visit(fam, oid):
    o, L, e = fam.data.get("orders", {}).get(oid), fam.labels, html.escape
    if not o:
        raise Problem(f"There is no order '{oid}' in the file.")
    rows = [(L["visit_when"], o.get("day")), (L["visit_where"], o.get("address")), (L["visit_open"], o.get("open")), (L["visit_phone"], o.get("phone")),
            (L["visit_bring"], ", ".join(o.get("bring", []))), (L["visit_papers"], ", ".join(o.get("papers", [])))]
    head = "".join(f"<tr><th>{e(a)}</th><td>{e(str(b))}</td></tr>" for a, b in rows if b)
    files = "".join(f"<tr><td>{e(str(f['ref']))}</td><td>{e(f.get('what', ''))}</td><td>{e(f.get('why', ''))}</td><td>☐</td></tr>" for f in o.get("files", []))
    how = f'<p>{e(L["visit_photo"])}</p><ol>{"".join(f"<li>{e(t)}</li>" for t in L["visit_steps"])}</ol>' if o.get("photos", True) else f'<p>{e(L["visit_no_photo"])}</p>'
    return paper(fam, f"Visit {o.get('archive', oid)}", o.get("archive", oid),
                 f'<body class="s small"><h1>{e(o.get("archive", oid))}</h1><table>{head}</table><table><tr><th>{e(L["visit_file"])}</th><th>{e(L["visit_what"])}</th>'
                 f'<th>{e(L["visit_why"])}</th><th>{e(L["visit_done"])}</th></tr>{files}</table>{how}'
                 f'<p>{e(L["visit_checked"])}: {e(o.get("link", ""))} ({e(o.get("checked", ""))})</p></body>')


# ---------- the one next step ----------

AUDIO = {".m4a", ".mp3", ".wav", ".aac", ".ogg", ".opus", ".flac", ".mp4", ".amr", ".3gp", ".webm"}


def next_steps(fam):
    """Yields (skill, sentence), the nearest step first. There is always at least one."""
    d = fam.data
    if fam.start not in fam.people:
        yield "start", "Answer the five questions about you and your family."
        return
    for cid, call in fam.calls.items():
        where, who = fam.folder / call.get("folder", ""), fam.name(call.get("with"))
        if not (where / "compared.md").exists():
            if where.is_dir() and any(f.suffix.lower() in AUDIO for f in where.iterdir()):
                yield "call", f"Turn the recording of the call with {who} into text."
            else:
                yield "call", f"Put the recording of the call with {who} into the folder “{call.get('folder')}”. Is there none? Then write the talk down as a source of the kind 'told', and take the call out."
            continue
        if not fam.claims[cid]:
            yield "call", f"Make the list of what {who} said."
        waiting = sum(c.get("answer") == "waiting" for c in fam.claims[cid].values())
        if waiting:
            yield "call", f"Check what {who} said: {waiting} lines are waiting for your “right” or “wrong”."
    orders = d.get("orders", {})
    for o in orders.values():
        if o.get("status", "draft") == "draft":
            yield "archive", f"Read the letter or order to {o.get('archive')} and decide whether it goes out."
    for q in d.get("questions", []):
        if q.get("ask") == fam.start and not q.get("answer"):
            yield "start", f"Look at home: {q.get('text')}"
    called = {c.get("with") for c in fam.calls.values()} | {s.get("who") for s in fam.sources.values() if s.get("kind") == "told"}
    for pid in d.get("can_ask", []):
        if pid not in called:
            yield "call", f"Call or visit {fam.name(pid)}. This cannot wait as long as an archive can."
    tree = fam.generations()
    results = {}
    for x in d.get("searches", []):
        results.setdefault(x["person"], set()).add(x["result"])
    asked = {x.get("person") for o in orders.values() for x in [o, *o.get("files", [])]}
    weak = [tree[n // 2] for n in sorted(tree) if n > 1 and RANK.get(fam.parents[tree[n // 2]]["mother" if n % 2 else "father"].get("sure"), 0) < 3]
    missing = [tree[n] for n in sorted(tree) if len(fam.parents.get(tree[n], {})) < 2]
    for child in dict.fromkeys(weak):
        when, name = years(fam, fam.people[child]), fam.name(child)
        when, done = f" ({when})" if when else "", results.get(child, set())
        if "found" in done and any(fam.sources.get(l.get("source"), {}).get("kind") in ("record", "paper") for l in fam.parents[child].values()):
            continue  # already read: it names nobody, or only one parent
        if "found" in done:
            yield "search", f"Read the record of {name} that was found, and write down what it says about the parents."
        elif "not found" in done:
            continue
        elif fam.living(child):
            yield "search", f"Ask {name} for their birth certificate{when}. It names both parents."
        else:
            yield "search", f"Look for a record of {name}{when} that names the parents: birth, wedding or death."
    for child in dict.fromkeys(weak):
        if "not found" in results.get(child, ()) and child not in asked and not fam.living(child):
            yield "archive", f"Ask an archive for a record of {fam.name(child)} that names the parents."
    for pid in dict.fromkeys(missing):
        if not results.get(pid, set()) & {"found", "not found"} and (pid != fam.start or not fam.parents.get(pid)):
            yield ("call", f"Ask {fam.name(pid)} who their parents were.") if fam.living(pid) and pid != fam.start else ("search", f"Find the parents of {fam.name(pid)}.")
    yield "page", "Read the family page, then share it with the family."


# ---------- commands ----------

def new(folder):
    folder = Path(folder).expanduser().resolve()
    repo = inside_repo(folder)
    if repo:
        raise Problem(f"{folder} is inside a code folder ({repo}). Choose another place, so that your family can never be uploaded by accident.")
    if (folder / "family.json").exists():
        raise Problem(f"There is already a family in {folder}. Nothing was changed.")
    for sub in ("calls", "records", "letters", "pictures", "backup"):
        (folder / sub).mkdir(parents=True, exist_ok=True)
    empty = {"title": "", "language": "en", "start": "", "living_ok": [], "can_ask": [], "people": {}, "links": [], "facts": [], "stories": [],
             "places": [], "pictures": [], "questions": [], "sources": {}, "calls": {}, "searches": [], "orders": {}, "labels": {}}
    save(folder / "family.json", empty)
    return folder


def save(path, data):
    part = Path(str(path) + ".part")
    part.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    os.replace(part, path)


def checked(fam):
    bad, look = check(fam)
    for line in bad:
        print("PUT RIGHT:", line)
    for line in look:
        print("LOOK AGAIN:", line)
    if bad:
        raise Problem(f"{len(bad)} to put right first. Nothing was built.")


def build_shared(command, folder, share):
    """The page or the GEDCOM file. After a stop, the shared file of an earlier run still looks ready to send: say so."""
    try:
        fam = Family(folder)
        checked(fam)
        return (write_page if command == "page" else write_gedcom)(fam, share)
    except Problem as e:
        old = Path(folder).expanduser().resolve() / (SHARE_PAGE if command == "page" else SHARE_TREE)
        if share and old.exists():
            raise Problem(f"{e}\nDO NOT SEND “{old.name}”: it is still in the folder from an earlier run and does not have your last changes.")
        raise


def main(args):
    if len(args) < 2 or args[0] not in ("new", "check", "next", "page", "gedcom", "sheet", "visit", "sent"):
        print(__doc__)
        return 2
    command, folder, rest = args[0], args[1], args[2:]
    if command == "new":
        print("Made", new(folder))
        return 0
    if command in ("page", "gedcom"):
        share = "--share" in rest if command == "page" else "--own" not in rest
        print("Built", build_shared(command, folder, share))
        if command == "gedcom":
            print("Read every line first, then send it: the program knows words, not people." if share else "This copy names the living people who said yes. Keep it at home.")
        return 0
    fam = Family(folder)
    if command == "next":
        first, *others = next_steps(fam)
        print(f"{first[1]}\n(skill: {first[0]})")
        if others:
            print(f"If that has to wait: {others[0][1]}\n(skill: {others[0][0]})")
        waiting = [f"{o.get('archive')} since {o.get('sent')}" for o in fam.data.get("orders", {}).values() if o.get("status") == "sent"]
        if waiting:
            print("Waiting for an answer:", "; ".join(waiting))
        return 0
    if command == "check":
        checked(fam)
        print("Everything is in order.")
        return 0
    if not rest:
        raise Problem("Say for whom or for which order.")
    if command == "sent":
        o = fam.data.get("orders", {}).get(rest[0])
        if not o:
            raise Problem(f"There is no order '{rest[0]}' in the file.")
        checked(fam)
        o.update(status="sent", sent=datetime.date.today().isoformat(), sent_files=o.get("files", []))
        save(fam.folder / "family.json", fam.data)
        print("Noted as sent. The list of files is fixed now.")
        return 0
    checked(fam)
    print("Built", (sheet if command == "sheet" else visit)(fam, rest[0]))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # Windows consoles
    try:
        sys.exit(main(sys.argv[1:]))
    except Problem as e:
        print(e, file=sys.stderr)
        sys.exit(1)
