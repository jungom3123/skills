# Idempotent Notion setup

Read this reference only when setup is requested or a save cannot find the required structure.

## Tool mapping

Use the available Notion tools matching these capabilities:

- search: `notion_search`
- fetch entity or Notion documentation: `notion_fetch`
- create page: `notion_create_pages`
- create database: `notion_create_database`
- alter a data source additively: `notion_update_data_source`
- create linked view: `notion_create_view`
- query rows: `notion_query_data_sources`
- update row properties: `notion_update_page`

Tool prefixes can differ by host. Match the capability, not just the displayed prefix. If a required tool is absent, stop the Notion portion and tell the user to enable and authenticate the Notion app.

## Preconditions

1. Fetch `self` when connection identity or write availability is unclear.
2. Before creating page content, read `notion://docs/enhanced-markdown-spec` through `notion_fetch`.
3. Before creating or changing views, read `notion://docs/view-dsl-spec` through `notion_fetch`.
4. Use the user's local calendar date. Default to `Asia/Seoul` only when no timezone is known.

## Locate or create the hub

1. Search with the single literal query `언어 공부`, empty filters when required, and a small page size.
2. Keep only Notion pages whose fetched title exactly equals **언어 공부**. Do not accept highlights or connected-source documents as proof.
3. If one exact page exists, reuse it.
4. If more than one exact page exists, list their links and stop for user choice.
5. If none exists, create a private workspace-level page with title **언어 공부**, icon `📚`, and this content:

```markdown
<callout icon="📚" color="blue_bg">
	문장에서 고른 표현과 복습 일정을 모아 보는 언어 학습 공간입니다.
</callout>
```

Fetch the returned page before creating children.

## Inspect children independently

Within the selected hub page, run separate searches for these exact titles and fetch every candidate:

- `단어장`
- `학습 기록`
- `학습 대시보드`
- `복습 대시보드`

Accept a candidate only when its title and parent match. For each title:

- one exact candidate: reuse;
- zero candidates: create the missing component;
- multiple exact candidates: stop before structural writes and ask the user to choose.

## Create missing databases

Use the DDL in [notion-schema.md](notion-schema.md).

- Create **단어장** with the hub `page_id` as parent and description `문장에서 학습한 단어와 다단어 표현, 예문, 복습 일정을 저장합니다.`
- Create **학습 기록** with the same parent and description `날짜별 학습 단어 수와 연속 학습일을 기록합니다.`

After every database create, fetch the returned database and its `collection://...` data source. Retain both the database ID and data-source ID because linked views and row writes use different IDs.

For a newly created **단어장** only:

1. Fetch the returned database and confirm it has exactly one `collection://...` data source.
2. Call `notion_update_data_source` with the fetched data-source ID and `is_inline: true`. Do not combine this with unrelated schema changes.
3. Re-fetch the database, its data source, and the **언어 공부** hub. Confirm the database is displayed inline inside the hub before reporting setup success.
4. If the inline update or verification fails, report the created database link but treat setup as incomplete. Re-fetch state before any retry.

If **단어장** already exists, reuse it without calling `is_inline`. Preserve its current inline or full-page display mode unless the user explicitly asks for a conversion.

For an existing database, compare every required property name and type:

- Missing property with no naming conflict: add it with additive `ADD COLUMN` statements.
- Same name and compatible type: reuse it.
- Same name and incompatible type: stop and report the expected and actual types. Never drop, rename, or alter the user's property automatically.

## Create missing dashboard pages

Create ordinary child pages under the hub, not database rows.

### 학습 대시보드

Use icon `📈` and content:

```markdown
<callout icon="🔥" color="orange_bg">
	학습 날짜와 현재 연속 학습일을 확인합니다.
</callout>
```

### 복습 대시보드

Use icon `🔁` and content:

```markdown
<callout icon="🧠" color="purple_bg">
	복습 기한이 오늘까지 도래한 표현을 확인합니다.
</callout>
```

## Add linked views only when missing

Fetch each dashboard page and inspect its existing linked database blocks or view identifiers before creating a view. A repeated setup must not append another view with the same name and data source.

Create these linked views on **학습 대시보드** using the learning-log data source:

1. `오늘의 연속 학습일`, type `chart`
   - `CHART number AGGREGATE max ON "오늘 연속 학습일"`
2. `최근 학습`, type `table`
   - `SORT BY "날짜" DESC; SHOW "학습일", "날짜", "학습 단어 수", "연속 학습일", "언어"; WRAP CELLS true`
3. `학습 캘린더`, type `calendar`
   - `CALENDAR BY "날짜"; SHOW "학습 단어 수", "연속 학습일", "언어"`

Create these linked views on **복습 대시보드** using the vocabulary data source:

1. `복습 예정 수`, type `chart`
   - `FILTER "복습 필요" = TRUE; CHART number AGGREGATE count`
2. `오늘 복습`, type `table`
   - `FILTER "복습 필요" = TRUE; SORT BY "다음 복습일" ASC, "단어" ASC; SHOW "단어", "뜻", "예문", "다음 복습일", "복습 단계", "언어"; WRAP CELLS true`

The dynamic `복습 필요` and `오늘 연속 학습일` formulas prevent dashboard filters and summary values from freezing on the setup date.

## Verify completion

Re-fetch the hub, both databases and data sources, and both dashboard pages. Confirm:

- one selected hub page;
- one compatible vocabulary data source, displayed inline when it was created by the current setup run;
- one compatible learning-log data source;
- one learning dashboard page with all three linked views;
- one review dashboard page with both linked views.

Report the page links and any missing component. Never claim setup is complete from intended create arguments alone.
