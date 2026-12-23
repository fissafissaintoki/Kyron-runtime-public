# KYRON public trust model

## Canonical authority

Only the repository owner's approved state in
`fissafissaintoki/Kyron-runtime-public` is part of the official public channel.
A fork, reupload, screenshot or modified package is outside that authority.

## Release proof

A downloadable artifact is official only when all of the following are true:

1. it is listed in this repository's changelog;
2. its release manifest has state `PUBLIC_APPROVED`;
3. every required gate is green;
4. the manifest records explicit owner approval and publication authorization;
5. every file matches its SHA-256 digest;
6. the repository's Public Release Gate succeeds.

A matching digest establishes that the examined bytes match the reference.
A manifest's approval fields are declarations, not an authenticated owner
signature. A passing check cannot independently establish whether the signer
approved a new revision, whether the deployed runtime matches source, or
whether all real-world security controls are enforced. The release channel
requires an independently controlled authorization boundary; the current
repository and deployment policy must be checked separately.

## Visibility and rights

Public bytes are technically copyable. Visibility is not an open-source
license. The applicable rights policy is recorded in `RIGHTS.md`, and
third-party material remains subject to `THIRD_PARTY_NOTICES.md`.
