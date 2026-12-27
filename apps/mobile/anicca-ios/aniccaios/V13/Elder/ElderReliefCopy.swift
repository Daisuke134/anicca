import Foundation

enum ElderReliefCopy {
    /// 「とくにない」では、本人が特定の悩みを挙げたことにしない。
    static func prompt(worry: String?) -> String {
        guard let worry else {
            return L10n.t6(
                ja: "初日と比べて、今の心の重さはどう？",
                en: "Compared with your first day, how heavily are things weighing on you overall?",
                es: "En general, ¿cuánto te pesan las cosas hoy en comparación con el primer día?",
                fr: "Dans l’ensemble, à quel point les choses te pèsent-elles aujourd’hui par rapport au premier jour ?",
                de: "Wie sehr fühlst du dich heute insgesamt belastet, verglichen mit dem ersten Tag?",
                ptBR: "De modo geral, quanto as coisas pesam para você hoje em comparação com o primeiro dia?"
            )
        }
        return L10n.t6(
            ja: "初日に『\(worry)』を選んだね。あの日と比べて、今の気持ちの重さはどう？",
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
            L10n.t6(ja: "軽くなった", en: "Less", es: "Menos", fr: "Moins", de: "Weniger", ptBR: "Menos")
        case .little:
            L10n.t6(ja: "少し軽くなった", en: "A little less", es: "Un poco menos", fr: "Un peu moins", de: "Etwas weniger", ptBR: "Um pouco menos")
        case .same:
            L10n.t6(ja: "変わらない", en: "About the same", es: "Igual", fr: "Autant", de: "Genauso sehr", ptBR: "O mesmo")
        case .heavier:
            L10n.t6(ja: "重くなった", en: "More", es: "Más", fr: "Plus", de: "Mehr", ptBR: "Mais")
        }
    }

    static func reply(_ answer: ElderRelief.Answer) -> String {
        switch answer {
        case .lighter:
            L10n.t6(
                ja: "そうか。今は軽く感じるんだね。",
                en: "It feels lighter now. Thank you for telling me.",
                es: "Ahora te pesa menos. Gracias por contármelo.",
                fr: "Ça te pèse moins maintenant. Merci de me l’avoir dit.",
                de: "Es belastet dich jetzt weniger. Danke, dass du mir das erzählt hast.",
                ptBR: "Agora pesa menos para você. Agradeço por me contar."
            )
        case .little:
            L10n.t6(
                ja: "少し軽く感じるんだね。",
                en: "It feels a little lighter now.",
                es: "Ahora te pesa un poco menos.",
                fr: "Ça te pèse un peu moins maintenant.",
                de: "Es belastet dich jetzt ein bisschen weniger.",
                ptBR: "Agora pesa um pouco menos para você."
            )
        case .same:
            L10n.t6(
                ja: "今も変わらないんだね。焦らなくていいよ。",
                en: "It still feels the same. There’s no rush.",
                es: "Te sigue pesando igual. No hay prisa.",
                fr: "Ça te pèse toujours autant. Prends ton temps.",
                de: "Es belastet dich noch genauso. Lass dir Zeit.",
                ptBR: "Continua pesando do mesmo jeito. Não precisa ter pressa."
            )
        case .heavier:
            L10n.t6(
                ja: "今は前より重いんだね。話してくれてありがとう。",
                en: "It feels heavier now. Thank you for telling me.",
                es: "Ahora te pesa más. Gracias por contármelo.",
                fr: "Ça te pèse davantage maintenant. Merci de me l’avoir dit.",
                de: "Es belastet dich jetzt mehr. Danke, dass du mir das erzählt hast.",
                ptBR: "Agora pesa mais para você. Agradeço por me contar."
            )
        }
    }

    static var skip: String {
        L10n.t6(ja: "答えずに進む", en: "Skip", es: "Saltar esta pregunta",
                fr: "Passer cette question", de: "Frage überspringen", ptBR: "Pular esta pergunta")
    }

    static var permission: String {
        L10n.t6(ja: "この質問の表示を記録してもいいですか？", en: "May we record this question being shown?",
                es: "¿Podemos registrar que se mostró esta pregunta?", fr: "Peut-on enregistrer l’affichage de cette question ?",
                de: "Dürfen wir erfassen, dass du diese Frage siehst?", ptBR: "Podemos registrar que esta pergunta foi exibida?")
    }

