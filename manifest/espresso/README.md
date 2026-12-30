# Quantum ESPRESSO schema overrides

`<version>/<program>/overrides.json` holds the corrections applied to the schemas generated from
Quantum ESPRESSO's helpdoc definitions (`PW/Doc/INPUT_PW.def` for pw.x) by

```bash
python -m mat3ra.esse.generators.espresso --tag qe-7.2 --version 7.2
./generate_python_models.sh
```

Keys are schema file names (`system` for `system.json`); each value is a JSON Merge Patch
(RFC 7386): objects merge, `null` deletes a key, and any other value, lists included, replaces the
generated one. An override for a property the generator does not produce is ignored with a
warning, so a key removed upstream cannot come back through a stale override.

Add an override only for what the definition file cannot express, or to keep a representation
ESSE already uses. Give the reason here.

The namelists, the `ATOMIC_SPECIES`, `ATOMIC_POSITIONS`, `K_POINTS`, `CELL_PARAMETERS` and `HUBBARD`
cards, and the main schema `pw.x.json` are all generated. Do not edit them by hand.

## 7.2/pw.x

| file               | path                         | reason                                                                                                                                      |
| ------------------ | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------- |
| `control`          | `properties.restart_mode`    | keeps the existing (empty) description: other schemas `$ref` this property, see below                                                       |
| `control`          | `properties.max_seconds`     | upstream default is free text: `1.D+7, or 150 days, i.e. no time limit`                                                                     |
| `control`          | `properties.verbosity.enum`  | `'debug'`, `'medium'`, `'default'`, `'minimal'` are accepted synonyms, documented only in prose                                             |
| `electrons`        | `properties.adaptive_thr`    | upstream default is written `.FALSE` (missing the closing dot), which is not a Fortran literal                                              |
| `electrons`        | `properties.efield_cart`     | keeps the shared `core/primitive/array_of_3_numbers.json` instead of an inline array of 3 numbers                                           |
| `system`           | `properties.ibrav`, `esm_bc` | keeps the existing descriptions: other schemas `$ref` these properties, see below                                                           |
| `system`           | `required`                   | upstream marks `gcscf_mu` REQUIRED, but only when `lgcscf = .true.`; requiring it would reject every input                                  |
| `atomic_positions` | `card_option.default`        | upstream default is free text: `(DEPRECATED) alat`                                                                                          |
| `atomic_positions` | `values`: `x`, `y`, `z`      | keeps the existing description: other schemas `$ref` `values`, and upstream repeats a page about expressions and Wyckoff positions for each |
| `atomic_positions` | `values`: `if_pos(1..3)`     | keeps the shared `core/primitive/integer_one_or_zero.json`; upstream gives the 0 or 1 limit only in prose                                   |
| `cell_parameters`  | `values`: `v1`, `v2`, `v3`   | keeps the shared `core/primitive/array_of_3_numbers.json` and one description per vector                                                    |

Context providers, material metadata and the boundary-conditions data provider `$ref`
`system.json#/properties/{ibrav,nat,ntyp,esm_bc}` and `control.json#/properties/restart_mode`. A
description generated there is copied into every model built from those schemas (job, workflow,
material, ...), so these keep their existing text; drop the overrides to publish the QE
documentation everywhere.

`K_POINTS` has no default option: upstream misspells it (`tbipa`), so it only appears, as written
there, at the end of the description. `nks` is not a field of `K_POINTS`: it is the length of
`values`.
