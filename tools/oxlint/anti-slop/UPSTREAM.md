# Anti-slop provenance

Installed on 2026-10-15 from the user-selected `install-anti-slop` skill's
`assets/anti-slop` bundle, using its `scripts/install.mjs` installer.

The bundle does not contain a Git repository or an upstream repository/revision
record for anti-slop itself. Those identifiers are **unknown**; the npm package
version is not used as a source revision.

`SNAPSHOT.json` identifies the exact copied files by SHA-256. To recover the
pristine bundle, copy only its listed paths, substituting the files named in
`pristine_overrides`, then verify every hash. In particular,
`pristine/dictionary-types.ts.txt` retains the unmodified helper. The repository's
`.gitattributes` disables newline conversion for this directory so these byte
hashes remain reproducible after checkout.

Installed entry points:

- `index.ts`: generic plugin, registered as `anti-slop`.
- `effect/index.ts`: bundled but not enabled; the repository has no direct
  Effect dependency and the user did not request Effect rules.

The nested ESLint Stylistic code retains its original `LICENSE` and `UPSTREAM.md`.
That record identifies the separate upstream repository and commit
`435c3ea0fd26a5fef9042c4b36b6e165fbbf8d08`; it is not the revision of anti-slop.

## Intentional local deviation

`shared/dictionary-types.ts` returns `unsafeMembers[0] ?? null` in the nonempty
intersection branch. TypeScript 7.0.2 with `strict` and
`noUncheckedIndexedAccess` otherwise reports TS2322 because an indexed read can
be undefined. The runtime result for valid arrays and the rule's diagnostics
are unchanged. No assertions, disabled checks, or reduced rule severities were
introduced. The CLI regression includes an unsafe intersection dictionary.

## Verification and scope

Oxlint and `@oxlint/plugins` are both pinned to `1.88.0`. All 18 generic rules
and `oxc/no-accumulating-spread` are enabled as errors. `npm run typecheck` checks
the bundled TypeScript with strict indexed access. `npm run test:anti-slop`
checks registration, valid input, invalid input, accumulator copying,
intersection dictionaries, and repeatable whitespace fixes through the CLI.

The repository's owned JavaScript is currently the verifier itself. The ebook
runtime is Python and its Word adapter is PowerShell: Oxlint does not analyze
those languages. Their tests remain separate. No formatter existed in this
repository; no competing formatting preset was introduced.
