---
name: call
description: Prepare a talk with a grandparent or other relative, turn the recording into two transcripts, and check line by line what was really said. Use for "what should I ask my grandmother", "I will visit my grandpa", "I recorded a call", "here is the recording", "check what she said".
---

# A talk with a relative

Read `${CLAUDE_PLUGIN_ROOT}/docs/rules.md` first if you have not done so in this session. `family.py next` tells you at which of the four parts you are. In the files of this kit, `KIT` means `${CLAUDE_PLUGIN_ROOT}`.

## 1. The questions

1. Ask which language this relative speaks at home, if you don't know it. Write at most twelve questions into `questions` in that language, for this one relative (`ask`). Only about their own side: `check` stops anything else.
2. Begin with something easy and warm (the house they grew up in), then parents, grandparents, brothers and sisters, weddings, work, moves and wars, graves, papers and photos. The one answer that would help most stands second, in case they get tired.
3. One thing per question. Open, and without your guess in it: "What was your father's mother called?", never "Was she called Anna?".
4. Ask for the surname before marriage, the village and its parish or the next town, and who else might know.
5. For a family in Central Asia take the questions in `${CLAUDE_PLUGIN_ROOT}/guides/central-asia.md`, "First ask", into account.
6. Leave out what they have answered before.
7. Show the questions to the person, take out what could hurt, then run `sheet` and open it. It is in large print.

Tell the person how to record, in three sentences. The simplest way: a quiet room, the phone on loudspeaker, a second phone or the computer recording next to it. Some phones can record a call themselves; iPhones can't do it in the European Union. They ask for permission first, and the "yes" should be on the recording. In a visit, one phone on the table is enough.

No recording, only notes or memory? Then it is not a `call`. Make a source of the kind `told` (`who`, `date`) for the talk, let the person confirm each line, and go to part 4. Does the relative not want to talk? Take them out of `can_ask`.

## 2. Two transcripts

1. Make the folder `calls/DATE Name`, let the person put the recording there (or copy it there yourself), and add the call to `calls` in `family.json`.
2. Run this in the background, with the language if you are sure of it (`lt`, `pl`, `ru`, `en` …). When people mix languages, leave `--language` out.

```
uv run "${CLAUDE_PLUGIN_ROOT}/scripts/listen.py" "FOLDER/calls/DATE Name" --language xx
```

3. Say before you start: the recording stays on this computer; the first time about 3 GB are downloaded; it can take longer than the talk itself, and the computer may be slow meanwhile. Read the progress lines instead of guessing how long it takes.
4. If that is not possible, use a transcript from their phone or another program: `listen.py text FILE.txt "FOLDER/calls/DATE Name/first.json"`, a second one from another program the same way as `second.json`, then `listen.py compare "FOLDER/calls/DATE Name"`. With only one transcript, say that nothing could be compared, copy it to `second.json` too, and have every name confirmed.

Both programs can be wrong in the same place. Treat every name, place and year as unsure until the person has confirmed it.

## 3. What was said

Read `compared.md` from beginning to end. Write `claims.json`, one line for every statement about a person, a place, a year or an event, in the order of the talk:

- `says`: the exact words from one transcript. Where the two differ, take the more likely one and tell the person what the other one heard.
- `means`: one plain sentence. Nothing more than the words carry. No year worked out, no place added.
- You can't hear who is speaking. If it matters and is not obvious, ask.
- "Grandfather", "my uncle", "she": write who is meant only if it is clear. Otherwise make it "not sure" and write a question for the relative.
- `answer`: "waiting".

Then go through the lines with the person, about five at a time, as a small table: number, minute, what was said, what it means. They answer "1 right, 2 wrong, 3 not sure". They can listen again at that minute. Write each answer down. If a word was heard wrongly, put the same words, corrected, into `fixed`. If they tell you something new, that is a new statement: a source of the kind `told`. Never answer for them, and never take silence as a yes.

## 4. On the page

1. Only lines with the answer "right" become `links` (`told`), `facts` and `stories`. Give each its line as source.
2. A story keeps the teller's own words and order. Short is good. Don't decorate it.
3. "Not sure" lines become questions. Close the questions that were answered.
4. Run `check`, then `page`, and open it. Say who is new on the page, and what is still open.
5. Suggest one thing to give back: a copy of the page, a photo, or a thank-you call with the two questions that are left.
