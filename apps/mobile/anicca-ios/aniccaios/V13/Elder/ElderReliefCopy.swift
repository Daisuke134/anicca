import Foundation

enum ElderReliefCopy {
    /// 「とくにない」では、本人が特定の悩みを挙げたことにしない。
    static func prompt(worry: String?) -> String {
        guard let worry else {
            return L10n.t6(
                ko: "첫날과 비교하면, 지금 마음의 무게는 어떠니?", ja: "初日と比べて、今の心の重さはどう？",
                en: "Compared with your first day, how heavily are things weighing on you overall?",
                es: "En general, ¿cuánto te pesan las cosas hoy en comparación con el primer día?",
                fr: "Dans l’ensemble, à quel point les choses te pèsent-elles aujourd’hui par rapport au premier jour ?",
                de: "Wie sehr fühlst du dich heute insgesamt belastet, verglichen mit dem ersten Tag?",
                ptBR: "De modo geral, quanto as coisas pesam para você hoje em comparação com o primeiro dia?"
            )
        }
        return L10n.t6(
            ko: "첫날에 ‘\(worry)’를 골랐지. 그날과 비교하면, 지금 그 무게는 어떠니?", ja: "初日に『\(worry)』を選んだね。あの日と比べて、今の気持ちの重さはどう？",
            en: "On your first day, you chose “\(worry)”. How much does that weigh on you now compared with then?",
            es: "El primer día elegiste «\(worry)». ¿Cuánto te pesa eso ahora en comparación con aquel día?",
            fr: "Le premier jour, tu as choisi « \(worry) ». Par rapport à ce jour-là, à quel point ça te pèse aujourd’hui ?",
            de: "Am ersten Tag hast du „\(worry)“ ausgewählt. Wie sehr belastet dich das heute im Vergleich zu damals?",
            ptBR: "No primeiro dia, você escolheu “\(worry)”. Quanto isso pesa para você hoje em comparação com aquele dia?"
        )
    }

    static func label(_ answer: ElderRelief.Answer) -> String {
        switch answer {
        case .lighter:
            L10n.t6(ko: "가벼워졌어요", ja: "軽くなった", en: "Less", es: "Menos", fr: "Moins", de: "Weniger", ptBR: "Menos")
        case .little:
            L10n.t6(ko: "조금 가벼워졌어요", ja: "少し軽くなった", en: "A little less", es: "Un poco menos", fr: "Un peu moins", de: "Etwas weniger", ptBR: "Um pouco menos")
        case .same:
            L10n.t6(ko: "그대로예요", ja: "変わらない", en: "About the same", es: "Igual", fr: "Autant", de: "Genauso sehr", ptBR: "O mesmo")
        case .heavier:
            L10n.t6(ko: "무거워졌어요", ja: "重くなった", en: "More", es: "Más", fr: "Plus", de: "Mehr", ptBR: "Mais")
        }
    }

    static func reply(_ answer: ElderRelief.Answer) -> String {
        switch answer {
        case .lighter:
            L10n.t6(
                ko: "그렇구나. 지금은 가볍게 느껴지는구나.", ja: "そうか。今は軽く感じるんだね。",
                en: "It feels lighter now. Thank you for telling me.",
                es: "Ahora te pesa menos. Gracias por contármelo.",
                fr: "Ça te pèse moins maintenant. Merci de me l’avoir dit.",
                de: "Es belastet dich jetzt weniger. Danke, dass du mir das erzählt hast.",
                ptBR: "Agora pesa menos para você. Agradeço por me contar."
            )
        case .little:
            L10n.t6(
                ko: "조금 가볍게 느껴지는구나.", ja: "少し軽く感じるんだね。",
                en: "It feels a little lighter now.",
                es: "Ahora te pesa un poco menos.",
                fr: "Ça te pèse un peu moins maintenant.",
                de: "Es belastet dich jetzt ein bisschen weniger.",
                ptBR: "Agora pesa um pouco menos para você."
            )
        case .same:
            L10n.t6(
                ko: "아직 그대로구나. 서두르지 않아도 돼.", ja: "今も変わらないんだね。焦らなくていいよ。",
                en: "It still feels the same. There’s no rush.",
                es: "Te sigue pesando igual. No hay prisa.",
                fr: "Ça te pèse toujours autant. Prends ton temps.",
                de: "Es belastet dich noch genauso. Lass dir Zeit.",
                ptBR: "Continua pesando do mesmo jeito. Não precisa ter pressa."
            )
        case .heavier:
            L10n.t6(
                ko: "지금은 전보다 무겁구나. 말해 줘서 고맙다.", ja: "今は前より重いんだね。話してくれてありがとう。",
                en: "It feels heavier now. Thank you for telling me.",
                es: "Ahora te pesa más. Gracias por contármelo.",
                fr: "Ça te pèse davantage maintenant. Merci de me l’avoir dit.",
                de: "Es belastet dich jetzt mehr. Danke, dass du mir das erzählt hast.",
                ptBR: "Agora pesa mais para você. Agradeço por me contar."
            )
        }
    }

    static var skip: String {
        L10n.t6(ko: "답하지 않고 넘어가기", ja: "答えずに進む", en: "Skip", es: "Saltar esta pregunta",
                fr: "Passer cette question", de: "Frage überspringen", ptBR: "Pular esta pergunta")
    }

    static var trialNotice: String {
        L10n.t6(
            ko: "이 테스트에서는 답하지 않아도, 이 화면을 열었다는 사실이 사용자 ID와 함께 Mixpanel로 전송됩니다.", ja: "この試験では回答しなくても、この画面を開いたことを利用者IDとともにMixpanelに送ります。",
            en: "In this test, Mixpanel records this screen view with your user ID even if you skip.",
            es: "En esta prueba, Mixpanel registra que abriste esta pantalla con tu ID de usuario, aunque no respondas.",
            fr: "Pour ce test, Mixpanel enregistre l’ouverture de cet écran avec ton ID utilisateur, même sans réponse.",
            de: "In diesem Test protokolliert Mixpanel den Aufruf mit deiner Nutzer-ID, auch wenn du nicht antwortest.",
            ptBR: "Neste teste, o Mixpanel registra que você abriu esta tela com seu ID de usuário, mesmo sem responder."
        )
    }

    static var share: String {
        L10n.t6(
            ko: "이 답을 Mixpanel에 공유하기(선택)", ja: "この回答をMixpanelで共有する（任意）",
            en: "Share this answer with Mixpanel (optional)",
            es: "Compartir esta respuesta con Mixpanel (opcional)",
            fr: "Partager cette réponse avec Mixpanel (facultatif)",
            de: "Diese Antwort mit Mixpanel teilen (optional)",
            ptBR: "Compartilhar esta resposta com o Mixpanel (opcional)"
        )
    }

    static var local: String {
        L10n.t6(
            ko: "답은 전송되지 않습니다.", ja: "回答は送信されません。",
            en: "Your answer won’t be sent.",
            es: "Tu respuesta no se enviará.",
            fr: "Ta réponse ne sera pas envoyée.",
            de: "Deine Antwort wird nicht gesendet.",
            ptBR: "Sua resposta não será enviada."
        )
    }
}
