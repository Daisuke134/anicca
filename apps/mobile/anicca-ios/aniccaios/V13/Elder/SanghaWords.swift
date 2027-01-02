import Foundation

/// Seven-language calm Buddhist copy for Sit Together and Friend Streak (Buddhist edition).
/// Follows DESIGN.md ("A Buddhist company"): zero guilt, zero countdown panic, zero shaming on missed days.
enum SanghaWords {
    static var menuTitle: String {
        L10n.t6(
            ko: "함께 앉기 · 도반 연속 기록",
            ja: "一緒に坐る・友だちとの連続記録",
            en: "Sit Together & Friend Streaks",
            es: "Sentarse juntos y rachas con amigos",
            fr: "Méditer ensemble et séries entre amis",
            de: "Gemeinsam sitzen & Freunde-Serien",
            ptBR: "Sentar juntos e sequências com amigos"
        )
    }

    static var navTitle: String {
        L10n.t6(
            ko: "함께 앉기",
            ja: "一緒に坐る",
            en: "Sit Together",
            es: "Sentarse juntos",
            fr: "Méditer ensemble",
            de: "Gemeinsam sitzen",
            ptBR: "Sentar juntos"
        )
    }

    static var sitSectionTitle: String {
        L10n.t6(
            ko: "지금 함께 앉기",
            ja: "いま一緒に坐る",
            en: "Sit together now",
            es: "Sentarse juntos ahora",
            fr: "S’asseoir ensemble maintenant",
            de: "Jetzt gemeinsam sitzen",
            ptBR: "Sentar juntos agora"
        )
    }

    static var sitSectionSubtitle: String {
        L10n.t6(
            ko: "말없이 같은 시간에 숨을 봅니다. 끝나면 서로 수희를 전해요.",
            ja: "静かに同じ時を坐ります。終えたら、そっと随喜を届けます。",
            en: "Sit in quiet awareness at the same hour, then share a moment of rejoicing.",
            es: "Siéntate en silencio a la misma hora y comparte un gesto de alegría.",
            fr: "Assieds-toi en silence à la même heure, puis partage un instant de réjouissance.",
            de: "Sitze still zur gleichen Zeit und teile danach ein stilles Mitfreuen.",
            ptBR: "Sente-se em silêncio no mesmo horário e compartilhe um gesto de alegria."
        )
    }

    static func liveSitters(_ count: Int) -> String {
        L10n.t6(
            ko: "지금 \(count)명이 함께 앉고 있어요",
            ja: "いま \(count)人が一緒に坐っています",
            en: count == 1 ? "1 person sitting now" : "\(count) people sitting now",
            es: count == 1 ? "1 persona sentada ahora" : "\(count) personas sentadas ahora",
            fr: count == 1 ? "1 personne assise en ce moment" : "\(count) personnes assises en ce moment",
            de: count == 1 ? "1 Person sitzt gerade" : "\(count) Personen sitzen gerade",
            ptBR: count == 1 ? "1 pessoa sentada agora" : "\(count) pessoas sentadas agora"
        )
    }

    static var localSitStatus: String {
        L10n.t6(
            ko: "이 자리에서 바로 시작합니다",
            ja: "この場から静かに始めます",
            en: "Quiet sitting room ready here",
            es: "Sala tranquila lista aquí",
            fr: "Salle silencieuse prête ici",
            de: "Stiller Sitzraum hier bereit",
            ptBR: "Sala silenciosa pronta aqui"
        )
    }

    static func nextBellSlot(_ time: String, inMinutes: Int) -> String {
        L10n.t6(
            ko: "다음 정시 종소리 \(time) (\(inMinutes)분 뒤)",
            ja: "次の定時の鐘 \(time)（あと\(inMinutes)分）",
            en: "Next shared bell \(time) (in \(inMinutes) min)",
            es: "Próxima campana compartida \(time) (en \(inMinutes) min)",
            fr: "Prochaine cloche partagée à \(time) (dans \(inMinutes) min)",
            de: "Nächste gemeinsame Glocke \(time) (in \(inMinutes) Min.)",
            ptBR: "Próximo sino compartilhado \(time) (em \(inMinutes) min)"
        )
    }

