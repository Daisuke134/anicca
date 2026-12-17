# Gate 07 simulator diagnostic

Run the published keyboard and tab flow from the exact source in PR #10059 on a fresh GitHub-hosted iOS 26 simulator. Use the fixed onboarding helper to reach Home with synthetic input, notifications denied and research participation disabled. Verify keyboard dismissal and round-trip navigation through the dock. Emit only fixed phase markers and the validated one-case JUnit result. No release or submission receipt, no upload of raw UI logs, no chat send or purchase. The existing release gate remains separate.

On a clean install the research switch must already be off. Do not toggle it during setup. Check it again in the menu. Verify the destination after each tap using the interview start, future routine input, first goal, share control and Home composer respectively. Never tap the share control. Test the pinned app and flow together and record the source revision separately from the workflow revision.

Run 49979704922 stopped during setup at command 4, before the keyboard
test began. The exact command type was not captured. Restore the existing
Gate 06 Apple Account alert handling before waiting for the welcome button.
Use only its guarded startup fragment, never the chat or send steps. Keep
the application revision, permissions, consent checks and Gate 07 unchanged.
On failure report the ordinal and an allowlisted command type only. Never
emit selectors, screen content, free text or raw Maestro diagnostics.
