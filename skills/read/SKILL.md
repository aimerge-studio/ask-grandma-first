---
name: read
description: Read an old handwritten or printed page - church book, certificate, letter, list - in any language or alphabet, without inventing what cannot be read. Use for "read this old record", "what does this say", "translate this certificate", a photo or scan of an old document.
---

# Read an old page

Read `${CLAUDE_PLUGIN_ROOT}/docs/rules.md` first if you have not done so in this session. In the files of this kit, `KIT` means `${CLAUDE_PLUGIN_ROOT}`.

1. **Keep the original.** Copy the picture into `records`, with archive, book, page and year in its name. Never change it. Pictures from an iPhone (`.heic`) work too: the strips are ordinary pictures.
2. **Look at the whole page once.** What kind of book is it, which language, which year, how is one entry built? Printed headings and the clearest entries teach you this writer's letters.
3. **Cut it into strips**, so that the writing is large enough. For an open book add `--halves`, for a sideways picture `--turn 90`.

```
uv run "${CLAUDE_PLUGIN_ROOT}/scripts/strips.py" "PAGE.jpg" --rows 6
```

4. **First reading.** Go through the strips in order. Write down the entry line by line in its own language and spelling. `[?]` after a word you are not sure of, `[…]` for what you can't read. An empty strip means "not read", never "nothing there".
5. **Second reading, without looking at the first.** Copy the strips into a new folder with a name that says nothing (`strips-b`), and give them to a helper agent that is told only the language and the kind of book, not the names you hope for. If there is no helper, read the names, places and numbers again, letter by letter, from the last strip to the first.
6. **Compare.** Where the readings differ, look at the same letters elsewhere on the page. Still unclear? Keep both readings with `[?]`.
7. **Only then translate**, into plain words of today: who, when, where, who else is named. Keep names as they are written and give today's form next to them. Watch the calendar: the Russian Empire counted 12 days behind ours in the 19th century and 13 from March 1900. Many books there give both dates. If there is only one, copy it as it is and say that it may be the old calendar.

Be hardest on what you would like to find. If you read the family's name on the first try in a faint line, let the helper read that line without a hint.

Show the person the strip with the entry, the text, the translation and what is unsure. Save the text next to the picture. Then add the source (`where`, `seen`), and go on with the skill `search`, part "Same name or same person?".