    static func minutesOption(_ minutes: Int) -> String {
        L10n.t6(
            ko: "\(minutes)분",
            ja: "\(minutes)分",
            en: "\(minutes) min",
            es: "\(minutes) min",
            fr: "\(minutes) min",
            de: "\(minutes) Min.",
            ptBR: "\(minutes) min"
        )
    }

    static var startSitTogether: String {
        L10n.t6(
            ko: "함께 앉기 시작",
            ja: "一緒に坐る",
            en: "Begin sitting together",
            es: "Empezar a sentarnos juntos",
            fr: "Commencer à méditer ensemble",
            de: "Gemeinsam sitzen starten",
            ptBR: "Começar a sentar juntos"
        )
    }

    static var sitTogetherInProgress: String {
        L10n.t6(
            ko: "숨이 들어오고 나가는 것을 함께 지켜봅니다.",
            ja: "息の出入りを、同じ時の中で静かに見ていよう。",
            en: "Watch each breath come and go together in stillness.",
            es: "Observa entrar y salir cada respiración en quietud compartida.",
            fr: "Observe chaque souffle aller et venir dans un calme partagé.",
            de: "Beobachte jeden Atemzug gemeinsam in der Stille.",
            ptBR: "Observe cada respiração ir e vir juntos em quietude."
        )
    }

    static var sitFinishedTitle: String {
        L10n.t6(
            ko: "함께 앉아 고마워요",
            ja: "一緒に坐りました",
            en: "You sat together",
            es: "Se sentaron juntos",
            fr: "Vous avez médité ensemble",
            de: "Gemeinsam gesessen",
            ptBR: "Vocês sentaram juntos"
        )
    }

    static var sitFinishedBody: String {
        L10n.t6(
            ko: "오늘의 한 호흡이 도반과의 길에도 담겼습니다.",
            ja: "今日の一座が、友だちとの歩みにも静かに重なりました。",
            en: "Today’s quiet sit now counts toward your shared path.",
            es: "La práctica de hoy ya suma a tu camino compartido.",
            fr: "La séance d’aujourd’hui compte maintenant pour votre chemin partagé.",
            de: "Deine heutige Sitzung zählt nun für euren gemeinsamen Weg.",
            ptBR: "A prática de hoje já conta para o caminho compartilhado."
        )
    }

    static var sendRejoice: String {
        L10n.t6(
            ko: "수희 보내기 (함께해 고마워요)",
            ja: "随喜を送る（一緒に坐ってありがとう）",
            en: "Send rejoicing (Thanks for sitting)",
            es: "Enviar alegría (Gracias por sentarte)",
            fr: "Envoyer une réjouissance (Merci d’avoir médité)",
            de: "Mitfreuen senden (Danke fürs Mitsitzen)",
            ptBR: "Enviar alegria (Obrigado por sentar)"
        )
    }

    static var rejoicedDone: String {
        L10n.t6(
            ko: "수희를 전했어요",
            ja: "随喜を届けました",
            en: "Rejoicing sent",
            es: "Alegría enviada",
            fr: "Réjouissance envoyée",
            de: "Mitfreuen gesendet",
            ptBR: "Alegria enviada"
        )
    }

    static var friendSectionTitle: String {
        L10n.t6(
            ko: "도반 연속 기록 (최대 5명)",
            ja: "友だちとの連続記録（最大5人）",
            en: "Friend Streaks (up to 5)",
            es: "Rachas con amigos (hasta 5)",
            fr: "Séries entre amis (jusqu’à 5)",
            de: "Freunde-Serien (bis zu 5)",
            ptBR: "Sequências com amigos (até 5)"
        )
    }

    static var friendSectionSubtitle: String {
        L10n.t6(
            ko: "서로 하루 한 번 마음을 볼 때 함께 이어집니다. 쉬는 날이 있어도 탓하지 않아요.",
            ja: "ふたりとも今日の一歩を歩めた日に重なります。休んだ日があっても責めません。",
            en: "A day counts when both of you practice once today. A missed day carries no blame.",
            es: "Un día cuenta cuando ambos practican una vez hoy. Un día libre no trae reproches.",
            fr: "Un jour compte quand vous pratiquez tous les deux aujourd’hui. Aucun reproche en cas de pause.",
            de: "Ein Tag zählt, wenn ihr beide heute einmal übt. Ein Ruhetag trägt keinen Vorwurf.",
            ptBR: "Um dia conta quando ambos praticam uma vez hoje. Um dia sem prática não traz culpa."
        )
    }

