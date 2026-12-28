# Contributing

Small, focused changes are welcome.

1. Open an issue first for anything larger than a bug fix, so we agree on scope.
2. Add a test that fails before your change and passes after it.
3. Run the suite: `python -m unittest discover -s tests -v`
4. Keep it dependency-free (standard library only, Python 3.10+).

Good first issues: new masking rules for common log shapes, with a test
showing two lines that should cluster together.
