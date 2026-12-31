# Ask Grandma First

**A family history kit for people who have hardly used AI.** It leads you one step at a time: from what you know, to a call with your grandmother, to old records and archives, and to one clear page with your whole family on it.

[По-русски](README.ru.md)

![A fan with Mia in the middle and her ancestors in rings around her. Paler fields are not proven yet, question marks are still to be found.](example/family-page.png)

*The family in this picture is invented.*

## Start

You need a computer (Mac, Windows or Linux) and [Claude Code](https://code.claude.com/docs/en/quickstart) with a paid plan, from $20 a month ([prices](https://claude.com/pricing), checked 30 December 2026). Never used a terminal? [This guide](https://code.claude.com/docs/en/terminal-guide) shows how to open one and paste a line.

**1. Install.** Open a terminal and paste this line:

```
claude plugin install ask-grandma-first --marketplace aimerge-studio/ask-grandma-first
```

If it says that it does not know `--marketplace`, run `claude update` first.

**2. Type `claude`, then write one sentence:**

> Help me find my family.

**3. Answer five short questions.** "I don't know" is a good answer. After that you see your first family page, and Claude tells you the one next step. Next week you write "Go on with my family", and it knows where you stopped.

Write in your own language. The family page and the question sheet are ready in English and Russian; for any other language Claude translates them.

## What happens then

1. **You call the oldest relative.** You get a sheet with at most twelve questions, in large print, about their own side of the family.
2. **The recording becomes text, twice.** Two programs listen separately on your computer. Where they disagree, you see it. Sometimes both are wrong: in the example, Grandma says "ferry house" and both hear "fairy house". So you say "right" or "wrong" to every line, and only the right ones count.
3. **Claude looks for records**, tells you what fits and what does not, and never takes the same surname as proof.
4. **It reads old handwriting** in strips, two times, and says what it can't read.
5. **It prepares the archive**: the letter in the archive's language, or one sheet for your day there. You read it, you send it.
6. **The page grows.** Every ancestor is on it. Tap a name to see what is known, and how. Paler means not proven yet, "?" means still to be found. Print it and the tree fits on one sheet.

Tap a name and you see how sure it is, where it comes from and what speaks against it:

![The same page with one name tapped. It says: likely, not proven; the baptism entry it rests on; what fits; and that the entry gives another house number than the family remembers.](example/how-we-know.jpg)

[Here is a finished example](example/) with an invented family: the call, what was confirmed, the page, the question sheet and the sheet for the archive. Download `Family page.html` and open it.

## Your family stays yours

- Everything lies in one folder on your computer. The kit has no server, no account and no tracking, and it never uploads the folder.
- Recordings are turned into text on your computer.
- What you write to Claude, and the texts and pictures it reads, go to Anthropic, like everything you do with Claude. [Their privacy rules](https://www.anthropic.com/legal/privacy) apply.
- Living people get a name on your own page only if you say so. The second page, for sharing, leaves out everybody who may be alive, with their homes and their words. A program can only find names, so read that page once yourself before you send it.
- Photos are copied without their hidden data, such as the place where they were taken.
- Want your tree in another program? Ask for a GEDCOM file, the format Gramps and most genealogy programs read. It leaves out everybody who may be alive, unless you ask for your own copy. Read every line first, before you send it.
- Nothing is sent, ordered or paid without your yes. Nobody is recognised by their face.

## Countries

| | |
|---|---|
| [Lithuania](guides/lithuania.md), [Poland](guides/poland.md), [Belarus](guides/belarus.md) | where the records are, what is online, the rules, how to write and visit |
| [Kazakhstan and Central Asia](guides/central-asia.md) | Kazakh lines of forefathers, settlers and deported families, archives, free name databases |
| [everywhere else](guides/other-countries.md) | six questions that lead you to the right archive |

Do you know another country well? A guide is one page of text. Please send one, with a link and a date for every rule.

## What it can't do

- It does not find everything. Books burned, and many are not online.
- Turning a recording into text downloads about 3 GB the first time. On an older or busy computer it can take much longer than the talk itself: let it run overnight.
- So far it was tested on a Mac only. It is written to run on Windows and Linux too. If something breaks there, please open an issue.
- Claude makes mistakes. That is why every line has a source, and why you have the last word.

## The six skills

`start` (begin or go on) · `call` (questions, recording, checking) · `search` (find a record, same person or not) · `read` (old handwriting) · `archive` (letter or visit) · `page` (the family page). You don't need their names. Just say what you want.

## For developers

`scripts/family.py` holds the checks and builds the pages, with nothing but Python 3.9. `python3 -m unittest discover -s tests` takes a few seconds. The format of the family file is in [docs/family-file.md](docs/family-file.md), the rules every skill follows in [docs/rules.md](docs/rules.md).

[MIT licence](LICENSE) · [Credits](CREDITS.md)
