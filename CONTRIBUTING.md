# Contributing

```sh
python3 -m unittest discover -s tests
```

The suite needs ffmpeg. It runs takes with a stand-in engine that is a real process, so refusals,
the disk floor, the lock and `stop` are tested on real processes without the model. It downloads
nothing.

Changes reach `main` only through pull requests, with a test that fails without the change. Keep
local-take standard-library-only. A new engine or model version changes `local_take/pack.json` and
needs a real take on a Mac before it is merged.
