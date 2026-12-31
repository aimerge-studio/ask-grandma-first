---
name: page
description: Build, open, improve or share the family page - one big fan with every ancestor, places, stories, people and open questions. Use for "show me the tree", "make the family page", "print it", "export a GEDCOM file", "make a version for my family", "take this off the page".
---

# The family page

Read `${CLAUDE_PLUGIN_ROOT}/docs/rules.md` first if you have not done so in this session. In the files of this kit, `KIT` means `${CLAUDE_PLUGIN_ROOT}`.

1. Run `check`. Put mistakes right in the content. If a statement has no source, ask the person where it comes from, or take it out and say so.
2. Run `page` and open `Family page.html`. It is one file and works without internet.
3. Look at it yourself if you can take a picture of it: is every name readable, is anything cut off?

## Keep it clear

The page is for a grandmother, not for a researcher.

- The fan with every ancestor is the opening. Don't put a cover, a picture or a summary in front of it, and don't leave ancestors out to make it tidier.
- One sentence per fact, a few sentences per story. Everything longer stays in the folder.
- Pictures belong to a person or a place, and show exactly that person or place. A pretty picture of another village makes the whole page untrustworthy. Photos carry hidden data, such as the place where they were taken, so the page takes only small copies: `uv run "${CLAUDE_PLUGIN_ROOT}/scripts/strips.py" "PHOTO" --small`. For a picture of a place, first read there where it was taken.
- Paler names and "?" are honest. Leave them.
- If the person finds it too much, take something away. Never answer "too complicated" with another design on top.

## Sharing

`page … --share` builds `Family page to share.html` without anybody who may be alive, without their homes, stories and words, and without the open questions.

1. If it stops because a text names a living person, write that text again without the name, or keep it out with `"share": false`.
2. It prints sentences under "READ THESE". Go through every one: does it name a person who may be alive, such as a grandchild with the same first name as the ancestor, or a brother who is not in the tree? Then look through the other words for first names. Villages and archives are fine. Ask the person about each name you can't place.
3. The program finds only names. Read every story and fact yourself for people without one, such as "my brother has the tools", and for a birth year, an address or an illness of somebody alive. Ask, or take it out.
4. Then the person reads the page from beginning to end, before **they** send it. Say plainly that you can miss something. You don't send or upload it.

## For another program

"A file for Gramps", "for MyHeritage", "a GEDCOM": run `gedcom` and say where the file lies. It holds the people, how they belong together, the dates, the facts and how sure each step is, but no pictures, places or stories.

- Without a flag it leaves out everybody who may be alive. Read every line first, before anybody sends it: the program knows words, not people. It stops and prints like `page … --share`, and the same rules hold: go through every line under "READ THESE".
- `gedcom … --own` builds `Family tree, only for me.ged` for their own computer: it names the living people who said yes. Say that this file stays at home.
- A website that takes such a file keeps what it gets. **They** upload it, not you.

Printing: the browser's print command. The tree fits on one sheet. With a name tapped first, what is known about that person is printed beside it.