    static var invitation: String {
        L10n.t6(
            ja: "許可すると、回答をスキップしても質問の表示をMixpanelに送ります。利用者とセッションのID、アプリの版とビルドID、言語、端末の地域、App Storeの国、時刻、試験版の利用歴、初回取得日（分かる場合）などが付きます。次の画面で共有をオンにして回答を選んだときだけ、回答にも同じ情報を付けて送ります。端末の履歴を消しても送信済みの記録は残ります。",
            en: "If you agree, Mixpanel records that you saw this question even if you skip it. Details include your user and session IDs, app version and build ID, language, device region, App Store country, time, test build use and first download date if known. We send your answer with those same details only if you turn on sharing and select an answer on the next screen. Clearing your device history won’t erase data already sent.",
            es: "Si aceptas, Mixpanel registra que viste la pregunta aunque la saltes. Se incluyen tus ID de usuario y sesión, versión e ID de compilación de la app, idioma, región del dispositivo, país de la App Store, hora, uso de versiones de prueba y fecha de la primera descarga si se conoce. Solo enviamos tu respuesta con esos mismos datos si activas la opción de compartir y eliges una respuesta en la siguiente pantalla. Borrar el historial del dispositivo no elimina los datos enviados.",
            fr: "Si tu acceptes, Mixpanel enregistre l’affichage de la question, même si tu la passes. Cela inclut tes identifiants d’utilisateur et de session, la version et l’identifiant de compilation de l’app, la langue, la région de l’appareil, le pays de l’App Store, l’heure, l’utilisation de versions de test et la date du premier téléchargement si elle est connue. Nous envoyons ta réponse avec ces mêmes informations seulement si tu actives le partage et choisis une réponse à l’écran suivant. Effacer l’historique de l’appareil ne supprime pas les données envoyées.",
            de: "Wenn du zustimmst, erfasst Mixpanel die Anzeige der Frage, auch wenn du sie überspringst. Dazu gehören Nutzer- und Sitzungs-ID, App-Version und Build-ID, Sprache, Region des Geräts, Land im App Store, Uhrzeit, Nutzung von Testversionen und, falls bekannt, das erste Download-Datum. Wir senden deine Antwort mit denselben Angaben nur, wenn du im nächsten Schritt die Freigabe aktivierst und eine Antwort wählst. Das Löschen des Verlaufs auf dem Gerät löscht keine gesendeten Daten.",
            ptBR: "Se você concordar, o Mixpanel registra que viu a pergunta mesmo se você pular. Os dados incluem seus IDs de usuário e sessão, versão e ID da compilação do app, idioma, região do aparelho, país da App Store, horário, uso de versões de teste e data do primeiro download, se conhecida. Só enviamos sua resposta com esses mesmos dados se você ativar o compartilhamento e escolher uma resposta na próxima tela. Apagar o histórico do aparelho não exclui os dados enviados."
        )
    }

    static var onDevice: String {
        L10n.t6(ja: "送らずに続ける", en: "Continue without sending", es: "Continuar sin enviar",
                fr: "Continuer sans envoyer", de: "Ohne Senden fortfahren", ptBR: "Continuar sem enviar")
    }

    static var allowView: String {
        L10n.t6(ja: "表示の記録を許可する", en: "Allow view recording", es: "Permitir el registro de la vista",
                fr: "Autoriser l’enregistrement de l’affichage", de: "Aufruf erfassen lassen", ptBR: "Permitir o registro da exibição")
    }

    static var trialNotice: String {
        L10n.t6(
            ja: "この試験では回答しなくても、この画面を開いたことを利用者IDとともにMixpanelに送ります。",
            en: "In this test, Mixpanel records this screen view with your user ID even if you skip.",
            es: "En esta prueba, Mixpanel registra que abriste esta pantalla con tu ID de usuario, aunque no respondas.",
            fr: "Pour ce test, Mixpanel enregistre l’ouverture de cet écran avec ton ID utilisateur, même sans réponse.",
            de: "In diesem Test protokolliert Mixpanel den Aufruf mit deiner Nutzer-ID, auch wenn du nicht antwortest.",
            ptBR: "Neste teste, o Mixpanel registra que você abriu esta tela com seu ID de usuário, mesmo sem responder."
        )
    }

    static var share: String {
        L10n.t6(
            ja: "この回答をMixpanelで共有する（任意）",
            en: "Share this answer with Mixpanel (optional)",
            es: "Compartir esta respuesta con Mixpanel (opcional)",
            fr: "Partager cette réponse avec Mixpanel (facultatif)",
            de: "Diese Antwort mit Mixpanel teilen (optional)",
            ptBR: "Compartilhar esta resposta com o Mixpanel (opcional)"
        )
    }

    static var local: String {
        L10n.t6(
            ja: "回答は送信されません。",
            en: "Your answer won’t be sent.",
            es: "Tu respuesta no se enviará.",
            fr: "Ta réponse ne sera pas envoyée.",
            de: "Deine Antwort wird nicht gesendet.",
            ptBR: "Sua resposta não será enviada."
        )
    }
}