    static func slotProgress(_ count: Int, max: Int) -> String {
        L10n.t6(
            ko: "\(count) / \(max)명 연결됨",
            ja: "\(count) / \(max)人",
            en: "\(count) / \(max) friends",
            es: "\(count) / \(max) amigos",
            fr: "\(count) / \(max) amis",
            de: "\(count) / \(max) Freunde",
            ptBR: "\(count) / \(max) amigos"
        )
    }

    static var myCodeLabel: String {
        L10n.t6(
            ko: "나의 도반 코드",
            ja: "あなたの招待コード",
            en: "Your invite code",
            es: "Tu código de invitación",
            fr: "Ton code d’invitation",
            de: "Dein Einladungscode",
            ptBR: "Seu código de convite"
        )
    }

    static var shareInviteButton: String {
        L10n.t6(
            ko: "초대 링크 보내기",
            ja: "招待リンクを送る",
            en: "Share invite link",
            es: "Enviar enlace de invitación",
            fr: "Partager le lien d’invitation",
            de: "Einladungslink teilen",
            ptBR: "Compartilhar link de convite"
        )
    }

    static var addFriendButton: String {
        L10n.t6(
            ko: "코드로 도반 추가",
            ja: "コードで友だちを追加",
            en: "Add friend by code",
            es: "Añadir amigo por código",
            fr: "Ajouter un ami par code",
            de: "Freund per Code hinzufügen",
            ptBR: "Adicionar amigo por código"
        )
    }

    static var emptyFriends: String {
        L10n.t6(
            ko: "아직 연결된 도반이 없어요. 초대 링크를 보내거나 친구의 코드를 입력해 보세요.",
            ja: "まだつながっている友だちはいません。招待リンクを送るか、コードを入れて始めましょう。",
            en: "No friends connected yet. Share your invite link or enter a friend’s code to begin.",
            es: "Aún no tienes amigos conectados. Comparte tu enlace o introduce el código de un amigo.",
            fr: "Aucun ami connecté pour l’instant. Partage ton lien ou saisis le code d’un ami.",
            de: "Noch keine Freunde verbunden. Teile deinen Link oder gib den Code eines Freundes ein.",
            ptBR: "Ainda não há amigos conectados. Compartilhe seu link ou insira o código de um amigo."
        )
    }

    static func sharedDays(_ count: Int) -> String {
        guard count > 0 else {
            return L10n.t6(
                ko: "오늘부터 다시 한 걸음",
                ja: "今日から、また一歩",
                en: "Begin again today",
                es: "Empieza hoy de nuevo",
                fr: "Un pas dès aujourd’hui",
                de: "Heute neu beginnen",
                ptBR: "Comece hoje de novo"
            )
        }
        return L10n.t6(
            ko: "함께 \(count)일 연속",
            ja: "ふたりで \(count)日つづき",
            en: count == 1 ? "1 shared day" : "\(count) shared days",
            es: count == 1 ? "1 día compartido" : "\(count) días compartidos",
            fr: count == 1 ? "1 jour partagé" : "\(count) jours partagés",
            de: count == 1 ? "1 gemeinsamer Tag" : "\(count) gemeinsame Tage",
            ptBR: count == 1 ? "1 dia compartilhado" : "\(count) dias compartilhados"
        )
    }

    static func todayStatus(_ summary: FriendStreak.Summary) -> String {
        switch summary.state {
        case .bothDone:
            return L10n.t6(
                ko: "오늘 둘 다 마음을 보았어요",
                ja: "今日はふたりとも歩めました",
                en: "Both practiced today",
                es: "Ambos practicaron hoy",
                fr: "Vous avez tous les deux pratiqué aujourd’hui",
                de: "Ihr habt heute beide geübt",
                ptBR: "Ambos praticaram hoje"
            )
        case .waitingOnFriend:
            return L10n.t6(
                ko: "나는 완료 · 도반을 기다리는 중",
                ja: "あなたは完了・友だちの一歩待ち",
                en: "You practiced · waiting gently for your friend",
                es: "Ya practicaste · esperando con calma a tu amigo",
                fr: "Tu as pratiqué · en attendant doucement ton ami",
                de: "Du hast geübt · wir warten ruhig auf deinen Freund",
                ptBR: "Você praticou · aguardando seu amigo com calma"
            )
        case .waitingOnMe:
            return L10n.t6(
                ko: "도반이 오늘 먼저 앉았어요",
                ja: "友だちが今日、先に歩みました",
                en: "Your friend already practiced today",
                es: "Tu amigo ya practicó hoy",
                fr: "Ton ami a déjà pratiqué aujourd’hui",
                de: "Dein Freund hat heute schon geübt",
                ptBR: "Seu amigo já praticou hoje"
            )
        case .openToday:
            return L10n.t6(
                ko: "오늘의 한 호흡이 열려 있어요",
                ja: "今日の一呼吸から始められます",
                en: "Open for today’s breath",
                es: "Abierto para la respiración de hoy",
                fr: "Ouvert pour le souffle d’aujourd’hui",
                de: "Offen für den heutigen Atemzug",
                ptBR: "Aberto para a respiração de hoje"
            )
        }
    }

