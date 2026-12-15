### Config-first build

Phase: any. Use this playbook to build any reusable software or artefact (a site, a script suite, an analysis tool, a dashboard view or a package) the same way every time: name the data shape first, keep every varying value as a dynamic variable in category config files, enforce strict schemas and a no-hardcoding lint, and assemble small single-concern components in a predictable folder tree. Do not use it for a one-off throwaway script or single-use probe that will not be rebuilt or shared.

Specific principles: `principle-model-the-domain`, `principle-encode-lessons-in-structure`, `principle-subtract-before-you-add`, `principle-build-the-lever`, `principle-prove-it-works`. Skills: `poteto-mode` (writes and checks code), `interrogate` (interview mode to frame scope and categories), `show-me-your-work` (decision trail on multi-step builds), `frontend-design` (layout, type and spacing when the target has a visual surface).

| File | Holds |
|---|---|
| `{target}/README.md` | What-to-edit map, folder roles, ignored generated paths and check commands |
| `{target}/config/{category}.{ext}` | One data-only config file per category, with an explicit schema and defaults |
| `{target}/scripts/validate.{ext}` | Strict schema and cross-file validator; fails loudly with file and key path |
| `{target}/scripts/generate.{ext}` | Optional generator turning config into derived artefacts (tokens, types, tables) |
| `{target}/scripts/lint.{ext}` | No-hardcoding check over `{target}/src/`, skipping generated and vendored folders |
| `{target}/src/` | Small single-concern components reading validated config or generated artefacts |
| `{target}/generated/` | Derived outputs rebuilt from config; listed in `{target}/.gitignore` |

1. **Frame the build and its categories.** Run `interrogate` (interview mode) in short rounds: what is being built, who uses it, what changes over time, and which categories of concern exist (appearance, wording, parameters, paths, thresholds, metadata). If it is a one-off throwaway script, stop and skip this playbook.
2. **Name the data shape.** List every value that varies before writing code: colours, fonts, wording, paths, thresholds, units, names, limits and timing. Give each value a field name, type, unit or format, and valid range. Drop any key that no component will read.
3. **Split config by category.** Create one data-only file per category under `{target}/config/{category}.{ext}` with an explicit schema and sensible defaults. Never combine unrelated categories in one catch-all file. Use `{placeholder}` markers inside config strings for values filled at build or run time.
4. **Write a loud validator.** Build `{target}/scripts/validate.{ext}` with strict schemas that reject missing keys, wrong types and unknown keys, plus cross-file checks (valid references, bounds and existing asset paths). Exit non-zero on failure and print the exact file and key path. Run or import the validator at the start of every build and entry point.
5. **Generate derived artefacts.** When downstream code needs another format (CSS custom properties, type definitions, lookup tables or generated pages), write `{target}/scripts/generate.{ext}` to emit them from config into `{target}/generated/` instead of copying values by hand. Add `{target}/generated/` to `{target}/.gitignore`.
6. **Lay out folders and small components.** Use one predictable tree: `{target}/config/`, `{target}/scripts/`, `{target}/src/` and `{target}/generated/`. Plan visual surfaces with `frontend-design` first. Write `{target}/src/` with `poteto-mode` as small single-concern components that read validated config or generated artefacts, never inline literals.
7. **Add a no-hardcoding lint.** Write `{target}/scripts/lint.{ext}` and wire it into the build check. State the banned literal rules for the target type (raw colours and font stacks outside tokens, literal user-facing copy in markup, magic thresholds or paths in analysis code, literal counts in reports). Skip generated and vendored folders.
8. **Prove it works.** Run two live checks. First, change one value in `{target}/config/{category}.{ext}`, rebuild, and confirm the output reflects it without editing `{target}/src/`. Second, break or add one unknown key in config and confirm `{target}/scripts/validate.{ext}` fails with the file and key path. Restore config and verify both validator and lint pass.
9. **Document and record.** Write `{target}/README.md` with a "What to edit" table, the folder map, ignored generated paths and the check commands. Keep a decision trail with `show-me-your-work` on multi-step builds. Run **Project admin** (Keeping records) to log the decision in `docs/rstack/decisions.tsv`.

**Reply:** target folder, config categories and schemas, generated artefacts, validator and lint commands, results of the value-change and broken-key proofs, and any open questions.

## Done when

Checked by `scripts/verify_playbook.py` (start it with `start config-first-build target=<dir> validate="<cmd>" lint="<cmd>"`). Items: config files exist, target README exists, validator and lint commands exit 0, and a new `decisions.tsv` row.

- file {target}/config/*
- file {target}/README.md
- cmd {validate}
- cmd {lint}
- decision
