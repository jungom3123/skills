---
name: study-language-vocabulary
description: "Turn a learner-language sentence into clickable word choices, explain selected words or multiword expressions, and optionally set up or update a Notion vocabulary and spaced-review workspace. Use for sentence-based vocabulary study, Notion language-study setup, study streaks, or due-word review; do not use for full-document translation or pronunciation scoring."
---

# Study Language Vocabulary

Help the user choose exactly what to learn from a sentence, then preserve the result without duplicating or damaging their Notion workspace.

## Route the request

- **Study a sentence:** create the clickable word selector, process the returned selection, explain the learning units, and save them when Notion is available.
- **Set up Notion:** run only the idempotent setup flow in [references/notion-setup.md](references/notion-setup.md); a newly created **단어장** must be converted to an inline database inside **언어 공부**.
- **Show today's review:** read the existing schema, query due entries, and present them without changing review state.
- **Complete a review:** update only the explicitly identified entries using [references/notion-schema.md](references/notion-schema.md).
- **Show study status:** query the most recent learning-log rows and report the current streak and recent dates.

Do not create a standalone website or external backend. The word selector belongs in the current conversation.

## Study a sentence

### 1. Interpret the input

1. Preserve the exact source text and the user's stated language.
2. If no language was stated, infer it. Ask once before any Notion write only when the inference is genuinely ambiguous.
3. Reject an empty input. For a very long passage, ask the user to choose one sentence before creating the selector.
4. Tokenize into learner-selectable lexical units while preserving punctuation and original order:
   - keep apostrophe contractions and lexical hyphenation together when natural;
   - distinguish repeated surface forms with zero-based source indexes;
   - for languages without spaces, segment into useful lexical candidates rather than individual characters;
   - show punctuation in the sentence but do not make punctuation selectable.

### 2. Create the word selector

Read [references/visualization-template.md](references/visualization-template.md) before generating or changing the selector. If the Visualize skill is available, load and follow it.

Create one conversation HTML fragment in the thread-owned visualization directory. Each selectable token is a native rounded `.btn` with `aria-pressed`. The only primary action is **선택한 표현 설명하고 저장**. The action sends a visible follow-up message through `window.openai.sendFollowUpMessage` containing:

```json
{
  "action": "explain_and_save_vocabulary",
  "sourceText": "original sentence",
  "language": "detected or supplied language",
  "selectedTokens": [
    {"index": 1, "surface": "ran"},
    {"index": 2, "surface": "into"}
  ]
}
```

Do not put meanings or translations in the selector. If nothing is selected, keep the interaction local and show an alert instead of sending a message.

### 3. Resolve learning units

On the selector's follow-up message:

1. Use the source indexes to restore each selected token in context.
2. Group tokens only when they form one phrasal verb, idiom, fixed collocation, separable verb, or comparable multiword expression in that sentence.
3. Keep independent selected words as separate units.
4. Normalize each unit to a useful dictionary form while retaining the selected surface form.
5. If two groupings are equally plausible and would change what gets stored, ask the user to choose before writing.

For each unit, output this compact order in Korean:

```text
단어/표현: run into
뜻: 우연히 만나다
예문: I ran into my teacher at the station.
예문 번역: 나는 역에서 선생님을 우연히 만났다.
```

Make the example newly written, natural, and suitable for the learner's apparent level. Lead with the meaning used in the source sentence; mention another common meaning only when it prevents a likely misunderstanding.

### 4. Save after explaining

The selector's **설명하고 저장** action authorizes saving the selected learning units. Explain first, then use the Notion tools.

1. Read [references/notion-schema.md](references/notion-schema.md) and [references/notion-setup.md](references/notion-setup.md).
2. Ensure the Notion structure exists using the idempotent setup flow.
3. Fetch the real data-source schemas before constructing properties.
4. Query each normalized key before creating a row.
5. Create new entries, or update an existing entry's learning content and last-study date without resetting its review stage.
6. Upsert today's learning-log row by the number of units not already processed today.
7. Report the created or updated Notion targets and distinguish any failures.

If Notion tools are unavailable, still provide the full learning explanation. State that saving and dashboards require the Notion app to be enabled and authenticated, and do not pretend the write occurred.

## Review workflows

### Show due entries

Fetch the vocabulary data source, then issue a parameterized read-only query using the user's local date:

```sql
SELECT * FROM "collection://DATA_SOURCE_ID"
WHERE date("다음 복습일") <= date(?)
ORDER BY date("다음 복습일") ASC, "단어" ASC
LIMIT 100
```

Do not mark anything reviewed merely because it was displayed.

### Complete a review

Resolve the exact entry first. If a word is ambiguous across languages, ask which one. For each confirmed item:

1. Set `마지막 복습일` to today.
2. Increase `복습 단계` by one, capped at 6.
3. Choose the next interval from 3, 7, 14, 30, or 60 days based on the new stage; new entries already start with a 1-day due date.
4. Set `다음 복습일` from today plus that interval.
5. Set `숙련` to checked at stage 6.

Use one property update per page containing all changed review fields. Do not replace page content.

## Safety and stopping conditions

- Search and fetch before every structural write.
- Reuse an exact existing **언어 공부** page. If more than one exact candidate exists, stop and ask the user to choose.
- Convert only a newly created **단어장** to `is_inline: true`; preserve the display mode of an existing vocabulary database unless the user explicitly asks to change it.
- Add only missing compatible properties. If an existing property has the required name but an incompatible type, stop and explain the mismatch.
- Never delete a page, database, view, property, or existing page content.
- Never use full-page content replacement.
- Treat a tool error as a failed operation; do not report success from intended arguments.
- On partial failure, keep successful writes and retry only failed items after re-fetching their state.