    static var rejoiceButton: String {
        L10n.t6(
            ko: "수희하기",
            ja: "随喜する",
            en: "Rejoice",
            es: "Alegrarse",
            fr: "Se réjouir",
            de: "Mitfreuen",
            ptBR: "Alegrar-se"
        )
    }

    static var gentleNudgeButton: String {
        L10n.t6(
            ko: "따뜻하게 한마디 보내기",
            ja: "ひと声かける",
            en: "Send a gentle invite",
            es: "Enviar una invitación suave",
            fr: "Envoyer un mot doux",
            de: "Sanft einladen",
            ptBR: "Enviar um convite gentil"
        )
    }

    static var markFriendDone: String {
        L10n.t6(
            ko: "도반 오늘 실천 기록",
            ja: "友だちの今日を記録",
            en: "Mark friend’s practice today",
            es: "Registrar práctica de tu amigo hoy",
            fr: "Noter la pratique de ton ami",
            de: "Heutige Übung des Freundes vermerken",
            ptBR: "Registrar prática do amigo hoje"
        )
    }

    static var removeFriend: String {
        L10n.t6(
            ko: "연결 해제",
            ja: "つながりを外す",
            en: "Remove",
            es: "Quitar",
            fr: "Retirer",
            de: "Entfernen",
            ptBR: "Remover"
        )
    }

    static var removeConfirmTitle: String {
        L10n.t6(
            ko: "이 도반과의 연속 기록을 그만둘까요?",
            ja: "この友だちとの連続記録を外しますか？",
            en: "Leave this Friend Streak?",
            es: "¿Dejar esta racha con amigo?",
            fr: "Quitter cette série entre amis ?",
            de: "Diese Freunde-Serie verlassen?",
            ptBR: "Sair desta sequência com amigo?"
        )
    }

    static var addSheetTitle: String {
        L10n.t6(
            ko: "도반 추가",
            ja: "友だちを追加",
            en: "Add a friend",
            es: "Añadir amigo",
            fr: "Ajouter un ami",
            de: "Freund hinzufügen",
            ptBR: "Adicionar amigo"
        )
    }

    static var codeFieldLabel: String {
        L10n.t6(
            ko: "초대 코드 또는 링크",
            ja: "招待コード または リンク",
            en: "Invite code or link",
            es: "Código o enlace de invitación",
            fr: "Code ou lien d’invitation",
            de: "Einladungscode oder Link",
            ptBR: "Código ou link de convite"
        )
    }

    static var nameFieldLabel: String {
        L10n.t6(
            ko: "표시 이름 (선택)",
            ja: "呼び名（任意）",
            en: "Display name (optional)",
            es: "Nombre visible (opcional)",
            fr: "Prénom ou surnom (facultatif)",
            de: "Anzeigename (optional)",
            ptBR: "Nome de exibição (opcional)"
        )
    }

    static var connectConfirm: String {
        L10n.t6(
            ko: "연결하기",
            ja: "つながる",
            en: "Connect",
            es: "Conectar",
            fr: "Connecter",
            de: "Verbinden",
            ptBR: "Conectar"
        )
    }

    static var cancel: String {
        L10n.t6(
            ko: "취소",
            ja: "キャンセル",
            en: "Cancel",
            es: "Cancelar",
            fr: "Annuler",
            de: "Abbrechen",
            ptBR: "Cancelar"
        )
    }

