# Notion data model and update rules

Read this reference for setup, vocabulary writes, learning-log updates, due queries, and review completion.

## Vocabulary database

Create **단어장** under the selected **언어 공부** page with this SQL DDL when it does not exist. The DDL defines the schema only; [notion-setup.md](notion-setup.md) must convert the newly created single-source database to `is_inline: true` and verify the result.

```sql
CREATE TABLE (
  "단어" TITLE,
  "뜻" RICH_TEXT,
  "예문" RICH_TEXT,
  "예문 번역" RICH_TEXT,
  "원문" RICH_TEXT,
  "원문형" RICH_TEXT,
  "언어" RICH_TEXT,
  "정규화 키" RICH_TEXT,
  "표현 유형" SELECT('단어':blue, '구동사':purple, '숙어':orange, '연어':green, '기타':gray),
  "공부한 날짜" DATE,
  "마지막 학습일" DATE,
  "마지막 복습일" DATE,
  "다음 복습일" DATE,
  "복습 단계" NUMBER,
  "숙련" CHECKBOX,
  "복습 필요" FORMULA('and(not(empty(prop("다음 복습일"))), prop("다음 복습일") <= now())')
)
```

The formula makes the review dashboard advance with the current time instead of freezing a literal creation date into the view.

### New vocabulary properties

Use the fetched schema's exact property names. Dates are local calendar dates, not timestamps.

```json
{
  "단어": "run into",
  "뜻": "우연히 만나다",
  "예문": "I ran into my teacher at the station.",
  "예문 번역": "나는 역에서 선생님을 우연히 만났다.",
  "원문": "I ran into an old friend.",
  "원문형": "ran into",
  "언어": "English",
  "정규화 키": "english|run into",
  "표현 유형": "구동사",
  "date:공부한 날짜:start": "2026-09-01",
  "date:공부한 날짜:is_datetime": 0,
  "date:마지막 학습일:start": "2026-09-01",
  "date:마지막 학습일:is_datetime": 0,
  "date:다음 복습일:start": "2026-09-02",
  "date:다음 복습일:is_datetime": 0,
  "복습 단계": 0,
  "숙련": "__NO__"
}
```

Do not send a value for the formula property.

## Normalized key and duplicate behavior

Build the key as:

```text
lowercase(language) + "|" + lowercase(dictionary form with collapsed spaces)
```

Preserve diacritics and meaningful punctuation. Do not transliterate. Query with a parameter:

```sql
SELECT * FROM "collection://DATA_SOURCE_ID"
WHERE "정규화 키" = ?
LIMIT 2
```

- Zero rows: create a new vocabulary page.
- One row with `마지막 학습일` before today: update meaning, examples, source, surface form, and `마지막 학습일`; retain the review stage and next due date.
- One row with `마지막 학습일` equal to today: do not count or create it again; update content only when the new context materially improves it.
- More than one row: do not create another duplicate. Report the duplicate state and ask before merging; merging or deleting is outside this skill.

## Learning log database

Create **학습 기록** under **언어 공부** when absent:

```sql
CREATE TABLE (
  "학습일" TITLE,
  "날짜" DATE,
  "학습 단어 수" NUMBER,
  "연속 학습일" NUMBER,
  "언어" RICH_TEXT,
  "오늘 연속 학습일" FORMULA('if(formatDate(prop("날짜"), "YYYY-MM-DD") == formatDate(now(), "YYYY-MM-DD"), prop("연속 학습일"), 0)')
)
```

There must be at most one row per local date. Query today first:

```sql
SELECT * FROM "collection://LEARNING_LOG_DATA_SOURCE_ID"
WHERE date("날짜") = date(?)
LIMIT 2
```

If today's row exists, add only the number of vocabulary units whose `마지막 학습일` was not already today. Keep the existing streak. Merge newly studied language names into the text without duplicating names.

If today's row does not exist, query the most recent prior row:

```sql
SELECT * FROM "collection://LEARNING_LOG_DATA_SOURCE_ID"
WHERE date("날짜") < date(?)
ORDER BY date("날짜") DESC
LIMIT 1
```

- Previous date is yesterday: new streak = previous streak + 1.
- Otherwise: new streak = 1.
- Title `학습일` is the same `YYYY-MM-DD` value as `날짜`.

If the count to add is zero, do not create an empty learning-log row.

## Review schedule

New entries use stage 0 and a due date one day after study. On successful review, use the interval associated with the new stage:

| New stage | Interval from review date | Mastered |
|---:|---:|---|
| 1 | 3 days | No |
| 2 | 7 days | No |
| 3 | 14 days | No |
| 4 | 30 days | No |
| 5 | 60 days | No |
| 6 | 60 days | Yes |

This is a practical spaced-repetition default inspired by forgetting-curve research, not a claim that Ebbinghaus prescribed these exact intervals.

For an explicit review completion, update `마지막 복습일`, `복습 단계`, `다음 복습일`, and `숙련` together with `update_page` property mode. Do not change the page body.
