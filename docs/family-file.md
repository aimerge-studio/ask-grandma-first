# The file family.json

One file holds the whole family. `example/family.json` is a complete one, with an invented family. Leave a field out when you have nothing for it; don't write `null` or "unknown".

| Part | What it holds |
|---|---|
| `title`, `language` | "Falk and Zielny family", "en" |
| `start` | the id of the person in the middle of the tree |
| `people` | `"id": {"name", "born", "died", "years_from", "living"}`. Dates are text: "1915", "about 1915", "19 May 1927" ("19 мая 1927", "19.05.1927" and "1927-05-19" work too). `check` stops at a day that does not exist, a date in the future and a death before the birth, and asks when two people with one name were born in the same year. `name`: first names and then the surname, last also when papers put it first ("Ivanova Olga" in a paper is "Olga Ivanova" here), nothing else (no "Grandma", no remark in brackets). A woman carries the surname she was born with. `years_from`: the list of sources for the years, `["own"]` when the person knows them first-hand. `living` is only needed when the program judges it wrongly: without a year of death everybody born in the last 110 years counts as living, and a rough birth year counts ten years later |
| `living_ok` | ids of living people who may appear on the page, because the person said yes |
| `can_ask` | ids of older relatives who can and want to be asked, the most urgent first. Take out who does not |
| `links` | one step from a child to a parent, see below |
| `facts` | `{"person", "text", "source"}`: one sentence each |
| `stories` | `{"title", "text", "people", "sources": [...]}`: in the words of the person who told it |
| `places` | `{"name", "then", "lat", "lon", "text", "people", "source", "picture"}`. `then`: country and parish at that time. `picture`: `{"file", "caption", "credit", "lat", "lon"}` with the spot where it was taken |
| `pictures` | `{"file", "caption", "credit", "people", "said_by"}`. `said_by`: the id of the person who recognised them. Every picture on the page has to be a small copy made with `strips.py PHOTO --small`: that takes out the hidden data (place, time, camera) |
| `questions` | `{"text", "about", "ask", "answer"}`. `ask` is the id of a relative, `"archive"`, or the id of `start` for something to look up at home. A question with an `answer` is closed |
| `sources` | `"id": {"kind", "title", "where", "seen", "who", "date"}`. Kinds: `record` (archive or register: needs `where` and `seen`), `paper` (at home), `told` (said without a recording: `who`, the id of that person, and `date`). A tree that somebody made is not a source, only a hint |
| `calls` | `"id": {"with", "date", "folder"}` |
| `searches` | `{"person", "what", "where", "years", "date", "result", "note"}`. `result`: found (a record that names the parents), not found, not searched. `person` is the child whose parents you are looking for |
| `orders` | letters and visits, see below |
| `labels` | every word of the page, when the family does not read English or Russian (Russian is ready: `"language": "ru"`, see `templates/labels.ru.json`). The list is `LABELS` at the top of `scripts/family.py`; in `fit_words` only the right side is translated |

`"share": false` keeps a person, step, fact, story, place, picture or source out of the version for sharing. That version also leaves out every living person, everything they said word for word, and each story and place that belongs only to living people.

## A step from a child to a parent

```json
{"child": "aldona", "parent": "bronius", "role": "father", "sure": "told", "source": "aldona-call#3"}
```

| `sure` | When | Also needed |
|---|---|---|
| `known` | your own parents, grandparents and children | `"source": "own"` |
| `record` | a record or paper names this parent | `says`: the words in the record |
| `likely` | not named, but the details fit | `fits`: at least two of place, age, husband or wife, parent, child, brother or sister, work, neighbour, date; `against`: what speaks against it, or "nothing found" |
| `told` | the family says so | a confirmed line of a call, or a `told` source |

Everybody has one father and one mother here. If somebody was adopted, ask the person which line they want to see in the tree, and tell the other one in a story.

One step that is not proven makes everybody behind it uncertain. The page shows them paler by itself.

## A call

The folder of a call holds the recording, `first.json`, `second.json`, `compared.md` and `claims.json`:

```json
[{"n": 3, "at": "00:20", "says": "Bronius Salna.", "means": "Bronius Salna was Aldona's father", "answer": "right"}]
```

`says` must be exactly in one of the two transcripts at that minute. `answer`: waiting, right, wrong, not sure. If the programs heard a word wrongly, `says` stays as it was, and `fixed` holds the same words put right ("It was the ferry house in Miglupis" for "It was the fairy house in Maglupus"). The page shows both. The source of line 3 is `aldona-call#3`, and it works only when the answer is right.

## An order to an archive

```json
"orders": {"state-archive": {"archive": "Invented State Archive", "status": "draft", "limit": 10,
  "link": "https://…", "checked": "2026-12-29", "address": "…", "open": "…", "phone": "…", "day": "…", "bring": ["ID"], "papers": ["order form"], "photos": true, "person": "domicele",
  "files": [{"ref": "12 / 1 / 345", "what": "births 1912", "why": "Domicele Girule and her parents", "person": "domicele", "read_at": "https://…"}]}}
```

`link` and `checked`: the archive's own page with address, hours and rules, and the day you read it. `read_at`: where you read this file number. `person`: whose record you ask for, at the order or at each file. When a letter asks for a search and has no file number, `files` stays empty. `photos`: false where own pictures are forbidden. `status`: draft, sent, answered. After it went out, run `family.py sent`: the list of files is fixed from then on.
