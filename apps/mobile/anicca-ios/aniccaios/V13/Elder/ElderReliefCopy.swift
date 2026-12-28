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

    static var trialTitle: String {
        L10n.t6(
            ko: "이번 테스트를 위해 질문이 표시된 사실을 공유하시겠어요?",
            ja: "試験のために、質問が表示されたことを共有しますか？",
            en: "For this test, can we record that you saw the question?",
            es: "¿Podemos registrar para esta prueba que viste la pregunta?",
            fr: "Pour ce test, veux-tu partager le fait que tu as vu la question ?",
            de: "Dürfen wir für diesen Test erfassen, dass du die Frage gesehen hast?",
            ptBR: "Para este teste, quer compartilhar que viu a pergunta?"
        )
    }

    static var trialNotice: String {
        L10n.t6(
            ko: "표시 기록을 공유하면 답하지 않아도 질문이 표시된 사실을 사용자 ID, 세션, 앱 버전, 언어, 지역 등의 정보와 함께 Mixpanel로 보냅니다. 답을 공유할지는 다음 화면에서 따로 선택할 수 있습니다.\n\n이 기기에서만 계속하면 표시 기록도 답도 보내지 않습니다. 질문과 답변에 대한 안내는 동일합니다.",
            ja: "表示を共有すると、回答しなくても、質問が表示されたことを利用者ID、利用セッション、アプリの版、言語、地域などとともにMixpanelに送ります。回答の共有は任意で、次の画面で別に選べます。\n\nこの端末だけで続けると、表示の記録も回答も送りません。質問と返事は同じです。",
            en: "If you share, we’ll tell Mixpanel the question was shown even if you skip it. This includes your user ID, session, app version, language and region. Sharing your answer is optional. You decide separately on the next screen.\n\nIf you continue on this device only, we’ll send neither the view nor your answer. You’ll get the same question and reply.",
            es: "Si compartes la visualización, enviaremos a Mixpanel un registro de que viste la pregunta aunque no respondas. Incluye tu ID de usuario, sesión, versión de la app, idioma y región. Compartir tu respuesta es opcional y se decide aparte en la siguiente pantalla.\n\nSi continúas solo en este dispositivo, no enviaremos ni el registro ni tu respuesta. La pregunta y la contestación que recibas serán las mismas.",
            fr: "Si tu partages l’affichage, nous signalerons à Mixpanel que la question s’est affichée, même sans réponse. Cela inclut ton ID utilisateur, ta session, la version de l’app, ta langue et ta région. Le partage de ta réponse est facultatif. Tu pourras le choisir séparément à l’écran suivant.\n\nSi tu continues sur cet appareil uniquement, nous ne transmettrons ni l’affichage ni ta réponse. La question et le retour seront les mêmes.",
            de: "Wenn du den Aufruf teilst, melden wir Mixpanel, dass die Frage angezeigt wurde, auch wenn du nicht antwortest. Dazu gehören deine Nutzer-ID, Sitzung, App-Version, Sprache und Region. Deine Antwort zu teilen ist optional. Das entscheidest du separat auf dem nächsten Bildschirm.\n\nWenn du nur auf diesem Gerät fortfährst, senden wir weder den Aufruf noch deine Antwort. Frage und Rückmeldung bleiben gleich.",
            ptBR: "Se você compartilhar a visualização, avisaremos ao Mixpanel que a pergunta apareceu, mesmo sem responder. Isso inclui seu ID de usuário, sessão, versão do app, idioma e região. Compartilhar sua resposta é opcional. Você decide isso separadamente na próxima tela.\n\nSe continuar só neste dispositivo, não enviaremos a visualização nem sua resposta. A pergunta e o retorno serão os mesmos."
        )
    }

    static var keepLocal: String {
        L10n.t6(
            ko: "이 기기에서만 계속하기",
            ja: "この端末だけで続ける",
            en: "Continue on this device only",
            es: "Continuar solo en este dispositivo",
            fr: "Continuer sur cet appareil uniquement",
            de: "Nur auf diesem Gerät fortfahren",
            ptBR: "Continuar só neste dispositivo"
        )
    }

    static var shareView: String {
        L10n.t6(
            ko: "표시 기록을 공유하고 계속하기",
            ja: "表示を共有して続ける",
            en: "Share the view and continue",
            es: "Compartir la visualización y continuar",
            fr: "Partager l’affichage et continuer",
            de: "Aufruf teilen und fortfahren",
            ptBR: "Compartilhar a visualização e continuar"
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
