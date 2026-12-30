# Quantum ESPRESSO input schemas generated from helpdoc definitions

> **Status:** in progress on `feat/SOF-8171`. Step 1, everything generated from `qe-7.2`: the
> namelists (`control`, `system`, `electrons`, `ions`, `cell`, `fcp`, `rism`), the cards
> (`ATOMIC_SPECIES`, `ATOMIC_POSITIONS`, `K_POINTS`, `CELL_PARAMETERS`, `HUBBARD`) and
> `pw.x.json`. Step 2, afterwards: regenerate from `qe-7.5`.
> **Created:** 2026-12-16 · **Updated:** 2026-12-30
> **Ticket:** [SOF-8171](https://mat3ra.atlassian.net/browse/SOF-8171)

## The problem

The pw.x schemas under `schema/apse/file/applications/espresso/7.2/pw.x/` are written by hand.
That has three costs:

- **They drift from Quantum ESPRESSO.** The platform runs QE 7.5 (standata:
  `espresso_*_7.5.json`), but the schemas describe 7.2. Seven `&IONS` keys are missing
  (`fnosep`, `nhpcl`, `nhptyp`, `nhgrp`, `fnhscl`, `ndega`, `tgdiis_step`), enums lag behind
  (`ion_dynamics` lacks `velocity-verlet`, `cell_dofree` lacks `z`/`yz`, `disk_io` lacks
  `minimal`), `&FCP` and `&RISM` are absent, and about 35 parameters have no description.
- **Some of the structure is wrong.** `additionalProperties: false` sits beside `anyOf`/`oneOf`
  branches that declare `celldm`, `A`…`cosBC`, `ion_dynamics` and `cell_dynamics`. Draft-07
  does not see properties declared inside those branches, so any `&SYSTEM` with `celldm` or `A`,
  any `&IONS` with `ion_dynamics` and any `&CELL` with `cell_dynamics` fails validation. Types
  are off in places: `nstep`, `iprint`, `gdir`, `nppstr` are `number` (QE: INTEGER);
  `starting_charge`, `london_c6`, `london_rvdw` are scalars (QE: arrays over species);
  `angle1`/`angle2` are limited to one item.
- **Every new QE release is manual work**, and so would be every other QE program (ph.x,
  pp.x, ...).

The input editor's autocomplete (keys, enum values, documentation on hover) needs complete,
correct and documented schemas, so it depends on fixing this.

## Source of truth

Quantum ESPRESSO documents every program's input in helpdoc definition files, e.g.
`PW/Doc/INPUT_PW.def`, from which it renders `INPUT_PW.html`. They are Tcl scripts with a small
vocabulary: `namelist`, `var`, `dimension`, `multidimension`, `vargroup`, `group`, `options`/`opt`,
`default`, `status`, `info`, and for cards `card`, `syntax`, `table`, `rows`, `col`, `colgroup`,
`choose`/`when`/`otherwise`, `flag`. `QEF/qeschemas` is not a substitute: it holds XSDs for QE's
XML *output* and UPF files, not for namelist input.

The files are GPL-2.0; ESSE is Apache-2.0. They are downloaded at generation time from
`QEF/q-e` at a release tag and cached in `.cache/espresso/` (gitignored), never committed.

`qe-7.6` adds `dimensionality`/`units` and structured conditional defaults
(`default -kind conditional { case -test {...} {1} case {50} }`). Up to `qe-7.5` defaults are
free text. The parser reads both.

## Design

Package `mat3ra.esse.generators.espresso` (`src/py/mat3ra/esse/generators/espresso/`):

| module                                       | role                                                                        |
| -------------------------------------------- | --------------------------------------------------------------------------- |
| `tcl_tokenizer.py`, `tcl_word.py`            | the Tcl subset helpdoc uses: braced/quoted/bare words, comments, escapes    |
| `definition_parser.py`, `definition_command` | words → a tree of commands (name, arguments, `-options`, body, children)    |
| `fortran_value.py`                           | Fortran literals → JSON (`1.0D-4`, `.false.`, `'scf'`, `{'gauss', 'g'}`)     |
| `documentation_text.py`                      | helpdoc markup (`@ref`, `@b`, `@i`) → one-line descriptions                 |
| `property_schema_builder.py`                 | type, enum, default and description of one value                            |
| `*_converter.py`, `elements_converter.py`    | one converter per element (`var`, `vargroup`, `dimension`, `multidimension`, `group`), registered by name: a new element is a new class |
| `namelist_schema_builder.py`                 | a namelist → its ESSE schema                                                |
| `card_schema_builder.py`                     | a card → its ESSE schema (`card_option` + `values`)                         |
| `card_syntax_converter.py`, `card_*.py`      | the `syntax` of a card: tables, repeated rows, a single record or nothing    |
| `main_schema_builder.py`                     | `pw.x.json`, referring to all of the above                                  |
| `input_schema_generator.py`                  | all schemas of a program, with overrides applied                           |
| `merge_patch.py`                             | RFC 7386 merge patch for overrides                                          |
| `definition_source.py`, `__main__.py`        | download/cache and the command line                                         |

```bash
python -m mat3ra.esse.generators.espresso --tag qe-7.2 --version 7.2
```

writes `schema/apse/file/applications/espresso/<version>/pw.x.json` and
`<version>/pw.x/<namelist or card>.json`. `--namelists control,k_points` limits the output to the
named files.

### Mapping

| helpdoc                                         | JSON Schema                                                              |
| ----------------------------------------------- | ------------------------------------------------------------------------ |
| `var x -type CHARACTER/INTEGER/REAL/LOGICAL`    | `string` / `integer` / `number` / `boolean`                              |
| `options { opt -val ... }`                      | `enum`; synonyms (`{'gaussian', 'gauss'}`) all listed; a default missing from the options is added |
| `opt` text, `options { info }`                  | appended to `description` as `'value': text;`, in order (keeps `CASE (...)` headers) |
| `default { literal }`                           | `default`; also a literal followed by a unit (`0.D0 Ry`, `0.5D0 Kbar`)   |
| any other `default`                             | `Default: ...` at the end of `description`                               |
| `status { REQUIRED }` (exactly)                 | `required`; `REQUIRED if ...` is not                                     |
| `dimension x -start 1 -end N`                   | array; fixed `minItems`/`maxItems` only if `N` is a number               |
| `multidimension x -indexes i,j -end ntyp,3`     | array of tuple rows `[i, j, value]` with integer bounds on the indexes   |
| `vargroup { var A  var B  info }`               | one property per member, sharing the documentation                       |
| `group { label {Either:} ... label {Or:} ... }` | all properties kept; `dependencies`: each key of the first alternative forbids every key of the second (`allOf` is not allowed in built ESSE schemas) |

Cards become `{ card_option, values }`:

| helpdoc                                         | `values`                                                                 |
| ----------------------------------------------- | ------------------------------------------------------------------------ |
| `table { rows { col X ... } }`                  | array of objects, one field per column; required unless in `optional`    |
| `table { cols -end 3 { row v1 ... } }`          | object of 3-item arrays                                                  |
| `line { var nks }` before such a table          | dropped: it is the length of the array                                   |
| `line`s with `line { etc }`                     | array of objects, one kind per line before `etc`                         |
| `line`s without it (`K_POINTS automatic`)       | a single object                                                          |
| empty `syntax` (`K_POINTS gamma`)               | `null`                                                                   |
| `choose { when ... }`                           | `anyOf`; cases that hold only a message are skipped                      |

All properties sit in `properties`, so `additionalProperties: false` holds and Python models
(datamodel-codegen) get every field.

### Overrides

`manifest/espresso/<version>/<program>/overrides.json`: one RFC 7386 merge patch per file,
applied last; each entry has its reason in `manifest/espresso/README.md`. An override of a
property the generator does not produce is dropped with a warning, so a key removed upstream
cannot come back. For 7.2: `max_seconds` and `adaptive_thr` defaults written as text upstream,
`verbosity` synonyms documented only in prose, `system.required` (upstream marks `gcscf_mu`
REQUIRED although it is needed only with `lgcscf`), `efield_cart` kept as a `$ref` to
`core/primitive/array_of_3_numbers.json`, and the existing descriptions of `ibrav`, `esm_bc`
and `restart_mode`, which other schemas `$ref` (a generated description would be copied into
every job, workflow and material model).

## 7.2: conforming to the existing schemas

Generated from `qe-7.2`, the namelists have every key of the hand-written files, the same `$id`s
and paths (the `$ref`s from context providers and material metadata resolve unchanged), and
outside pw.x no model changes. The rule applied: keep a choice of representation the existing
files made (through an override); follow QE where the existing files contradict its
documentation. What changes:

- **Now valid**: `celldm`, `A`…`cosBC`, `ion_dynamics`, `cell_dynamics` (rejected before, see
  "The problem"); `celldm` together with `A`…`cosBC` is rejected.
- **Types/shapes per QE**: `nstep`, `iprint`, `gdir`, `nppstr` integer; `starting_charge`,
  `london_c6`, `london_rvdw` arrays over species; `angle1`/`angle2` not limited to one item.
- **Enums per QE**: `ion_dynamics` all of `bfgs damp fire verlet langevin langevin-smc beeman`,
  `cell_dynamics` all of `none sd damp-pr damp-w bfgs pr w`, `cell_dofree` gains `z`, `yz`; the
  per-calculation cases are in the descriptions. The `bfgs` default of both is dropped: it holds
  only for relaxations.
- **Defaults per QE**: added `conv_thr_init`, `conv_thr_multi`, `mixing_beta`, `efield`,
  `ecutvcut`; dropped `nstep` = 1 (QE: 50 except scf/nscf/bands) and `nqx1` = 0 (QE: the k-point
  mesh); `title` is `' '`.
- **New**: descriptions on about 35 parameters that had none, and per-option documentation everywhere.

- **Cards**: `K_POINTS` grid fields and the `CELL_PARAMETERS` option get their own descriptions
  (copied from other fields before); `X`, `v1`…`v3` and the `K_POINTS` fields are required; `nks`
  is dropped; `HUBBARD` rows are required and plain DFT+U rows validate.
- **`pw.x.json`**: `FCP` and `RISM` are added, nullable like `IONS` and `CELL`.

No code imports the pw.x models and no stored data uses the reshaped keys (checked across
`exabyte-libs`), so nothing downstream breaks.

## Measured against the hand-written 7.2 schemas

Generated from `qe-7.5`, compared property by property:

- Every key of the 7.2 files is generated, except `Hubbard_alpha` and `diago_ppcg_maxiter`,
  which QE removed after 7.2. `&IONS` gains its 7 missing keys; `&FCP` (12) and `&RISM` (39)
  are new.
- The enum, type and array-shape differences listed under "The problem" come out as QE
  documents them.
- Lost on purpose: `starting_magnetization` bounds `-1..1` (QE 7.5 also accepts |m| ≥ 1 as a
  moment); `efield_cart` is an inline 3-array instead of a `$ref` to `array_of_3_numbers`.
- Not yet reproduced: per-calculation choices of `ion_dynamics`/`cell_dynamics` (and their
  defaults, `bfgs` for relaxations). Generated as one enum, with the cases in the description.

## Still to do

1. **7.5**: regenerate with `--tag qe-7.5 --version 7.5`, copy the overrides, and move the example
   and every `$ref`. It replaces 7.2, since both would export the same TypeScript type names.
2. **Other cards**: `OCCUPATIONS`, `CONSTRAINTS`, `ATOMIC_VELOCITIES`, `ATOMIC_FORCES`,
   `ADDITIONAL_K_POINTS`, `SOLVENTS`.
3. **Rules across namelists** in `pw.x.json`, where `CONTROL` is visible: `if`/`then` restricting
   `ion_dynamics`/`cell_dynamics` by `CONTROL.calculation`.
4. **Consumers**: `parsers` (`stdin/parser.py`) and the tests of `ave` (input auto-suggestions)
   name the 7.2 `$id` and move to 7.5 with the ESSE release that contains it.
5. **Freshness check in CI**: regenerate and diff, as is done for the Python models.
6. **Other programs** (ph.x, pp.x, projwfc.x, ...): same generator, other `.def` files.

## Open questions

- Per-option documentation is flattened into `description`. Autocomplete would show it better
  per value; the choices are `oneOf` of `const` + `description` (changes `enum` for consumers and
  models) or a non-standard keyword beside `enum`.
- Should `qe-7.6` and later also record `units`/`dimensionality`? ESSE already uses `units`
  in other schemas.
- The generator ships inside the `mat3ra-esse` wheel. It is small and has no dependency beyond
  the standard library; moving it out is easy if that is unwanted.
