# FinLab documentation examples and checks

These rules cover the files under `skills/finlab/`. Readers paste the examples straight into Python, so everything must match the finlab implementation.

## Documentation Quality Standards

- Code examples run as pasted: every import, no placeholders or pseudo-code, realistic values (`stop_loss=0.08`, not `x = 1`), and the whole path from data fetch to result.
- Every documented function gives its exact signature with type hints, each parameter (type, required or default, meaning), the return type and what it contains, and one working example. Document nonstandard behavior.
- Each concept is explained in one file. Other files link to it with a relative link, such as `[backtesting-reference.md](../skills/finlab/backtesting-reference.md)`.
- Order content by how often it is needed: the common case first, advanced options next, edge cases last.
- Describe what a method returns and when to use it ("Returns boolean DataFrame where True marks top N values per row"), not "Use this method to improve your strategy".
- Use tables for structured data. List prerequisites and explain error scenarios.

## File-Specific Guidelines

- `SKILL.md`: prerequisites (installation, FinLab login), a working quick start under 20 lines, and every reference file with a one-line description. No detailed reference content.
- `dataframe-reference.md`: emphasize methods that standard pandas lacks, and show method chaining.
- `backtesting-reference.md`: the full `sim()` signature, `Report` methods documented separately, and the mapping table between `metrics.X()` and `get_stats()['Y']`.
- `factor-examples.md`: grouped by category (technical, fundamental, chip and so on); each example has a title, a brief description and complete code.
- `factor-analysis-reference.md`: signatures and workflows, IC interpretation, and the warning about Shapley value computational complexity.
- `best-practices.md`: DO/DON'T pairs with concrete examples, why each anti-pattern is wrong, and error messages with their solutions.
- `machine-learning-reference.md`: the complete workflow from feature to backtest, look-ahead bias warnings, and `feature.combine` versus `data.indicator` guidance.

## Quality Gates

A documentation change is complete when:

1. Every changed example has been run in Python, and signatures, defaults and return types match the finlab source.
2. Links resolve and nothing points at a removed section.
3. Terminology matches the other files and the markdown renders correctly.
4. Any tracked documentation task the change closes is updated.

Make changes that solve a real reader problem and follow the patterns of the other files. Commit one logical change at a time with the message `<file>: <what changed>`, for example `backtesting-reference.md: Add trail_stop parameter docs`.

## US factor examples

Edit the one-line assignments in `examples/us_factors.py`. In a skill, put `<!-- us: close momentum -->` immediately above a Python fence to generate the named assignments already in that block. Run `node examples/render.mjs --write` and commit the complete Markdown. Check with `node examples/render.mjs` and `python tests/test_us_factors.py` (pandas). The website uses the same expressions via `{{us.momentum}}` in Markdown.
