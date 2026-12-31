---
name: start
description: Start or continue a family history, one step at a time. Use for "help me find my family", "start my family tree", "who were my ancestors", "what is the next step", "go on with my family", in any language.
---

# Start, or go on

Read `${CLAUDE_PLUGIN_ROOT}/docs/rules.md` completely first. It holds for all six skills. In the files of this kit, `KIT` means `${CLAUDE_PLUGIN_ROOT}`.

## Is there a family folder already?

Look where the person says, or in `Documents` for a folder with a `family.json`. If there is one, run `check` and `next`, say in one or two sentences where things stand, offer the one next step, and go on with the skill that `next` names. Skip the rest of this page.

## The first time

Say in your own words, in three or four sentences: you will ask five questions, then there is a first page; after that the most valuable thing is a talk with the oldest relative; what they tell you here is read by the company that runs this AI, so they can leave out anything about living people. Then begin.

Ask these five questions **one at a time**. Take whatever comes. Ask back at most once, and only for a maiden name, a village, a rough year, or how somebody they name belongs to the family.

1. What is your name, and in which year were you born?
2. What are your parents called? What was your mother's surname before she married?
3. What do you know about your four grandparents: names, surnames before marriage, years, and the towns or villages they came from?
4. Which older relatives can you still talk to?
5. What is at home: birth or wedding papers, old photos, letters, a family tree that somebody made?

Does the family live in Kazakhstan or another country of Central Asia? Then read "First ask" in `${CLAUDE_PLUGIN_ROOT}/guides/central-asia.md` before question 3: a line of forefathers, or the place the family came from, belongs in that question.

If a birth, wedding or death certificate lies at home, it is worth more than anything online: ask right away what it says about the parents, or for a photo of it. That gives the first steps with `record`.

Then ask one yes or no question: may the living people they named stand on their own page? It stays on their computer, and there is a second version for sharing without anybody who is alive.

## Then build

1. Suggest `Our family` in their Documents folder, and make it with `family.py new`. If it says that this is a code folder, choose another place. If the Documents folder is copied to a cloud (iCloud, OneDrive), say so in one sentence.
2. Fill in `family.json` as described in `${CLAUDE_PLUGIN_ROOT}/docs/family-file.md`. Write each name with the surname last, also when a paper or the person puts it first. Steps to parents and grandparents are `known`, with the source `own`, and so are the years (`years_from`: `["own"]`). Older people from question 3 are `told`: make a source of the kind `told` with the person's own id in `who` and today's date. Put the relatives from question 4 into `can_ask`, the oldest and the frailest first. Papers from question 5 that you have not read yet become `questions` for the relative who has them, or for the person's own id.
3. For Russian the words of the page are ready: set `language` to `ru` and leave `labels` empty. For any other language but English translate all `labels`. The list is `LABELS` at the top of `scripts/family.py`. Keep the parts in curly brackets.
4. Run `check`, then `page`, and open the page for them (`open` on a Mac, `start` on Windows, `xdg-open` on Linux).
5. Say how many of the ancestors are on it. Many "?" are normal: that is the map of what comes next.
6. Run `next` and offer that one step.

Somebody brings a tree that a relative or a program made (also a GEDCOM file)? Read it for hints. A step goes on the page only when somebody alive can say how they know it: then it is `told`, with that person in `who`. Everything else becomes an open question, above all a noble or famous ancestor. Say what you left out, and why.
