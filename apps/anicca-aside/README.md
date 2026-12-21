# Anicca Aside

Opening the panel starts a local session. Only a visible panel in the focused window counts time on the current tab and recent tab switches. **Check now** is the only way to request a suggestion.

**Pause counting** clears the current suggestion and both counters. Switching tabs, changing focus or hiding and showing the panel cannot resume counting. **Resume counting** starts fresh. Closing the panel discards the session. No browsing content, counters or preferences are stored or transmitted.

Run `node --test tests/*.test.mjs` from this directory. These tests cover local behavior and the permissions in the manifest. They do not establish Chrome Web Store distribution.

## Optional reflection

A suggestion can be followed by a private check-in. It starts off for every suggestion. Checking the box acknowledges that specific suggestion and opts in to reflecting on it locally. Trying a step and feeling better are independent, optional self-reports. A blank answer means unknown. Silence, displaying a message and pressing **Check now** never count as acknowledgment or benefit.

Unchecking the box clears both answers. Checking again, switching tabs, losing focus, hiding the panel, pausing or closing it discards the check-in. The panel uses only its current in-memory controls. No research consent, remote receipt, Manager decision or evidence of sustained change is inferred.

## Language and control labels

Use the same browser language for the suggestion, counting status, pause and resume buttons, acknowledgment and optional answers. Support English, Japanese, Spanish and French with the existing English fallback. Set the document language for screen readers. Changing the display language must not change the stored option values, initial unanswered state, or how a person clears their answers. Keep all copy in the existing panel files. No extra permissions, downloads or persistence.
