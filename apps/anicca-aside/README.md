# Anicca Aside

Opening the panel starts a local session. Only a visible panel in the focused window counts time on the current tab and recent tab switches. **Check now** is the only way to request a suggestion.

If focus changes while Chrome is identifying the panel’s window, the latest focus event takes precedence over the initial window snapshot. Counting starts only after the window is identified. If the lookup fails, the panel stays quiet.

**Pause counting** clears the current suggestion and both counters. Switching tabs, changing focus or hiding and showing the panel cannot resume counting. **Resume counting** starts fresh. Closing the panel discards the session. No browsing content, counters or preferences are stored or transmitted.

Run `node --test tests/*.test.mjs` from this directory. These tests cover local behavior and the permissions in the manifest. They do not establish Chrome Web Store distribution.

## Optional reflection

A suggestion can be followed by a private check-in. It starts off for every suggestion. Checking the box acknowledges that specific suggestion and opts in to reflecting on it locally. Trying a step and feeling better are independent, optional self-reports. A blank answer means unknown. Silence, displaying a message and pressing **Check now** never count as acknowledgment or benefit.

Unchecking the box clears both answers. Checking again, switching tabs, losing focus, hiding the panel, pausing or closing it discards the check-in. The panel uses only its current in-memory controls. No research consent, remote receipt, Manager decision or evidence of sustained change is inferred.

## Language and control labels

Use the same browser language for the suggestion, counting status, pause and resume buttons, acknowledgment and optional answers. Support English, Japanese, Spanish and French with the existing English fallback. Set the document language for screen readers. Changing the display language must not change the stored option values, initial unanswered state, or how a person clears their answers. Keep all copy in the existing panel files. No extra permissions, downloads or persistence.

## Local Chrome package

The package check rejects direct calls to fetch, sendBeacon, XMLHttpRequest, WebSocket and EventSource even when the destination comes from a variable. This static check does not execute extension code or contact any destination.

Run `python3 store/build_store_zip.py --check` to validate without writing files. Run `python3 store/build_store_zip.py` to create a versioned ZIP and SHA-256 checksum under `store/dist/`. Keep both out of Git. With unchanged inputs and the same toolchain, repeated builds must produce identical bytes.

The ZIP contains only the manifest, background worker, intervention policy, panel HTML and JavaScript, the 16, 32, 48 and 128 pixel PNG icons, and a byte-for-byte copy of the repository’s MIT notice as `LICENSE` at the ZIP root. Both validation and packaging reject a missing, symlinked or blank repository `LICENSE`. It retains the sidePanel-only permission and disables incognito access. Building the ZIP does not submit it to the Chrome Web Store.
