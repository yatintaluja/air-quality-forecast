# Security policy

## Reporting a vulnerability

Please report privately, not in a public issue:

1. Open the **Security** tab of this repository.
2. Choose **Report a vulnerability** and describe the problem.

That opens a private advisory only the maintainer can see. If the Security tab does not offer that option, open a normal issue that says only that you have a security report and asks for a private channel, without the details.

Please include what you did, what happened, and what you think the impact is. A proof of concept helps but is not required.

## What is in scope

- The static site in `web/` (the map and the how-it-works page).
- The Python pipeline in the repository root and `scripts/`.
- The GitHub Actions workflows in `.github/workflows/`.
- The data files shipped in `data/`.

## What is out of scope

- **Upstream services**: Open-Meteo, aqi.in, NASA FIRMS, NASA GIBS, GeoNames, BigDataCloud, OpenStreetMap, OpenFreeMap, OpenAQ. Report those to the service that runs them.
- **Third-party libraries** loaded by the page (MapLibre GL JS, Leaflet) and the basemaps. Report those upstream; tell us here if the way we use them is the problem.
- **The WAQI token.** `data/waqi-config.js` is served to every visitor of the live site, so the token is public by design: it only reads public station data, and it can be replaced at any time. A public token is not a vulnerability in this repository. Do not paste it into an issue.

## How we respond

This is a personal project with one maintainer. Reports are handled on a best-effort basis, usually within a week. There is no bug bounty and no guaranteed fix window. If a report is valid we will fix it, credit you if you want, and describe the fix in the release notes.

## Hardening already in place

- No secrets in the repository; the optional WAQI token file is gitignored and only an example is shipped.
- CI runs on every push and pull request: lint, a model regression test, and a link check.
- CodeQL code scanning and Dependabot alerts are enabled for this repository.
- Secret scanning with push protection is enabled once the repository is public (GitHub does not offer push protection on private repositories without a paid plan).

## Supported versions

The `main` branch only. There are no maintained release branches.
