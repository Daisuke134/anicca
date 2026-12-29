"""Regression checks for the StoreKit trial run; no device or account required."""
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "aniccaios"


class TrialReceiptTests(unittest.TestCase):
    def test_annual_b_is_one_week_free(self):
        store = json.loads((APP / "Anicca.storekit").read_text())
        offer, = [s["introductoryOffer"] for g in store["subscriptionGroups"]
                  for s in g["subscriptions"] if s["productID"] == "ai.anicca.app.ios.yearly.b"]
        self.assertEqual((offer["paymentMode"], offer["numberOfPeriods"], offer["subscriptionPeriod"]),
                         ("free", 1, "P7D"))

    def test_after_purchase_keeps_seven_languages_and_one_today_label(self):
        page = (APP / "Onboarding/PaywallIntroSteps.swift").read_text().split("struct PaywallBegunStepView: View {")[1]
        for fragment in ("今日：1時間まで、好きな長さで座れる", "Today: sit any length, up to 1 hour",
                         "told ? date(ask) : from(ask)", "date(trial.end)", "いま、座ってみる",
                         "RenewalNotice.registered(for: trial.end)"):
            self.assertIn(fragment, page)
        self.assertNotIn('ui("d.today")', page)
        blocks = page.split("L10n.t6(")[1:]
        self.assertGreaterEqual(len(blocks), 7)
        for block in blocks:
            self.assertEqual(re.findall(r'\b(ko|ja|en|es|fr|de|ptBR): "', block),
                             ["ko", "ja", "en", "es", "fr", "de", "ptBR"])
