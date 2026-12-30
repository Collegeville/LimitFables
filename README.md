# LimitFables

A daily calculus puzzle built around the classic slips: the chain rule's missing factor, the forgotten + C, 0/0 taken as an answer, a series summed that never settles. Each puzzle has four choices; one is right, and each of the other three is exactly what a named slip produces. It is part of the Math Fables shelf, and is built on [FablesCore](https://github.com/Collegeville/FablesCore).

> **Spoiler notice:** the puzzles and their answers are open content, and you're welcome to browse them. Reading ahead will spoil your own fun, so play first: [play LimitFables](https://collegeville.github.io/LimitFables/).

## Concepts

| Concept | Common slips |
| --- | --- |
| Limits (`limits`) | Taking 0/0 as an answer; looking from only one side; letting constant terms decide a limit at ∞ |
| Derivatives (`derivatives`) | The dropped factor (power and chain rules); the product or quotient of derivatives; keeping a constant |
| Integrals (`integrals`) | The forgotten + C; reversing the power rule the wrong way; the bounds; area below the axis |
| Applications (`applications`) | Height for slope; position for velocity; forgetting dr/dt in related rates; the best x for the best value |
| Series (`series`) | Summing a series that diverges; using a/(1 − r) outside \|r\| < 1; starting at the wrong term; trusting terms that go to 0 |
| Mixed (Sunday capstones) | Several of these at once: tangent lines, the fundamental theorem, a derivative as a limit, improper integrals, a minimum |

Every puzzle ends with a one-line moral. Players get two tries.

## Preview

In GitHub Desktop, choose **Repository > Show in Finder** and double-click `index.html`. Add `?date=2026-12-10` to the end of the address to play another day; the bank covers 2026-12-10 through 2027-03-07. To read every puzzle with its answer and explanation, double-click `review.html` instead.

## How the puzzles are made and checked

Nothing is typed as an answer: everything is computed, and computed twice.

- **Templates.** Puzzles come from the templates in `tools/templates.py`: 34 across the five concepts at levels 1 to 3, and 5 Sunday capstones. Each draws a few values from a seeded random stream (powers, coefficients, bounds, ratios), works out the right answer by hand-written rules, and works out each wrong choice by applying its named slip. Every label is written in plain Unicode (x², √, ∫, π) by the templates themselves, never printed by sympy, so the bank doesn't depend on sympy's printer.
- **The checker.** `tools/check.py` rebuilds each problem from the drawn values and solves it again with [sympy](https://www.sympy.org/): limits from both sides with `sympy.limit`, derivatives with `sympy.diff`, definite integrals and series with `sympy.integrate` and `sympy.summation`, optima by solving f′ = 0. An antiderivative is checked the other way round: a choice is right only if it carries + C and differentiating it gives back the integrand. A draw is rejected, and new values drawn, if the template's answer disagrees with sympy, if a wrong choice is secretly right, or if two choices are equal in words or in value. The build prints how many draws each check rejected.
- **The builder.** `node tools/build-bank.js` (or ask Claude to) plans the weeks, sends every slot to the checker in one batch over stdin, and writes `puzzles/bank.js`. Python 3 and sympy 1.14.0 are needed.
- **Weeks.** Each week takes two templates from each of levels 1, 2 and 3, spread over the concepts, and climbs from Monday to Saturday by difficulty; Sunday is a capstone that mixes several ideas. In the daily track a template returns only after four weeks, with new values, and no two puzzles anywhere in the bank are alike.
- **Difficulty** is scored from the template's level, its reasoning steps and the size of its expressions.
- **The bank** has thirteen weeks of daily puzzles, less the three days before launch (88, from Thursday 2026-12-10 through 2027-03-07) and 107 Unlimited puzzles: three from each template and one from each capstone. `test/fixtures/bank-v1.json` pins the first edition: later editions append weeks and Unlimited puzzles and never change a published puzzle, its ID or its number. The three puzzles laid out for the days before launch are held for 2027-03-22, 23 and 31, which makes 91 daily puzzles in the file. **Every day is filled only through 2027-03-07**; after that, FablesCore replays the collection on days without a new puzzle, until more weeks are added.

To add puzzles: add templates, append a new block of weeks and Unlimited slots after the last ones (as CodeFables' editions do), rebuild, and pin the old bank in a new fixture.

## Publishing

`.github/workflows/publish.yml` runs just after midnight US Central every day, on every push to `main`, and on demand. It installs sympy 1.14.0, runs the tests, builds `dist/` with `tools/build-site.js`, and deploys to GitHub Pages. Only daily puzzles through today are published, so tomorrow's answers cannot be read from the site.

## One-time settings

On the GitHub website, in this repo:

1. **Settings > Pages > Source:** choose **GitHub Actions**.
2. **Settings > Actions > General > Workflow permissions:** tick **Allow GitHub Actions to create and approve pull requests**, so the FablesCore update workflow can open pull requests.

## FablesCore

The `fables-core` folder is a copy of FablesCore (see `fables-core/VERSION`). The **Update FablesCore** workflow checks weekly for a newer release and opens a pull request with it.

## Decisions

- Puzzles use real numbers unless they say otherwise, and √ always means the principal (non-negative) root; Help says so once.
- sympy is pinned (1.14.0) in the publish workflow, so a rebuild gives the same bank everywhere.
- The color is a deep red: the indigo first suggested for this game is already ChordFables' color.
- Two tries per puzzle.

## Tests

`npm test` (Node 20 or later, python3 and sympy). It rebuilds the bank, so every answer is checked again with sympy, and checks it matches the committed file; checks the bank against the core's rules; checks that every explanation names the slip behind each wrong choice, that templates don't repeat within four weeks, and that the first edition is unchanged; plants errors (including a missing + C) to show the checker catches them; and checks the published-site build.

## License

Code is under the [MIT License](LICENSE). Documents, written content, images, audio, and video are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see [LICENSE-CONTENT](LICENSE-CONTENT). © 2026 Michael A. Heroux.

## Image policy

No photos or likenesses of any real person, living or dead, appear in this repo or on anything built from it. All images are created together with Claude, so Michael A. Heroux owns them and they are licensed CC BY 4.0. The only exception is Michael himself: his standard professional portrait and an occasional informal photo. Any other exception needs Michael's explicit approval for that specific case. Future contributors, including AI coding sessions, must follow this policy.
