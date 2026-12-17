# V13 onboarding completion

V13Root replaces OnboardingView when the last step advances. Record each completed step and the single terminal event at the state transition, independently of view lifetime. Leave visible-step and paywall arrival tracking in the view. Restoring a finished journey or receiving a second final callback must not add points or events. Screenshot jumps do not complete a step. Consent, purchase and chat remain separate outcomes.

Run python3 scripts/tests/test_v13_terminal.py from the iOS directory. The isolated Swift test checks event order and duplicate callbacks. Verify delivery separately on the simulator by matching build and session, without collecting answers or treating missing events as abandonment.

A notification permission response may advance only the step that requested it. A delayed response after “Maybe later” must not skip or complete the following question, award points or schedule a stale reminder.

Allow one pending system request. If the answer wins the race, ignore a late skip. If the skip wins, ignore the delayed answer. Repeated taps must not request permission again or bypass the next question. Only an accepted response while on the notification step may schedule reminders.
