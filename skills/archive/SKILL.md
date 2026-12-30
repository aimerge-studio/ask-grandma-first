---
name: archive
description: Write to an archive or prepare a visit to its reading room - what to order, the letter or order form, one sheet for the day, the papers to sign. Use for "write to the archive", "order this record", "I am going to the archive", "what do I bring to the archive".
---

# Write to an archive, or go there

Read `${CLAUDE_PLUGIN_ROOT}/docs/rules.md` first if you have not done so in this session. Then the country guide in `${CLAUDE_PLUGIN_ROOT}/guides/`. In the files of this kit, `KIT` means `${CLAUDE_PLUGIN_ROOT}`.

## First make the list final

An archive should hear from the person once, with one list that stays as it is. So before any letter:

1. Read everything in `letters` and `orders`. What was already asked, answered or refused? Which address, phone number and dates did the person already give?
2. Open the archive's own page **today** and read address, hours, how many files at a time, how far ahead to order, prices, own photos, and which forms they want. The guides grow old. Put the page into `link` and the day into `checked`.
3. Read every file number in the archive's catalogue. Never write one from memory or from a forum. Put the place where you read it into `read_at`.
4. Put the files in order of worth, the most valuable first, and stop at the archive's limit. Each has a reason: whom you hope to find in it.
5. Show the list to the person in plain words, and get a yes. After that it does not change.

## A letter

- In the archive's language, with a translation for the person. Half a page.
- Who asks and how they are related; whom they look for, with all spellings, years, village and parish; exactly which record or file; what they would like back (a scan, a copy, a search); that they ask for the price first.
- Attach only what the archive asks for. A copy of an ID only if its page demands it.
- Save it in `letters` as a file and in `orders` as `draft`, with the `person` whose record it asks for. Show it complete, and wait for a yes.
- **The person sends it**, from their own address. When they say it is out, run `sent`. You don't send it, also when you have a mail tool: put it there as a draft at most.
- When an answer comes: save it, set `answered`, and use the skill `read` or `search`.

## A visit

1. Order ahead, in the way the archive wants it. Without a confirmation there may be no files on the table.
2. Fill in day, address, open, phone, `bring`, `papers`, and `photos`: false if own pictures are forbidden. Everything from the page you read today.
3. Fill in the archive's own forms as far as you can, and leave the signature to the person. If the archive only offers a form to print, tell them what goes where.
4. Run `visit` and open the sheet: one page for the day, with every file, what to look for, and how to take pictures. Print it, or keep it on the phone.
5. More than about ten files are too many for one day. Say so.

The evening after: copy the pictures into `records`, one folder per file. Ask what they did not get to: that is "not read". Then read page by page with the skill `read`.

Going to a country that their government advises against, or paying into it? Name the official travel advice, say what it says, and let them decide.
