// #1406/#1411 consent gate.
// metadata.consent_scope present and empty means the user has not consented to any
// recording scope: store nothing and send nothing. A missing key marks a legacy user
// from before consent collection; current behavior continues until the app collects
// consent (app-side work is pending design approval).
export function consentAllows(metadata) {
  const scope = metadata?.consent_scope;
  if (Array.isArray(scope)) return scope.length > 0;
  return true;
}

export function consentScopeOf(metadata) {
  const scope = metadata?.consent_scope;
  return Array.isArray(scope) ? scope : [];
}
