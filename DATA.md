# Recorded checks

`checks.json` preserves one bit per recorded conformance check, in original order within each category. A `1` is a reported pass; a `0` is a reported failure. The category names describe conformance roles, not the commands, settings or paths used for any check. The projection drops all executions, input and output identities, hashes, vector data, timing, and error text. It contains no audio, watermark scores, models, or codec binaries.

`reference.json` contains the five published-style category counts and one combined count, projected from the frozen claim ledger. The categories and counts were cross-checked against the independently stored original run summary. `replay.py` accepts only the recorded flag bytes as input to the recount; the reference is decoded and compared afterwards. The manifest pins both inputs. Change a flag while keeping the same denominator and the replay fails even if the manifest is re-pinned.

All required recorded flags ship with this internal review candidate. There are no external dependencies, and the original experiments and data cannot be acquired or recreated through this reader.
