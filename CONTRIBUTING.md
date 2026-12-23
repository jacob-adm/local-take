# Contributing

## Tests

```sh
python3 -m unittest discover -s tests
```

The suite needs ffmpeg. It runs takes with a stand-in engine that is a real process, so refusals,
the disk floor, the lock and `stop` are tested on real processes without the model. It also checks
that the usage, limits, defaults and links in the documentation match the code. It downloads nothing.

A test that starts a take in the background is skipped when the Mac has too little free memory or
disk, and on Linux.

## Contributing

Changes reach `main` only through pull requests.

1. Fork the repository and create a branch.
2. Make the change with a test that fails without it, then run `python3 -m unittest discover -s tests`.
3. Open a pull request against `main`. CI runs the tests on macOS with Python 3.9 and 3.13, and builds
   and tests the package on Linux; the required checks must pass before merging. Pull requests are
   merged with a merge commit.

Keep local-take standard-library-only. A new engine or model version changes `local_take/pack.json`
and needs a real take on a Mac before it is merged.
