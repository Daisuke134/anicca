"""Check Swift event wiring against the live V13 entry point, offline."""
import json
import re
import unittest
from pathlib import Path

APP = Path(__file__).resolve().parents[2] / "aniccaios"
MANAGER = (APP / "Services/AnalyticsManager.swift").read_text()
CHAT = (APP / "V13/ChatView.swift").read_text()
V13 = (APP / "V13/V13Analytics.swift").read_text()


class Measurement(unittest.TestCase):
    def test_milestone_waits_only_for_unresolved_store_and_never_sends_unknown(self):
        launch = MANAGER.split("private static func isLaunchMeasurement")[1].split("switch event")[0]
        self.assertIn('if event == .elderMilestone { return p["app_environment"] as? String == "unknown" }', launch)
        track = MANAGER.split("func track(_ event:")[1].split("private static func isLaunchMeasurement")[0]
        self.assertLess(track.index('launchEvents?.append'), track.index('if event == .elderMilestone'))
        self.assertIn('if event == .elderMilestone, merged["app_environment"] as? String == "unknown" { return }', track)
        flush = MANAGER.split("private func flushLaunchEvents()")[1].split("Mixpanel.mainInstance().track")[0]
        self.assertIn('if event == .elderMilestone, store["app_environment"] as? String == "unknown" { continue }', flush)

    def test_work_and_scene_measurements_wait_for_the_store(self):
        launch = MANAGER.split("private static func isLaunchMeasurement")[1].split("private func flushLaunchEvents")[0]
        cases = launch.split("switch event")[1].split("return true")[0]
        for event in ("elderScene", "elderOffer", "elderPlan", "elderPractice", "elderAnswer", "elderWork", "elderLastCall", "elderLastCallDrawn"):
            self.assertRegex(cases, rf"\.{event}\b")

    def test_answer_requires_a_known_store_and_keeps_only_the_existing_choice(self):
        required = MANAGER.split("private static func needsStore(")[1].split("\n    }")[0]
        self.assertIn("event == .elderAnswer", required)
        answer = V13.split("static func answered(")[1].split("\n    }")[0]
        self.assertIn("track(.elderAnswer,", answer)
        self.assertEqual(set(re.findall(r'"(\w+)":', answer)), {"flow", "question", "answer"})

    def test_milestone_uses_saved_progress_and_only_the_milestone_name(self):
        self.assertIn('case elderMilestone = "elder_milestone"', MANAGER)
        launch = MANAGER.split("private static func isLaunchMeasurement")[1].split("default:")[0]
        self.assertIn('.elderMilestone', launch)
        payload = V13.split("static func milestone(")[1].split("\n    }")[0]
        self.assertIn('track(.elderMilestone, properties: ["flow": flow, "milestone": milestone.rawValue])', payload)
        record = (APP / "V13/Elder/ElderRecord.swift").read_text()
        self.assertEqual(record.count("V13Analytics.milestone("), 1)
        save = record.split("static func practice(")[1].split("\n    }")[0]
        order = ["let key = date ?? dateKey ?? dayKey()", "let before = PracticeProgress(days: log.days, today: latest)",
                 "log.save(day, for: key, current: AppState.shared.chatGeneration)",
                 "let after = PracticeProgress(days: log.days, today: key)",
                 "after.milestone(since: before, onLatestDay: latest == key)",
                 "Self.log()?.days == log.days", "V13Analytics.milestone("]
        self.assertEqual([save.index(part) for part in order], sorted(save.index(part) for part in order))

    def test_limit_notice_and_plan_tap_share_only_the_current_notice(self):
        self.assertIn('case chatLimitShown = "chat_limit_shown"', MANAGER)
        self.assertIn('case chatLimitPlansTapped = "chat_limit_plans_tapped"', MANAGER)
        launch = MANAGER.split("private static func isLaunchMeasurement")[1].split("default:")[0]
        for event in (".chatLimitShown", ".chatLimitPlansTapped"):
            self.assertIn(event, launch)
        notice = CHAT.split("private var quotaNotice: some View {")[1].split("private var addMenu:")[0]
        self.assertEqual(CHAT.count("V13Analytics.chatLimit("), 2)
        appeared = notice.split(".onAppear {")[1]
        self.assertLess(appeared.index("guard limitNoticeID == nil"), appeared.index("let id = UUID()"))
        self.assertIn("limitNoticeID = id", appeared)
        self.assertIn("V13Analytics.chatLimit(.chatLimitShown, noticeID: id)", appeared)
        self.assertIn("if !visible { limitNoticeID = nil }", CHAT)
        button = notice.split("Button {")[1].split("} label:")[0]
        self.assertIn("if !showGate, let id = limitNoticeID", button)
        self.assertLess(button.index("V13Analytics.chatLimit(.chatLimitPlansTapped, noticeID: id)"),
                        button.index("showGate = true"))
        payload = V13.split("static func chatLimit(")[1].split("\n    }")[0]
        self.assertEqual(set(re.findall(r'"(\w+)":', payload)), {"flow", "surface", "limit_notice_id"})
        self.assertIn('"limit_notice_id": noticeID.uuidString', payload)

    def test_purchase_origin(self):
        self.assertIn('flowID: "v13-onboarding"', (APP / "V13/OnboardingView.swift").read_text())
        purchase = MANAGER.split('func observePurchase(')[1].split('func ')[0]
        self.assertIn('flowID == "v13-onboarding"', purchase)
        self.assertNotIn('v13-chat-gate', purchase)
        self.assertEqual(purchase.count('track(.onboardingPaywallPurchased,'), 1)
        self.assertIn('if isTrial { trackTrialStarted', purchase)
        self.assertIn('guard purchaseObservations.record(', purchase)

    def test_offering_and_steps(self):
        paywall = (APP / "Onboarding/PaywallVariantBView.swift").read_text()
        self.assertIn('"flow_id": flowID', paywall.split('track(.onboardingPaywallOfferingLoadResult,')[1].split(')')[0])
        screens = (APP / "Onboarding/OnboardingBibleViews.swift").read_text()
        for stage in ('entry', 'compare', 'reminder', 'plans'):
            self.assertEqual(screens.count('paywallStage(.' + stage + ','), 1)

    def test_paywall_dismissal_is_one_explicit_tap_at_the_current_stage(self):
        screens = (APP / "Onboarding/OnboardingBibleViews.swift").read_text().split("struct PaywallFlowContainer")[1]
        self.assertEqual(screens.count("onFree: { dismissPaywall(.free) }"), 3)
        self.assertIn("onDismiss: { dismissPaywall(.free) }", screens)
        self.assertIn("Button(action: { dismissPaywall(.close) })", screens)
        self.assertIn("begun = (trial, info) } else { onPurchaseSuccess(info) }", screens)
        self.assertIn("if let info = begun.info { onPurchaseSuccess(info) }", screens)
        # A restored trial goes straight on: only a new purchase may say "your days have begun".
        self.assertIn("onRestored: onPurchaseSuccess", screens)
        price = (APP / "Onboarding/PaywallVariantBView.swift").read_text()
        restore = price[price.index("private func restorePurchases()"):]
        self.assertIn("(onRestored ?? onPurchaseSuccess)(customerInfo)", restore)
        steps = (APP / "Onboarding/PaywallIntroSteps.swift").read_text()
        trial = steps[steps.index("init?(_ info: CustomerInfo)"):]
        self.assertIn("plan.isActive, plan.willRenew", trial[:trial.index("self.init(")])
        self.assertIn("told = await RenewalNotice.registered(for: trial.end)", steps)
        self.assertIn("if begun == nil, PaywallGateVariant.showsCloseButton(", screens)
        self.assertIn("plansFirst ? .plans : .compare", screens)
        self.assertIn("trialDays == nil ? .plans : .reminder", screens)
        self.assertEqual(screens.count("dismissPaywall(."), 5)
        body = screens.split("private func dismissPaywall(")[1].split("\n    }")[0]
        self.assertIn('guard flowID.hasPrefix("v13-") else { return onDismiss() }', body)
        order = ["guard !didDismiss", "didDismiss = true", "paywallStage(stage, flowID: flowID, by: by)", "onDismiss()"]
        positions = [body.rindex(step) for step in order]
        self.assertEqual(positions, sorted(positions))

    def test_v13_paywall_actions_are_scoped_and_wait_for_store_context(self):
        launch = MANAGER.split("private static func isLaunchMeasurement")[1].split("default:")[0]
        payload = V13.split("static func paywallStage(")[1].split("\n    }")[0]
        self.assertIn('guard flowID.hasPrefix("v13-") else { return }', payload)
        self.assertIn("by == nil ? .paywallStageViewed : .onboardingPaywallDismissedFree", payload)
        for event in (".paywallStageViewed", ".onboardingPaywallDismissedFree"):
            self.assertIn(event, launch)
            self.assertIn(event, payload)
        self.assertIn('"stage": stage.rawValue', payload)
        self.assertIn('"flow_id": flowID', payload)
        self.assertIn('properties["by"] = by.rawValue', payload)

    def test_destinations(self):
        self.assertIn('case 0: screen = .v13Home', V13)
        self.assertIn('V13Analytics.tabViewed(0)', (APP / 'V13/V13Root.swift').read_text())
        for name in ['Voice', 'Menu', 'Interview']:
            self.assertIn(f'.analyticsScreen(.v13{name},', CHAT)
        self.assertIn('trackScreenViewedIfNeeded', V13)

    def test_public_channels(self):
        menu = (APP / 'V13/MenuSheet.swift').read_text()
        for url in ("https://www.twitch.tv/anicca_ai_live",
                    "https://www.youtube.com/channel/UCFGkrtiSTni-AZ9DUY6Q5EA/streams"):
            self.assertEqual(menu.count(f'URL(string: "{url}")'), 1, url)
        page = menu.split("private var channels: some View {", 1)[1].split("\n    }", 1)[0]
        self.assertEqual(re.findall(r'ElderMenuRow\(title: "(\w+)"\)', page), ["YouTube", "Twitch", "TikTok", "Instagram"])
        for url in ('L10n.t("https://www.tiktok.com/@anicca.jp", "https://www.tiktok.com/@aniccaen2")',
                    'L10n.t("https://www.instagram.com/anicca.jp.videos/", "https://www.instagram.com/anicca.en/")'):
            self.assertIn(url, page)

    def test_attempts(self):
        body = CHAT.split("private func deliver(")[1].split("private func retryCard")[0]
        self.assertLess(body.index("outbox.begin(turn)"), body.index("V13Analytics.beginAttempt"))
        for outcome in ("silence", "reply", "failure", "unconfigured"):
            self.assertEqual(body.count(f'attempt.finish(.{outcome})'), 1)
        self.assertEqual(body.count('attempt.finish(.interrupted)'), 2)
        payload = V13.split("struct Attempt {")[1].split("static func chatOpened")[0]
        for unsafe in ["turn.text", "context", "draft", "recent_chat", "userId", "turn.replyTo"]:
            self.assertNotIn(unsafe, payload)
        self.assertIn('"attempt_id"', payload)
        self.assertIn('"turn_id"', payload)

    def test_visible_reply_keeps_its_successful_attempt(self):
        send = CHAT.split("private func deliver(")[1].split("private func exposureProbe(")[0]
        reply = send.split("attempt.finish(.reply)")[1].split("case .failure")[0]
        self.assertEqual(send.count("unseen[message.id] ="), 1)
        self.assertIn("unseen[message.id] = (attemptID: attempt.attemptID,", reply)
        self.assertNotIn("chatReplyDelivered(", send)
        display = CHAT.split("private func recordExposure(")[1].split("private func submitResearchDecision(")[0]
        self.assertIn("let pending = unseen.removeValue(forKey: id)", display)
        self.assertIn("chatReplyDelivered(deliveryId: sid, attemptID: pending.attemptID)", display)
        self.assertIn('source: "v13_chat", at: Date(), attemptID: attemptID', V13)
        self.assertIn('if let attemptID { payload["attempt_id"] = attemptID.uuidString }', MANAGER)

    def test_bell_result_sends_only_kinds_and_numbers(self):
        self.assertIn('case elderBell = "elder_bell"', MANAGER)
        payload = V13.split("static func bell(")[1].split("\n    }")[0]
        self.assertEqual(set(re.findall(r'"(\w+)":', payload)), {"flow", "kind", "text", "minute", "why", "practised"})
        lot = V13.split("static func lot(")[1].split("\n    }")[0]
        self.assertEqual(set(re.findall(r'"(\w+)":', lot)), {"lot", "sent", "chance"})
        self.assertIn('case elderBellDrawn = "elder_bell_drawn"', MANAGER)

    def test_last_call_records_the_line_the_chance_and_practice(self):
        self.assertIn('case elderLastCall = "elder_last_call"', MANAGER)
        self.assertIn('case elderLastCallDrawn = "elder_last_call_drawn"', MANAGER)
        drawn = V13.split("static func lastCallDrawn(")[1].split("\n    }")[0]
        self.assertEqual(set(re.findall(r'"(\w+)":', drawn)), {"flow", "kind", "text", "minute", "why"})
        self.assertIn("lot(call.lot)", drawn)
        outcome = V13.split("static func lastCall(")[1].split("\n    }")[0]
        self.assertEqual(set(re.findall(r'"(\w+)":', outcome)), {"flow", "kind", "text", "minute", "why", "practised"})
        self.assertIn("lot(call.lot)", outcome)
        plan = (APP / "V13/OnboardingState.swift").read_text()
        for call in ("memory.takeLastCalls(", "memory.lastCallDraw(", "V13Analytics.lastCallDrawn(", "V13Analytics.lastCall("):
            self.assertIn(call, plan)

    def test_a_work_sends_only_counts_and_how_it_was_called(self):
        self.assertIn('case elderWork = "elder_work"', MANAGER)
        payload = V13.split("static func worked(")[1].split("\n    }")[0]
        self.assertEqual(set(re.findall(r'"(\w+)":', payload)), {"flow", "kind", "seconds"})
        works = (APP / "V13/Elder/ElderWorks.swift").read_text()
        self.assertEqual(set(re.findall(r'"(\w+)":', works)), {"own", "called", "passed", "ear", "returns", "open", "timing", "sign", "now", "late", "missed", "usual_ms", "sway_ms", "speeds_ms", "gongs", "chosen", "wait_first", "wait_last", "asked", "gong_beats", "length", "went_on", "spacing"})

    def test_sharing_counts_the_tap_and_the_screen_only(self):
        """iOS does not say where a picture went, so nothing may claim it was sent."""
        self.assertIn('case elderShareTapped = "elder_share_tapped"', MANAGER)
        payload = V13.split("static func shareTapped(")[1].split("\n    }")[0]
        self.assertEqual(set(re.findall(r'"(\w+)":', payload)), {"flow", "surface"})
        share = (APP / "V13/Elder/ElderShare.swift").read_text()
        self.assertIn("V13Analytics.shareTapped(surface.rawValue)", share)
        # The site counts the click and keeps ct (letters, numbers, _ and -, 40 at most) on the way to the App Store.
        self.assertIn('"https://aniccaai.com/go/anicca?ct=app_\\(rawValue)"', share)
        surfaces = re.search(r"enum Surface: String \{ case (.+?) *$", share, re.M).group(1).split(", ")
        self.assertEqual(surfaces, ["seven", "jar", "friend"])
        self.assertIn("v13-menu-friend", share)
        self.assertIn("elder-share-friend", share)
        self.assertNotIn("v13-menu-share", share)
        self.assertIn("ElderFriendInviteRow()", (APP / "V13/MenuSheet.swift").read_text())
        self.assertIn("ElderShareButton(surface: .friend)", (APP / "V13/Elder/ElderPractices.swift").read_text())
        # Nothing the person answered can reach the picture: it is not given the record or the memory.
        self.assertNotRegex(share, r"ElderMemory|ElderRecord|worry|hardDay|V13Analytics\.answered")

    def test_heard_is_asked_once_and_only_on_a_new_install(self):
        minute = (APP / "V13/Elder/ElderFirstMinuteView.swift").read_text()
        self.assertIn("var asksHeard = false", minute)
        self.assertIn("asksHeard && !UserDefaults.standard.bool(forKey: Self.heardKey)", minute)
        self.assertIn('V13Analytics.answered("heard", key)', minute)
        self.assertIn("onSkip:", minute)
        self.assertIn("ElderFirstMinuteView(record: elder, asksHeard: true)", (APP / "V13/OnboardingView.swift").read_text())
        # Someone who used an older version meets the first minute inside the room, without the question.
        self.assertIn("ElderFirstMinuteView(record: record) {", (APP / "V13/Elder/ElderRoomView.swift").read_text())
        script = {row["id"]: row for row in json.loads((APP / "V13/Elder/elder-script.json").read_text())}
        keys = re.findall(r'"(\w+)"', re.search(r"static let sources = \[(.+?)\]", minute).group(1))
        self.assertEqual(keys, ["tiktok", "instagram", "youtube", "x", "appstore", "friend", "ai", "other"])
        for key in keys:
            self.assertIn("ui.h." + key, script)

    def test_sharing_a_picture_can_save_it(self):
        # iOS closes the app when "Save Image" is pressed in the share sheet and this text is missing.
        key = "NSPhotoLibraryAddUsageDescription"
        self.assertIn(key, (APP / "Info.plist").read_text())
        for folder in ("ja", "en", "es", "fr", "de", "pt-BR"):
            self.assertIn(key, (APP / f"Resources/{folder}.lproj/InfoPlist.strings").read_text(), folder)

    def test_first_observed_is_not_install(self):
        delegate = (APP / 'AppDelegate.swift').read_text()
        self.assertIn('V13Analytics.recordFirstObservedOpen()', delegate)
        self.assertIn('UserDefaults.standard', V13)
        self.assertIn('case firstObservedOpen = "first_observed_open"', MANAGER)
        self.assertNotIn('case firstObservedOpen = "install"', MANAGER)

    def test_launch_events_keep_occurrence_order_and_identity(self):
        delegate = (APP / 'AppDelegate.swift').read_text()
        self.assertLess(delegate.index('V13Analytics.recordFirstObservedOpen()'),
                        delegate.index('await AnalyticsManager.shared.resolveStoreEnvironment()'))
        self.assertNotIn('defaults.set(true', V13.split('func recordFirstObservedOpen()')[1].split('enum PaywallStage')[0])
        self.assertIn('defer { flushLaunchEvents() }', MANAGER)
        self.assertIn('merged["time"] = merged["event_timestamp"]', MANAGER)
        for start, boundary in (('func identify(', 'Mixpanel.mainInstance().identify('),
                                ('func reset()', 'Mixpanel.mainInstance().reset()')):
            self.assertIn('flushLaunchEvents()', MANAGER.split(start, 1)[1].split(boundary, 1)[0])
        for start, end in (('func suspendCurrentScreenVisit()', 'screenVisits.suspend()'),
                           ('func track(_ event:', 'private static func isLaunchMeasurement')):
            self.assertNotIn('flushLaunchEvents()', MANAGER.split(start, 1)[1].split(end, 1)[0])


if __name__ == "__main__":
    unittest.main()
