#!/usr/bin/env python3
"""Verify already-published DJ reference bytes against the frozen public release."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import build_opener, HTTPRedirectHandler, Request

if __package__:
    from .verify_release import APPROVED_DJ_PAYLOAD, APPROVED_DJ_RELEASE_ID
    from .generate_dj_operator_release import generate_manifest
else:
    from verify_release import APPROVED_DJ_PAYLOAD, APPROVED_DJ_RELEASE_ID
    from generate_dj_operator_release import generate_manifest

PUBLIC_URL = 'https://fissafissaintoki.github.io/Kyron-runtime-public/'
MAX_BYTES = 2 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch(url: str) -> bytes:
    opener = build_opener(NoRedirect())
    with opener.open(Request(url, headers={'User-Agent':'KYRON-Public-Byte-Verifier'}), timeout=12) as result:
        data = result.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('Public file exceeds verification bound')
    return data


def verify(public_url: str, get=fetch) -> list[str]:
    if public_url.rstrip('/') + '/' != PUBLIC_URL:
        raise ValueError('Unapproved public target')
    expected_manifest = generate_manifest()
    expected_bytes = (json.dumps(expected_manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    observed_bytes = get(PUBLIC_URL + 'release-manifest.json')
    if observed_bytes != expected_bytes or expected_manifest.get('release_id') != APPROVED_DJ_RELEASE_ID:
        raise ValueError('Public manifest differs from frozen release reference')
    checked = []
    for path, expected in sorted(APPROVED_DJ_PAYLOAD.items()):
        if hashlib.sha256(get(PUBLIC_URL + path)).hexdigest() != expected:
            raise ValueError(f'Public byte mismatch: {path}')
        checked.append(path)
    return checked


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--public-url', required=True)
    parser.add_argument('--receipt', type=Path)
    parser.add_argument('--source-commit')
    args = parser.parse_args()
    try:
        if args.receipt and (not args.source_commit or not re.fullmatch(r"[0-9a-f]{40}", args.source_commit)):
            raise ValueError("A full source commit is required for a receipt")
        files = verify(args.public_url)
        if args.receipt:
            receipt = {
                "schema": "kyron.dj-public-byte-receipt.v1",
                "release_id": APPROVED_DJ_RELEASE_ID,
                "source_commit_of_verifier": args.source_commit,
                "public_url": PUBLIC_URL,
                "verified_at_utc": datetime.now(timezone.utc).isoformat(),
                "scope": "PUBLIC_PAYLOAD_BYTE_INTEGRITY_ONLY",
                "status": "PASS",
                "files": {path: APPROVED_DJ_PAYLOAD[path] for path in files},
            }
            args.receipt.write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    except (ValueError, OSError, UnicodeError) as exc:
        print(f'PUBLIC BYTE VERIFICATION RED: {type(exc).__name__}')
        return 1
    print(f'PUBLIC BYTE VERIFICATION GREEN: {len(files)}/{len(APPROVED_DJ_PAYLOAD)} files')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
