# Phase06 checkpoint gateway repository identity

The gateway must accept signed GitHub Actions identities from
`Daisuke134/anicca` for the exact main-branch Phase06 service workflow.
Both scheduled and manual runs must pass the existing claim checks.
Reject the retired repository and workflow names together and independently,
even when immutable IDs still match. Keep signature, audience, issuer,
immutable IDs, branch, runner, event, revision and time checks unchanged.

Verify with local signed tokens and the offline checkpoint suite. This change
does not deploy the function, migrate state, acquire a lease or retry a cycle.
