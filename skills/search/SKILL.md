---
name: search
description: Find birth, wedding, death and other records of an ancestor online, and decide whether a record is really about the same person. Use for "find my great-grandfather's birth record", "where can I search", "is this the same person", "I found somebody with our surname".
---

# Find a record

Read `${CLAUDE_PLUGIN_ROOT}/docs/rules.md` first if you have not done so in this session. In the files of this kit, `KIT` means `${CLAUDE_PLUGIN_ROOT}`.

## Before searching

1. Take one person: the one `family.py next` names. Work from the known to the unknown, never from a famous namesake down to the family.
2. Say what you are looking for: the record of the **child** that names the parents. A birth names both; a wedding or death often does.
3. For somebody who is alive or died recently, don't search online. The birth certificate at home, or the registry office, is the way.
4. Read the guide for the country where the village lies **today**: `${CLAUDE_PLUGIN_ROOT}/guides/lithuania.md`, `poland.md`, `belarus.md`, `central-asia.md` (Kazakhstan, Kyrgyzstan, Uzbekistan, Tajikistan, Turkmenistan). If the family came there from somewhere else, the older records lie in the place they left. For any other country read `other-countries.md` and say that you have no tested guide for it.
5. Find the parish and the state at that time. They decide the archive, the language and the alphabet. Many villages share a name: settle which one it is before you search, by the next town or the parish.
6. Write down the spellings of the surname in every language the books may use, with the endings for women.

## Searching

- Use the sites in the guide, in its order. Respect what each says about programs and pace. Where a program is not welcome, give the person one small job: the address, what to type, which years, what to send you.
- Search for a few years on both sides of the expected one. Ages in old records are often wrong by several years.
- Note every search in `searches`, also when nothing was found: what, where, which years and spellings. "Not searched" when the site or the page was closed.
- Stop after the sources in the guide are used up. Don't go on to random websites to have something to show.

## Same name or same person?

Put the record next to what the family knows: place, age, husband or wife, parents, children, brothers and sisters, work, neighbours, dates.

| What you have | Put it down as |
|---|---|
| The record names the parent, and place and age fit | `record`, with the words in `says` |
| Not named, or one thing is unclear, but at least two details fit besides the name | `likely`, with `fits` and `against` |
| Only the name, or name and region | an open question. Not on the tree |

Look for the namesake on purpose: is there a second child with this name in the same parish and years? If you did not check, write that into `against`.

Did you see the page itself, or only an index? Write it into `title` ("index entry, page not seen"). If there is a picture of the page, save it in `records` and use the skill `read`.

## Afterwards

Show the person what you found in plain words: what the record says, how sure it is, what does not fit. A new parent goes on the tree only after they said yes. Then `check`, `page`, `next`.
