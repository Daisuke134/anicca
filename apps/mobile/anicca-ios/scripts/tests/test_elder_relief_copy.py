"""Exercise the production Swift strings in all six supported languages."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

V13 = Path(__file__).resolve().parents[2] / "aniccaios/V13"

HARNESS = r'''
import Foundation

typealias Copy = ElderReliefCopy
let answers = ElderRelief.Answer.allCases
func check(_ lang: String, _ worry: String, _ firstDay: String, _ labels: [String],
           _ replies: [String], _ skip: String, _ optional: String, _ local: String) {
    L10n.lang = lang
    let question = Copy.prompt(worry: worry)
    let general = Copy.prompt(worry: nil)
    precondition(question.contains(worry) && !general.contains(worry), lang)
    precondition(!general.contains(where: { "『“«„".contains($0) }), lang)
    for prompt in [question, general] {
        precondition(prompt.lowercased().contains(firstDay), lang)
        precondition(prompt.hasSuffix(lang == "ja" ? "？" : "?"), lang)
    }
    precondition(answers.map(Copy.label) == labels, lang)
    for (answer, phrase) in zip(answers, replies) {
        precondition(Copy.reply(answer).contains(phrase), "\(lang) \(answer)")
    }
    precondition(Copy.skip == skip && Copy.local == local, lang)
    let region = ["ja": "地域", "en": "region", "es": "región", "fr": "région", "de": "Region", "pt-BR": "região"]
    precondition(Copy.invitation.contains("Mixpanel") && Copy.invitation.contains(region[lang]!), lang)
    let sameData = ["ja": "回答にも同じ情報", "en": "answer with those same details",
                    "es": "respuesta con esos mismos datos", "fr": "réponse avec ces mêmes informations",
                    "de": "Antwort mit denselben Angaben", "pt-BR": "resposta com esses mesmos dados"]
    if !Copy.invitation.contains("App Store") || !Copy.invitation.contains(sameData[lang]!) {
        print("Missing disclosure for the optional answer in \(lang)")
        exit(1)
    }
    precondition(!Copy.permission.isEmpty && !Copy.onDevice.isEmpty && !Copy.allowView.isEmpty && Copy.onDevice != Copy.allowView, lang)
    precondition(Copy.share.contains("Mixpanel") && Copy.share.contains(optional), lang)
    precondition(Copy.trialNotice.contains("Mixpanel") && Copy.trialNotice.contains("ID"), lang)
}

check("ja", "自分を責める", "初日", ["軽くなった", "少し軽くなった", "変わらない", "重くなった"],
      ["軽く感じる", "少し軽く", "変わらない", "重い"], "答えずに進む", "任意", "回答は送信されません。")
check("en", "Blaming myself", "first day", ["Less", "A little less", "About the same", "More"],
      ["feels lighter", "a little lighter", "the same", "heavier"], "Skip", "optional", "Your answer won’t be sent.")
check("es", "Me culpo", "primer día", ["Menos", "Un poco menos", "Igual", "Más"],
      ["pesa menos", "un poco menos", "igual", "pesa más"], "Saltar esta pregunta", "opcional", "Tu respuesta no se enviará.")
check("fr", "Je m’en veux", "premier jour", ["Moins", "Un peu moins", "Autant", "Plus"],
      ["pèse moins", "un peu moins", "toujours autant", "davantage"], "Passer cette question", "facultatif", "Ta réponse ne sera pas envoyée.")
check("de", "Selbstvorwürfe", "ersten tag", ["Weniger", "Etwas weniger", "Genauso sehr", "Mehr"],
      ["jetzt weniger", "ein bisschen weniger", "genauso", "jetzt mehr"], "Frage überspringen", "optional", "Deine Antwort wird nicht gesendet.")
check("pt-BR", "Eu me culpo", "primeiro dia", ["Menos", "Um pouco menos", "O mesmo", "Mais"],
      ["pesa menos", "um pouco menos", "mesmo jeito", "pesa mais"], "Pular esta pergunta", "opcional", "Sua resposta não será enviada.")
'''


class ElderReliefCopyTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "needs a Swift compiler")
    def test_six_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            main.write_text(HARNESS, encoding="utf-8")
            exe = Path(tmp) / "copy-test"
            subprocess.run(["swiftc", V13 / "OnboardingConfig.swift", V13 / "Elder/ElderRelief.swift",
                            V13 / "Elder/ElderReliefCopy.swift", main, "-o", exe], check=True)
            subprocess.run([exe], check=True)
