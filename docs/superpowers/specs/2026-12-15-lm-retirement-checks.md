# R-04 · English Life Manager retirement checks

The [startup record](../../../.agents/startup-context.json) marks the public service retired. Its product URL is an evidence record. The [release verifier](../../../products/anicca-products/apps/landing/scripts/apply-lm-retirement-evidence.mjs) rejects links, scripts, forms and commercial links in the English source. Two tests currently demand a founder link and three signup links in this record.

Verify the English source at /lm against the product URL, context version and digest, retirement statement, search exclusion, release restrictions and manifest mapping. Keep the five other founder-link checks and the Japanese template checks. The template is stored separately from live routing. Do not change a public page, pin, redirect or offer.

The existing Landing PR build must run the marketing suites on incoming changes. With a clean checkout the full suite must pass. In a temporary copy, adding a signup link, changing a context digest or losing a current founder link must each fail even after the manifest is rehashed.
