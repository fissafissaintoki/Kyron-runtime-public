"""Synthetic, local-only checks for preservation of the historical release."""
from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import generate_dj_operator_release as generator
from scripts.verify_release import APPROVED_DJ_PAYLOAD, PublicReleaseError, verify_manifest, verify_repository

ROOT = Path(__file__).resolve().parents[1]


class FrozenReleaseBoundary(unittest.TestCase):
    def copied_payload(self, root: Path) -> Path:
        result = root / 'payload'
        shutil.copytree(generator.PAYLOAD_ROOT, result)
        return result

    def test_original_content_still_generates_identical_snapshot(self):
        manifest = generator.generate_manifest()
        self.assertEqual({row['path']: row['sha256'] for row in manifest['files']}, APPROVED_DJ_PAYLOAD)

    def test_changed_approved_file_not_reapproved(self):
        with tempfile.TemporaryDirectory() as d:
            payload = self.copied_payload(Path(d))
            with (payload / 'index.html').open('ab') as stream:
                stream.write(b'\n<!-- fixture -->\n')
            with patch.object(generator, 'PAYLOAD_ROOT', payload):
                with self.assertRaisesRegex(SystemExit, 'frozen public release'):
                    generator.generate_manifest()

    def test_additional_harmless_file_is_not_approved(self):
        with tempfile.TemporaryDirectory() as d:
            payload = self.copied_payload(Path(d))
            (payload / 'extra.md').write_text('Synthetic fixture only.')
            with patch.object(generator, 'PAYLOAD_ROOT', payload):
                with self.assertRaisesRegex(SystemExit, 'inventory'):
                    generator.generate_manifest()

    def test_cached_path_inside_release_cannot_escape_inventory(self):
        with tempfile.TemporaryDirectory() as d:
            payload = self.copied_payload(Path(d))
            cache = payload / '__pycache__'
            cache.mkdir()
            (cache / 'fixture.txt').write_text('Synthetic extra file')
            with patch.object(generator, 'PAYLOAD_ROOT', payload):
                with self.assertRaisesRegex(SystemExit, 'inventory'):
                    generator.generate_manifest()

    def test_stale_approval_rejected_even_with_recomputed_hash(self):
        manifest = generator.generate_manifest()
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            payload = self.copied_payload(root)
            file = payload / 'index.html'
            file.write_bytes(file.read_bytes() + b'\n<!-- fixture -->\n')
            for row in manifest['files']:
                if row['path'] == 'index.html':
                    row['sha256'] = hashlib.sha256(file.read_bytes()).hexdigest()
            target = root / 'release-manifest.json'
            target.write_text(json.dumps(manifest))
            with self.assertRaisesRegex(PublicReleaseError, 'frozen approved bytes'):
                verify_manifest(target, payload)

    def test_repository_missing_known_manifest_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'copy'
            shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.egg-info'))
            (root / 'releases/dj-operator-v0.1/release-manifest.json').unlink(missing_ok=True)
            with self.assertRaisesRegex(PublicReleaseError, 'required release manifest missing'):
                verify_repository(root)

    def test_unknown_release_inventory_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d) / 'copy'
            shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns('.git', '__pycache__', '*.egg-info'))
            (root / 'releases/unreviewed-fixture').mkdir()
            with self.assertRaisesRegex(PublicReleaseError, 'release not on the reviewed release inventory'):
                verify_repository(root)

    def test_payload_symlink_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            payload = self.copied_payload(root)
            outside = root / 'external.txt'
            outside.write_text('fixture')
            link = payload / 'link.txt'
            link.symlink_to(outside)
            with patch.object(generator, 'PAYLOAD_ROOT', payload):
                with self.assertRaisesRegex(PublicReleaseError, 'symlink'):
                    generator.generate_manifest()

class LiveByteReceiptBoundary(unittest.TestCase):
    def fixture_get(self, url):
        from scripts.verify_live_dj_release import PUBLIC_URL
        p = url.removeprefix(PUBLIC_URL)
        if p == 'release-manifest.json':
            return (json.dumps(generator.generate_manifest(), indent=2, sort_keys=True, ensure_ascii=False)+'\n').encode()
        return (generator.PAYLOAD_ROOT / p).read_bytes()

    def test_exact_live_bytes_match_reference(self):
        from scripts.verify_live_dj_release import verify, PUBLIC_URL
        self.assertEqual(len(verify(PUBLIC_URL,self.fixture_get)),8)

    def test_live_marker_does_not_replace_hash(self):
        from scripts.verify_live_dj_release import verify, PUBLIC_URL
        def modified(url):
            content=self.fixture_get(url)
            if url.endswith('/index.html'):
                content += b'\n<!-- fixture -->\n'
            return content
        with self.assertRaisesRegex(ValueError,'Public byte mismatch'):
            verify(PUBLIC_URL,modified)

    def test_wrong_public_target_is_not_contacted(self):
        from scripts.verify_live_dj_release import verify
        calls=[]
        def no_request(url):
            calls.append(url)
            raise AssertionError('Network must not be used')
        with self.assertRaisesRegex(ValueError,'Unapproved public target'):
            verify('https://wrong.invalid/',no_request)
        self.assertEqual(calls,[])

    def test_live_manifest_mutation_rejected(self):
        from scripts.verify_live_dj_release import verify, PUBLIC_URL
        def modified(url):
            if url.endswith('/release-manifest.json'):
                m=generator.generate_manifest(); m['approval']['owner_approved']=False
                return json.dumps(m).encode()
            return self.fixture_get(url)
        with self.assertRaisesRegex(ValueError,'Public manifest differs'):
            verify(PUBLIC_URL,modified)


if __name__ == '__main__':
    unittest.main()
