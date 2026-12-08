# Copyright (c) Meta Platforms, Inc. and affiliates.
#
# This source code is licensed under the MIT license found in the
# LICENSE file in the root directory of this source tree.

"""Test the complete recorded conformance reader."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from typing import ClassVar, TYPE_CHECKING

if TYPE_CHECKING or __package__:
    from . import replay
else:
    import replay


class ReplayTest(unittest.TestCase):
    packaged_root: ClassVar[Path | None] = None

    def setUp(self) -> None:
        home = self.packaged_root or Path(__file__).absolute().parent
        self.pin = replay.digest((home / replay.MANIFEST).read_bytes())
        manifest, self.files = replay.snapshot(home, self.pin)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name, blob in {**self.files, replay.MANIFEST: manifest}.items():
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(blob)
            p.chmod(0o644)

    def repin(self, name: str, data: object) -> str:
        blob = json.dumps(data).encode()
        (self.root / name).write_bytes(blob)
        p = self.root / replay.MANIFEST
        manifest = replay.decode(p.read_bytes())
        for row in manifest["files"]:
            if row["path"] == name:
                row.update(bytes=len(blob), sha256=replay.digest(blob))
        packed = json.dumps(manifest).encode()
        p.write_bytes(packed)
        return replay.digest(packed)

    def test_clean_replay_repeats(self) -> None:
        expected = replay.decode(self.files[replay.REFERENCE])
        for _ in range(2):
            self.assertEqual(
                replay.run(self.root, self.pin, "replay")["conformance"], expected
            )
        self.assertEqual(replay.snapshot(self.root, self.pin)[1], self.files)

    def test_repinned_changed_outcome_fails(self) -> None:
        obs = replay.decode(self.files[replay.INPUT])
        outcomes = obs["categories"]["evs_encoder"]
        obs["categories"]["evs_encoder"] = "0" + outcomes[1:]
        pin = self.repin(replay.INPUT, obs)
        replay.run(self.root, pin, "verify")
        changed = replay.recount((self.root / replay.INPUT).read_bytes())
        self.assertEqual(changed["overall"]["passed"], changed["overall"]["checks"] - 1)
        with self.assertRaisesRegex(ValueError, "outcomes differ"):
            replay.run(self.root, pin, "replay")

    def test_denominator_and_category_fail_closed(self) -> None:
        blob = self.files[replay.INPUT]
        for transform in (lambda s: s[1:], lambda s: "x" + s[1:]):
            obs = replay.decode(blob)
            obs["categories"]["evs_encoder"] = transform(
                obs["categories"]["evs_encoder"]
            )
            with self.assertRaisesRegex(ValueError, "outcomes or denominator"):
                replay.recount(json.dumps(obs).encode())
        obs = replay.decode(blob)
        del obs["categories"]["evs_encoder"]
        with self.assertRaisesRegex(ValueError, "categories differ"):
            replay.recount(json.dumps(obs).encode())

    def test_reference_is_not_a_producer_input(self) -> None:
        expected = replay.recount(self.files[replay.INPUT])
        oracle = replay.decode(self.files[replay.REFERENCE])
        oracle["overall"]["checks"] += 1
        pin = self.repin(replay.REFERENCE, oracle)
        self.assertEqual(replay.recount(self.files[replay.INPUT]), expected)
        with self.assertRaisesRegex(ValueError, "outcomes differ"):
            replay.run(self.root, pin, "replay")

    def test_wrong_pin_and_changed_bytes(self) -> None:
        with self.assertRaisesRegex(ValueError, "trusted manifest pin"):
            replay.snapshot(self.root, "0" * 64)
        (self.root / replay.INPUT).write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError, "manifest mismatch"):
            replay.snapshot(self.root, self.pin)

    def test_missing_and_extra_members(self) -> None:
        extra = self.root / ".github/workflows/extra.yml"
        extra.touch()
        with self.assertRaisesRegex(ValueError, "workflow member"):
            replay.snapshot(self.root, self.pin)
        extra.unlink()
        (self.root / replay.INPUT).unlink()
        with self.assertRaisesRegex(ValueError, "undeclared reader member"):
            replay.snapshot(self.root, self.pin)

    def test_symlink_hardlink_and_bad_mode(self) -> None:
        p = self.root / replay.INPUT
        p.chmod(0o755)
        with self.assertRaisesRegex(ValueError, "invalid type, mode"):
            replay.snapshot(self.root, self.pin)
        p.chmod(0o644)
        target = Path(self.enterContext(tempfile.TemporaryDirectory())) / "alias"
        os.link(p, target)
        with self.assertRaisesRegex(ValueError, "link count"):
            replay.snapshot(self.root, self.pin)
        p.unlink()
        p.symlink_to(target)
        with self.assertRaises(OSError):
            replay.snapshot(self.root, self.pin)

    def test_duplicate_keys_or_paths_and_traversal(self) -> None:
        with self.assertRaisesRegex(ValueError, "duplicate JSON key"):
            replay.decode(b'{"schema":1,"schema":1}')
        m = replay.decode((self.root / replay.MANIFEST).read_bytes())
        m["files"].append(m["files"][0])
        with self.assertRaisesRegex(ValueError, "duplicate manifest"):
            replay.manifest_rows(json.dumps(m).encode())
        m["files"][0]["path"] = "../checks.json"
        with self.assertRaisesRegex(ValueError, "manifest member"):
            replay.manifest_rows(json.dumps(m).encode())

    def test_snapshot_bytes_are_stable(self) -> None:
        _, files = replay.snapshot(self.root, self.pin)
        (self.root / replay.INPUT).write_bytes(b"{}")
        self.assertEqual(
            replay.recount(files[replay.INPUT]), replay.decode(files[replay.REFERENCE])
        )