    static var close: String {
        L10n.t6(
            ko: "닫기",
            ja: "閉じる",
            en: "Close",
            es: "Cerrar",
            fr: "Fermer",
            de: "Schließen",
            ptBR: "Fechar"
        )
    }

    static func addError(_ result: FriendStreakBoard.AddResult) -> String? {
        switch result {
        case .added, .updated:
            return nil
        case .invalidCode:
            return L10n.t6(
                ko: "코드를 확인해 주세요 (예: ANICCA-XXXXXX)",
                ja: "コードを確認してください（例：ANICCA-XXXXXX）",
                en: "Please check the code (e.g. ANICCA-XXXXXX).",
                es: "Revisa el código (ej. ANICCA-XXXXXX).",
                fr: "Vérifie le code (ex. ANICCA-XXXXXX).",
                de: "Bitte prüfe den Code (z. B. ANICCA-XXXXXX).",
                ptBR: "Confira o código (ex.: ANICCA-XXXXXX)."
            )
        case .selfCode:
            return L10n.t6(
                ko: "내 코드가 아닌 도반의 코드를 입력해 주세요.",
                ja: "ご自身のコードではなく、友だちのコードを入力してください。",
                en: "Enter your friend’s code rather than your own.",
                es: "Introduce el código de tu amigo, no el tuyo.",
                fr: "Saisis le code de ton ami plutôt que le tien.",
                de: "Gib den Code deines Freundes statt deines eigenen ein.",
                ptBR: "Insira o código do seu amigo, não o seu."
            )
        case .full:
            return L10n.t6(
                ko: "도반 연속 기록은 최대 5명까지 함께할 수 있어요.",
                ja: "友だちとの連続記録は最大5人までです。",
                en: "You can share Friend Streaks with up to 5 friends.",
                es: "Puedes compartir rachas con hasta 5 amigos.",
                fr: "Tu peux partager des séries avec 5 amis au maximum.",
                de: "Du kannst Serien mit bis zu 5 Freunden teilen.",
                ptBR: "Você pode compartilhar sequências com até 5 amigos."
            )
        }
    }

    static func inviteShareMessage(code: String, deepLink: URL?) -> String {
        let formatted = FriendStreakBoard.formattedCode(code)
        let lead = L10n.t6(
            ko: "아니짜에서 같이 한 호흡 쉬어 갈래요? 도반 코드: \(formatted)",
            ja: "アニッチャで一緒に坐りませんか？招待コード：\(formatted)",
            en: "Want to sit quietly together on Anicca? Friend code: \(formatted)",
            es: "¿Te sientas en silencio conmigo en Anicca? Código: \(formatted)",
            fr: "Tu veux méditer en silence avec moi sur Anicca ? Code : \(formatted)",
            de: "Magst du auf Anicca still mit mir sitzen? Code: \(formatted)",
            ptBR: "Quer sentar em silêncio comigo no Anicca? Código: \(formatted)"
        )
        if let deepLink {
            return "\(lead)\n\(deepLink.absoluteString)\n\(SanghaLink.storeFallbackURL)"
        }
        return "\(lead)\n\(SanghaLink.storeFallbackURL)"
    }

    static func gentleNudgeMessage(friendName: String, myCode: String, deepLink: URL?) -> String {
        let lead = L10n.t6(
            ko: "\(friendName)님, 오늘 한 호흡 같이 쉬어 갈까요? 나는 방금 마음을 보았어요.",
            ja: "\(friendName)さん、今日の一息、いっしょにどう？わたしは今終えたところです。",
            en: "Hi \(friendName), want to take one quiet breath today? I just finished my practice.",
            es: "Hola \(friendName), ¿hacemos una respiración tranquila hoy? Yo acabo de practicar.",
            fr: "Bonjour \(friendName), envie d’une respiration paisible aujourd’hui ? Je viens de pratiquer.",
            de: "Hallo \(friendName), magst du heute einen ruhigen Atemzug nehmen? Ich habe gerade geübt.",
            ptBR: "Olá \(friendName), que tal uma respiração tranquila hoje? Acabei de praticar."
        )
        let formatted = FriendStreakBoard.formattedCode(myCode)
        if let deepLink {
            return "\(lead)\n\(deepLink.absoluteString)\n(\(formatted))"
        }
        return "\(lead)\n(\(formatted))"
    }
}
