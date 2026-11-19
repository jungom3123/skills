# Discovery lenses

Read during opportunity generation. Use the project's goals and observed code to
choose relevant lenses; this is a candidate map, not a requirement to recommend
one item from every category.

| Domain | Inspect | Look for opportunities |
|---|---|---|
| Architecture & stack | Module boundaries, APIs, state, dependencies, database schema, service integration | Simpler boundaries, background jobs, modular design, appropriate API or storage patterns |
| Performance & efficiency | Query paths, requests, rendering, concurrency, memory, network, resource costs | Caching, batching, query optimization, lazy loading, asynchronous work; request measurements before claiming bottlenecks |
| AI & intelligent systems | Actual model calls, prompts, tools, retrieval, evaluation, costs | Structured Outputs, Tool Calling, RAG, embeddings, model routing, context management, caching, evaluation and observability when product needs justify them |
| Reliability, security & quality | Authentication, authorization, validation, error handling, timeouts, retries, rate limits, secrets, integrity, backups, tests | Concrete safeguards, bounded retries, recovery and failure isolation; distinguish demonstrated defects from missing evidence |
| Product capabilities & UX | Search, feedback, workflow friction, accessibility, integration points, offline and real-time needs | New workflows, better search, automation, useful visualization, personalization or integrations tied to actual users |
| Developer productivity | Type safety, organization, automated tests, CI/CD, static analysis, code generation, docs, local setup | Reduce recurring work and regression risk without burdening a small project |

Consider conventional software before AI. For model or vendor alternatives,
compare task fit, output quality evidence, latency, privacy requirements, cost,
migration effort, and maintenance using current primary sources where available.

For each promising candidate, retain a compact internal note: observed behavior
and location, opportunity, evidence level, adoption condition, benefit, costs,
simpler alternative, and a verification or measurement step. Do not publish every
candidate. A small project may justify only a few recommendations.
