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

    /// どの版でも本当のこと。押さなければ、見たことも答えも送らない。
    static var local: String {
        L10n.t6(
            ko: "다음에 ‘보내도 좋아요’를 누르지 않는 한, 답은 이 기기에만 머뭅니다.",
            ja: "次に「送ってよい」を押さないかぎり、答えはこの端末から出ません。",
            en: "Your answer stays on this device unless you then tap “OK to send”.",
            es: "Tu respuesta se queda en este dispositivo, salvo que después toques «Sí, enviar».",
            fr: "Ta réponse reste sur cet appareil, sauf si tu touches ensuite « D’accord, envoyer ».",
            de: "Deine Antwort bleibt auf diesem Gerät, außer du tippst danach auf „Ja, senden“.",
            ptBR: "Sua resposta fica neste dispositivo, a menos que você toque depois em “Pode enviar”."
        )
    }

    /// 送るものを全部書く。増やす時は、先にここと、プライバシーポリシーを直す。
    static var ask: String {
        L10n.t6(
            ko: "이 답을 저희에게 보내 주시겠어요? 마음의 무게가 달라지는지 알기 위해 답의 수를 셉니다.\n\n보내면 고른 답과 질문을 본 시각이 사용자 ID, 세션, 앱 버전, 언어, 지역 등 평소의 이용 정보와 함께 분석 서비스 Mixpanel로 갑니다. 직접 쓴 글은 들어가지 않습니다. 나중에 메뉴에서 거둘 수 있습니다.",
            ja: "この答えを、わたしたちに送ってもよいですか？ 心の重さが変わっているかを知るために、数を数えます。\n\n送ると、選んだ答えと質問を見た時刻が、利用者ID、利用セッション、アプリの版、言語、地域などのいつもの利用情報とともに、分析サービスのMixpanelに届きます。自由に書いた文は含みません。あとからメニューで取り消せます。",
            en: "May we receive this answer? We count answers to learn whether things are getting lighter for people.\n\nIf you send it, your choice and the time you saw the question go to Mixpanel, our analytics service, with the usual usage details such as your user ID, session, app version, language and region. Nothing you have written is included. You can take it back later in the menu.",
            es: "¿Podemos recibir esta respuesta? Contamos las respuestas para saber si a las personas les pesan menos las cosas.\n\nSi la envías, tu elección y la hora en que viste la pregunta llegan a Mixpanel, nuestro servicio de análisis, con los datos de uso habituales, como tu ID de usuario, sesión, versión de la app, idioma y región. No incluye nada que hayas escrito. Puedes retirarla después en el menú.",
            fr: "Pouvons-nous recevoir cette réponse ? Nous comptons les réponses pour savoir si les choses pèsent moins aux gens.\n\nSi tu l’envoies, ton choix et l’heure où tu as vu la question vont à Mixpanel, notre service d’analyse, avec les données d’utilisation habituelles, comme ton ID utilisateur, ta session, la version de l’app, ta langue et ta région. Rien de ce que tu as écrit n’est inclus. Tu peux la retirer plus tard dans le menu.",
            de: "Dürfen wir diese Antwort erhalten? Wir zählen die Antworten, um zu erfahren, ob es für die Menschen leichter wird.\n\nWenn du sie sendest, gehen deine Auswahl und der Zeitpunkt, zu dem du die Frage gesehen hast, an unseren Analysedienst Mixpanel, zusammen mit den üblichen Nutzungsdaten wie Nutzer-ID, Sitzung, App-Version, Sprache und Region. Nichts, was du geschrieben hast, ist dabei. Du kannst die Antwort später im Menü zurücknehmen.",
            ptBR: "Podemos receber esta resposta? Contamos as respostas para saber se as coisas estão pesando menos para as pessoas.\n\nSe você enviar, sua escolha e o horário em que você viu a pergunta vão para o Mixpanel, nosso serviço de análise, com os dados de uso de sempre, como ID de usuário, sessão, versão do app, idioma e região. Nada do que você escreveu é incluído. Você pode retirar a resposta depois no menu."
        )
    }

    static var send: String {
        L10n.t6(
            ko: "보내도 좋아요",
            ja: "送ってよい",
            en: "OK to send",
            es: "Sí, enviar",
            fr: "D’accord, envoyer",
            de: "Ja, senden",
            ptBR: "Pode enviar"
        )
    }

    static var dontSend: String {
        L10n.t6(
            ko: "보내지 않기",
            ja: "送らない",
            en: "Don’t send",
            es: "No enviar",
            fr: "Ne pas envoyer",
            de: "Nicht senden",
            ptBR: "Não enviar"
        )
    }

    /// メニューの一行。送った人にだけ出す。
    static var takeBack: String {
        L10n.t6(
            ko: "보낸 답 거두기",
            ja: "送った答えを取り消す",
            en: "Take back the answer I sent",
            es: "Retirar la respuesta que envié",
            fr: "Retirer la réponse envoyée",
            de: "Gesendete Antwort zurücknehmen",
            ptBR: "Retirar a resposta que enviei"
        )
    }

    static var takenBack: String {
        L10n.t6(
            ko: "거두었습니다. 다음 집계부터 이 답을 빼겠습니다. Mixpanel에 남은 기록까지 지우려면 keiodaisuke@gmail.com으로 알려 주세요.",
            ja: "取り消しました。次の集計から、この答えを外します。Mixpanelに残る記録も消したい時は、keiodaisuke@gmail.com へお知らせください。",
            en: "Taken back. We’ll leave this answer out from our next count. To delete the record kept in Mixpanel too, write to keiodaisuke@gmail.com.",
            es: "Retirada. No la incluiremos a partir del próximo recuento. Para borrar también el registro guardado en Mixpanel, escribe a keiodaisuke@gmail.com.",
            fr: "Réponse retirée. Nous ne la compterons plus dès le prochain calcul. Pour effacer aussi la trace conservée dans Mixpanel, écris à keiodaisuke@gmail.com.",
            de: "Zurückgenommen. Ab der nächsten Zählung lassen wir diese Antwort weg. Soll auch der Eintrag bei Mixpanel gelöscht werden, schreib an keiodaisuke@gmail.com.",
            ptBR: "Resposta retirada. Ela fica fora a partir da próxima contagem. Para apagar também o registro guardado no Mixpanel, escreva para keiodaisuke@gmail.com."
        )
    }

    static var takeBackFailed: String {
        L10n.t6(
            ko: "지금은 거둘 수 없습니다. 답을 보냈을 때와 같은 계정인지 확인하거나 keiodaisuke@gmail.com으로 알려 주세요.",
            ja: "いまは取り消せませんでした。送った時と同じアカウントか確かめるか、keiodaisuke@gmail.com へお知らせください。",
            en: "We couldn’t take it back now. Check that you’re using the same account as when you sent it, or write to keiodaisuke@gmail.com.",
            es: "Ahora no hemos podido retirarla. Comprueba que usas la misma cuenta con la que la enviaste o escribe a keiodaisuke@gmail.com.",
            fr: "Impossible de la retirer pour l’instant. Vérifie que tu utilises le même compte qu’à l’envoi, ou écris à keiodaisuke@gmail.com.",
            de: "Das hat gerade nicht geklappt. Prüfe, ob du dasselbe Konto wie beim Senden nutzt, oder schreib an keiodaisuke@gmail.com.",
            ptBR: "Não foi possível retirar agora. Confira se você está na mesma conta de quando enviou ou escreva para keiodaisuke@gmail.com."
        )
    }
}
