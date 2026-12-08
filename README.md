# Telephony Watermark Replay

This package replays the **recorded EVS codec conformance counts** used to qualify one tool in the voice-watermark study. It does not run the codec, regenerate test vectors, score or modify audio, or reproduce the study's watermark-detection conclusions.

## Run from a clean extraction

Use Linux and CPython 3.12. No downloads or third-party packages are needed. Extract the reader without Git metadata. Set `READER_PIN` to the SHA-256 of `TREE.json` from the independently reviewed source or release receipt. Then run from the reader root:

```sh
python3.12 -I -B replay.py verify --manifest-sha256 "$READER_PIN"
python3.12 -I -B replay.py replay --manifest-sha256 "$READER_PIN"
PYTHONNOUSERSITE=1 python3.12 -B -m unittest -v test_replay
python3.12 -I -B replay.py verify --manifest-sha256 "$READER_PIN"
```

Successful replay prints JSON; failure to validate the package or match the reference exits nonzero. The reader writes no files. The included CI workflow verifies consistency against its checked-out commit's manifest; use an independently obtained pin to verify a particular reviewed snapshot.

## What the result covers

The reader counts recorded pass flags for 3,589 checks across five conformance categories: EVS encoder and decoder, interoperability encoder and decoder, and jitter-buffer decoder. Each category's denominator is its own number of recorded checks. The overall count combines those disjoint categories. None of these denominators measures calls or audio clips in the detection study. The replay does not re-grade an outcome, qualify a new build, or measure detector performance. There is no full experiment profile.

See [DATA.md](DATA.md) for the input and comparison contract, [NOTICE.md](NOTICE.md) for scope and release status, and [LICENSE](LICENSE) for the retained proposed licence text.
