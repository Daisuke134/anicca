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
    precondition(Copy.share.contains("Mixpanel") && Copy.share.contains(optional), lang)
    let trial = [
        "ja": ["この端末だけで続ける", "表示を共有して続ける", "回答しなくても", "セッション", "アプリの版", "言語", "地域"],
        "en": ["Continue on this device only", "Share the view and continue", "even if you skip", "session", "app version", "language", "region"],
        "es": ["Continuar solo en este dispositivo", "Compartir la visualización y continuar", "aunque no respondas", "sesión", "versión", "idioma", "región"],
        "fr": ["Continuer sur cet appareil uniquement", "Partager l’affichage et continuer", "même sans réponse", "session", "version", "langue", "région"],
        "de": ["Nur auf diesem Gerät fortfahren", "Aufruf teilen und fortfahren", "auch wenn du nicht antwortest", "Sitzung", "App-Version", "Sprache", "Region"],
        "pt-BR": ["Continuar só neste dispositivo", "Compartilhar a visualização e continuar", "mesmo sem responder", "sessão", "versão", "idioma", "região"]
    ][lang]!
    precondition(!Copy.trialTitle.isEmpty && Copy.keepLocal == trial[0] && Copy.shareView == trial[1], lang)
    precondition(Copy.trialNotice.contains("\n\n") && !Copy.trialNotice.contains("\\n"), lang)
    for term in trial.dropFirst(2) + ["Mixpanel", "ID", optional] {
        precondition(Copy.trialNotice.contains(term), "\(lang) \(term)")
    }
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
