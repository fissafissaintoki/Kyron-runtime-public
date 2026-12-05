# KYRON DJ Operator: GitHub Pages setup and evidence

## One-time repository prerequisite

A repository administrator must open
[Settings > Pages](https://github.com/fissafissaintoki/Kyron-runtime-public/settings/pages)
and select **Build and deployment > Source > GitHub Actions**.
Keep the existing `KYRON DJ Operator Pages` workflow; no additional starter
workflow or credential is needed.

The workflow reads an existing Pages configuration with
`actions/configure-pages@v5` and `enablement: false`. It deliberately does not
enable Pages or change repository settings. The automatic workflow token is
not used for administrative setup, and this fix adds no permissions or secrets.
If the source is already set correctly, inspect the failed action's error and
the repository or organization policy that governs Pages access.

## Build, deployment and proof remain separate

1. Pull requests generate and verify the release manifest, run the regression
   suite, and assemble the site. They do not configure, upload or deploy Pages.
2. The existing main-branch push or manual workflow path requires the successful
   contract and build jobs. A configuration failure still fails the build and
   blocks deployment. The explanatory step does not turn a failed action green.
3. Deployment retains the `github-pages` environment and its protection rules.
4. A production receipt is written only after the deployed application and its
   public release manifest pass the existing live checks.

After the administrator completes the prerequisite, run the existing reviewed
workflow for the intended main revision and inspect its actual result. A green
pull-request build or a successful settings change alone is not live proof.

## Recorded audit status — 2026-12-05

Baseline: `8d896e31365c049c0c405603456a052a44dee375`.

- [Inspected deployment run](https://github.com/fissafissaintoki/Kyron-runtime-public/actions/runs/47295594012/job/144914323853):
  Pages configuration failed with `Resource not accessible by integration` while
  automatic enablement was requested.
- The administrator setting was not verified through an authenticated settings
  session during this audit. **SETUP_UNVERIFIED**.
- This workflow correction does not itself configure Pages, execute a deployment
  or establish that the public DJ application is reachable. **LIVE_UNVERIFIED**
  until a later successful workflow supplies its own evidence.

These statuses describe this Pages release path, not the separate public MCP
runtime. Preserve the failed run as evidence; do not relabel it as successful.

## Upstream references

- [GitHub: configuring a publishing source](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
- [GitHub: using custom workflows with Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- [configure-pages v5 inputs](https://github.com/actions/configure-pages/blob/v5/action.yml)
