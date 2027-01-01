"""Exercise the production Swift strings in all seven supported languages."""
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
           _ replies: [String], _ skip: String) {
    L10n.lang = lang
    let question = Copy.prompt(worry: worry)
    let general = Copy.prompt(worry: nil)
    precondition(question.contains(worry) && !general.contains(worry), lang)
    precondition(!general.contains(where: { "『“«„‘".contains($0) }), lang)
    for prompt in [question, general] {
        precondition(prompt.lowercased().contains(firstDay), lang)
        precondition(prompt.hasSuffix(lang == "ja" ? "？" : "?"), lang)
    }
    precondition(answers.map(Copy.label) == labels, lang)
    for (answer, phrase) in zip(answers, replies) {
        precondition(Copy.reply(answer).contains(phrase), "\(lang) \(answer)")
    }
    precondition(Copy.skip == skip, lang)
    let consent = [
        "ko": ["보내도 좋아요", "보내지 않기", "질문을 본 시각", "사용자 ID", "세션", "앱 버전", "언어", "지역", "메뉴"],
        "ja": ["送ってよい", "送らない", "質問を見た時刻", "利用者ID", "セッション", "アプリの版", "言語", "地域", "メニュー"],
        "en": ["OK to send", "Don’t send", "time you saw the question", "user ID", "session", "app version", "language", "region", "menu"],
        "es": ["Sí, enviar", "No enviar", "hora en que viste la pregunta", "ID de usuario", "sesión", "versión", "idioma", "región", "menú"],
        "fr": ["D’accord, envoyer", "Ne pas envoyer", "heure où tu as vu la question", "ID utilisateur", "session", "version", "langue", "région", "menu"],
        "de": ["Ja, senden", "Nicht senden", "Zeitpunkt, zu dem du die Frage gesehen hast", "Nutzer-ID", "Sitzung", "App-Version", "Sprache", "Region", "Menü"],
        "pt-BR": ["Pode enviar", "Não enviar", "horário em que você viu a pergunta", "ID de usuário", "sessão", "versão", "idioma", "região", "menu"]
    ][lang]!
    precondition(Copy.send == consent[0] && Copy.dontSend == consent[1], lang)
    precondition(Copy.local.contains(consent[0]), lang)
    for term in consent.dropFirst(2) + ["Mixpanel"] {
        precondition(Copy.ask.contains(term), "\(lang) \(term)")
    }
    precondition(Copy.takenBack.contains("Mixpanel") && Copy.takenBack.contains("keiodaisuke@gmail.com"), lang)
    precondition(Copy.takeBackFailed.contains("keiodaisuke@gmail.com") && !Copy.takeBack.isEmpty, lang)
}

check("ko", "나를 탓해요", "첫날", ["가벼워졌어요", "조금 가벼워졌어요", "그대로예요", "무거워졌어요"],
      ["가볍게", "조금 가볍게", "그대로", "무겁"], "답하지 않고 넘어가기")
check("ja", "自分を責める", "初日", ["軽くなった", "少し軽くなった", "変わらない", "重くなった"],
      ["軽く感じる", "少し軽く", "変わらない", "重い"], "答えずに進む")
check("en", "Blaming myself", "first day", ["Less", "A little less", "About the same", "More"],
      ["feels lighter", "a little lighter", "the same", "heavier"], "Skip")
check("es", "Me culpo", "primer día", ["Menos", "Un poco menos", "Igual", "Más"],
      ["pesa menos", "un poco menos", "igual", "pesa más"], "Saltar esta pregunta")
check("fr", "Je m’en veux", "premier jour", ["Moins", "Un peu moins", "Autant", "Plus"],
      ["pèse moins", "un peu moins", "toujours autant", "davantage"], "Passer cette question")
check("de", "Selbstvorwürfe", "ersten tag", ["Weniger", "Etwas weniger", "Genauso sehr", "Mehr"],
      ["jetzt weniger", "ein bisschen weniger", "genauso", "jetzt mehr"], "Frage überspringen")
check("pt-BR", "Eu me culpo", "primeiro dia", ["Menos", "Um pouco menos", "O mesmo", "Mais"],
      ["pesa menos", "um pouco menos", "mesmo jeito", "pesa mais"], "Pular esta pergunta")
'''


class ElderReliefCopyTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("swiftc"), "needs a Swift compiler")
    def test_seven_languages(self):
        with tempfile.TemporaryDirectory() as tmp:
            main = Path(tmp) / "main.swift"
            main.write_text(HARNESS, encoding="utf-8")
            exe = Path(tmp) / "copy-test"
            subprocess.run(["swiftc", V13 / "OnboardingConfig.swift", V13 / "Elder/ElderRelief.swift",
                            V13 / "Elder/ElderReliefCopy.swift", main, "-o", exe], check=True)
            subprocess.run([exe], check=True)
