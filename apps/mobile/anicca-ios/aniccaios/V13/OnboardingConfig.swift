import Foundation

// MARK: - 言語・文言(体験練り込みで変更される前提。すべてここに変数化)
// 出所: files/design/onboarding-v13/screens.md(デザイン承認済み 2026-12-04)

enum L10n {
    static let supportedLocales: [String] = ["en", "ja", "es", "fr", "de", "pt-BR"]

    static func resolveLocale(_ identifier: String) -> String {
        let lower = identifier.trimmingCharacters(in: .whitespacesAndNewlines)
            .replacingOccurrences(of: "_", with: "-")
            .lowercased()
        if lower.hasPrefix("ja") { return "ja" }
        if lower.hasPrefix("es") { return "es" }
        if lower.hasPrefix("fr") { return "fr" }
        if lower.hasPrefix("de") { return "de" }
        if lower.hasPrefix("pt") { return "pt-BR" }
        return "en"
    }

    // テスト用の上書き(起動引数 -ANICCA_LANG ja / en / es / fr / de / pt-BR)。未指定なら端末優先言語に従う
    static var lang: String = {
        if let forced = UserDefaults.standard.string(forKey: "ANICCA_LANG"), !forced.isEmpty {
            return resolveLocale(forced)
        }
        let preferred = Locale.preferredLanguages.first ?? Locale.current.identifier
        return resolveLocale(preferred)
    }()

    static func t(_ ja: String, _ en: String) -> String { lang == "ja" ? ja : en }

    static func t6(ja: String, en: String, es: String, fr: String, de: String, ptBR: String) -> String {
        switch lang {
        case "ja": return ja
        case "es": return es
        case "fr": return fr
        case "de": return de
        case "pt-BR": return ptBR
        default: return en
        }
    }
}

enum StepKind {
    case welcome            // 1枚目(I Am ch2型)
    case input(key: String, placeholder: String, optional: Bool) // 名前/目標
    case choice(key: String, multi: Bool, optional: Bool, options: [ChoiceOption])
    case scenario(key: String, options: [ScenarioOption]) // 自然な場面の質問(ツイン用)。1つ選ぶと対応する複数キーの値が入る
    case notification       // 通知プライミング(Finch s16型)
    case beforeAfter        // 変化の前後を見せる(25施策 #4 #20)
    case signature(key: String) // 目標への署名(25施策 #2)
    case paywall(index: Int) // Finch s34-37型
}

struct ScenarioOption {
    let id: String
    let title: String
    let values: [String: String]   // answers にまとめてセットするキーと値(Big Five 2項目など)
}

struct ChoiceOption {
    let id: String
    let title: String
}

struct V13OnboardingStep {
    let kind: StepKind
    let title: String
    let subtitle: String
    let mascot: String      // Resources/img のマスコット名
    let source: String      // 写した元(画面定義書の参照用。UIには出さない)
}

enum OnboardingConfig {

    // MARK: 未決事項(Issueで決定。決まるまで変数のまま)
    static var includeUnder18Option = true      // Issue: 18歳未満の扱い
    static var includeGenderQuestion = true     // Issue: 性別収集の要否・法務
    static var priceYearly = 34.99              // Issue: 価格
    static var priceYearlyList = 69.99          // Issue: 価格(定価表示)
    static var freeTrialDays = 7                // Issue: 無料期間
    static var showPaywall = true               // ソフトペイウォール(スキップ可)

    /// Big Five 1特性ぶんの場面質問。key は b5_<trait>1(正方向)と b5_<trait>2(逆転項目)に同時に値を入れる。
    private static func trait(_ t: String, title: String, opts: [String]) -> V13OnboardingStep {
        let levels: [(String, String)] = [("5", "1"), ("4", "2"), ("2", "4"), ("1", "5")]
        let options = opts.enumerated().map { i, o in
            ScenarioOption(id: "\(t)\(i)", title: o, values: ["b5_\(t)1": levels[i].0, "b5_\(t)2": levels[i].1])
        }
        return .init(kind: .scenario(key: "scn_\(t)", options: options),
                     title: title,
                     subtitle: L10n.t6(ja: "あなたに合う話し方をつくるために聞くよ", en: "So I can talk the way that fits you", es: "Así puedo adaptar mi forma de hablar a ti", fr: "Ça m’aide à trouver le ton qui te convient", de: "So kann ich meinen Ton auf dich abstimmen", ptBR: "Assim posso conversar com você do jeito que você prefere"),
                     mascot: "happy", source: "Big Five scenario (own wording; BFI-44 style)")
    }

    static var mascotName: String { L10n.t6(ja: "アニッチャ", en: "Anicca", es: "Anicca", fr: "Anicca", de: "Anicca", ptBR: "Anicca") }

    static var steps: [V13OnboardingStep] {
        var list: [V13OnboardingStep] = [
            .init(kind: .welcome,
                  title: L10n.t6(ja: "わたしはアニッチャ。\n話したいときは、ここに来てね", en: "I'm Anicca.\nCome talk with me", es: "Soy Anicca.\nVen a hablar conmigo cuando quieras", fr: "Je m’appelle Anicca.\nViens me parler quand tu veux", de: "Ich bin Anicca.\nKomm vorbei, wenn du reden möchtest", ptBR: "Eu sou a Anicca.\nVenha conversar comigo quando quiser"),
                  subtitle: "", mascot: "canonical",
                  source: "I Am ch2 Welcome (screensdesign)"),
            .init(kind: .input(key: "name",
                               placeholder: L10n.t6(ja: "名前", en: "Name", es: "Nombre", fr: "Prénom", de: "Dein Name", ptBR: "Nome"), optional: false),
                  title: L10n.t6(ja: "あなたの名前は?", en: "What is your name?", es: "¿Cómo te llamas?", fr: "Comment tu t’appelles ?", de: "Wie heißt du?", ptBR: "Como você se chama?"),
                  subtitle: L10n.t6(ja: "アニッチャがこう呼びます", en: "Anicca will call you this", es: "Así te llamará Anicca", fr: "C’est comme ça qu’Anicca t’appellera", de: "So wird Anicca dich nennen", ptBR: "É assim que a Anicca vai chamar você"),
                  mascot: "happy", source: "Finch s11 (Revyl Atlas)"),
            .init(kind: .notification,
                  title: L10n.t6(ja: "アニッチャから\nリマインドを受け取ろう", en: "Get reminders\nfrom Anicca", es: "Recibe recordatorios\nde Anicca", fr: "Reçois des rappels\nd’Anicca", de: "Lass dich von Anicca\nerinnern", ptBR: "Receba lembretes\nda Anicca"),
                  subtitle: "", mascot: "happy", source: "Finch s16"),
        ]

        // 年齢(Issue未決: includeUnder18Option)
        var ageOptions: [ChoiceOption] = []
        if includeUnder18Option { ageOptions.append(.init(id: "u18", title: L10n.t6(ja: "18歳未満", en: "Under 18", es: "Menos de 18 años", fr: "Moins de 18 ans", de: "Unter 18 Jahren", ptBR: "Menos de 18 anos"))) }
        ageOptions += ["18-24", "25-34", "35-44", "45-54", "55+"].map { .init(id: $0, title: $0) }
        list.append(.init(kind: .choice(key: "age", multi: false, optional: true, options: ageOptions),
                          title: L10n.t6(ja: "何歳ですか?", en: "How old are you?", es: "¿Cuántos años tienes?", fr: "Quel âge as-tu ?", de: "Wie alt bist du?", ptBR: "Qual é a sua idade?"),
                          subtitle: L10n.t6(ja: "あなたに合わせるために使います", en: "This helps us personalize", es: "Esto nos ayuda a adaptar la experiencia a ti", fr: "Ça nous aide à personnaliser ton expérience", de: "So können wir die App auf dich abstimmen", ptBR: "Isso ajuda a personalizar sua experiência"),
                          mascot: "happy", source: "Finch s18"))

        // 性別(Issue未決: includeGenderQuestion)
        if includeGenderQuestion {
            list.append(.init(kind: .choice(key: "gender", multi: false, optional: true, options: [
                                  .init(id: "m", title: L10n.t6(ja: "男性", en: "Male", es: "Hombre", fr: "Homme", de: "Männlich", ptBR: "Masculino")),
                                  .init(id: "f", title: L10n.t6(ja: "女性", en: "Female", es: "Mujer", fr: "Femme", de: "Weiblich", ptBR: "Feminino")),
                                  .init(id: "nb", title: L10n.t6(ja: "ノンバイナリー", en: "Non-binary", es: "Persona no binaria", fr: "Non binaire", de: "Nichtbinär", ptBR: "Pessoa não binária")),
                                  .init(id: "x", title: L10n.t6(ja: "答えない", en: "Prefer not to answer", es: "Prefiero no responder", fr: "Je préfère ne pas répondre", de: "Keine Angabe", ptBR: "Prefiro não responder"))]),
                              title: L10n.t6(ja: "性別は?", en: "What's your gender?", es: "¿Cuál es tu género?", fr: "Quel est ton genre ?", de: "Welches Geschlecht hast du?", ptBR: "Qual é o seu gênero?"),
                              subtitle: "", mascot: "happy", source: "Finch s19"))
        }

        list += [
            .init(kind: .choice(key: "sleep", multi: false, optional: false, options: [
                      .init(id: "5", title: L10n.t6(ja: "5時間未満", en: "Less than 5 hours", es: "Menos de 5 horas", fr: "Moins de 5 heures", de: "Weniger als 5 Stunden", ptBR: "Menos de 5 horas")),
                      .init(id: "57", title: L10n.t6(ja: "5-7時間", en: "5-7 hours", es: "De 5 a 7 horas", fr: "De 5 à 7 heures", de: "5 bis 7 Stunden", ptBR: "De 5 a 7 horas")),
                      .init(id: "79", title: L10n.t6(ja: "7-9時間", en: "7-9 hours", es: "De 7 a 9 horas", fr: "De 7 à 9 heures", de: "7 bis 9 Stunden", ptBR: "De 7 a 9 horas")),
                      .init(id: "9", title: L10n.t6(ja: "9時間より多い", en: "More than 9 hours", es: "Más de 9 horas", fr: "Plus de 9 heures", de: "Mehr als 9 Stunden", ptBR: "Mais de 9 horas"))]),
                  title: L10n.t6(ja: "ふだん、夜どれくらい眠る?", en: "How long do you usually sleep at night?", es: "¿Cuántas horas sueles dormir por la noche?", fr: "Combien d’heures dors-tu en général par nuit ?", de: "Wie lange schläfst du normalerweise nachts?", ptBR: "Quantas horas você costuma dormir por noite?"),
                  subtitle: "", mascot: "sleepy", source: "Finch s21"),
            .init(kind: .choice(key: "morning", multi: false, optional: false, options: [
                      .init(id: "e", title: L10n.t6(ja: "とても簡単", en: "Very easy", es: "Me resulta muy fácil", fr: "C’est très facile", de: "Sehr leicht", ptBR: "É muito fácil")),
                      .init(id: "m", title: L10n.t6(ja: "ときどき簡単", en: "Sometimes easy", es: "A veces me resulta fácil", fr: "Parfois, c’est facile", de: "Manchmal leicht", ptBR: "Às vezes é fácil")),
                      .init(id: "h", title: L10n.t6(ja: "つらい", en: "Hard struggle", es: "Me cuesta mucho", fr: "J’ai beaucoup de mal", de: "Es fällt mir sehr schwer", ptBR: "Tenho muita dificuldade"))]),
                  title: L10n.t6(ja: "布団から出るのは、どれくらい簡単?", en: "How easy is it for you to get out of bed?", es: "¿Te resulta fácil levantarte de la cama?", fr: "Est-ce facile pour toi de sortir du lit ?", de: "Wie leicht fällt es dir, aus dem Bett zu kommen?", ptBR: "É fácil para você sair da cama?"),
                  subtitle: "", mascot: "sleepy", source: "Finch s22"),
            // Finch s24-s26 「How's Life」3問(Revyl Atlas で題材を確認)。選択肢の文言は言い換え。
            .init(kind: .choice(key: "overwhelm", multi: false, optional: false, options: [
                      .init(id: "ow1", title: L10n.t6(ja: "ほとんどない", en: "Almost never", es: "Casi nunca", fr: "Presque jamais", de: "Fast nie", ptBR: "Quase nunca")),
                      .init(id: "ow2", title: L10n.t6(ja: "ときどき", en: "Sometimes", es: "A veces", fr: "Parfois", de: "Manchmal", ptBR: "Às vezes")),
                      .init(id: "ow3", title: L10n.t6(ja: "よくある", en: "Often", es: "A menudo", fr: "Souvent", de: "Häufig", ptBR: "Com frequência")),
                      .init(id: "ow4", title: L10n.t6(ja: "ほとんどいつも", en: "Almost always", es: "Casi siempre", fr: "Presque toujours", de: "Fast immer", ptBR: "Quase sempre"))]),
                  title: L10n.t6(ja: "圧倒されると感じることは、どれくらいある?", en: "How often do you feel overwhelmed?", es: "¿Con qué frecuencia sientes que todo te supera?", fr: "À quelle fréquence as-tu l’impression que tout te dépasse ?", de: "Wie oft hast du das Gefühl, dass dir alles zu viel wird?", ptBR: "Com que frequência você sente que é tudo demais para você?"),
                  subtitle: "", mascot: "happy", source: "Finch s24 (Revyl Atlas)"),
            .init(kind: .choice(key: "support", multi: false, optional: false, options: [
                      .init(id: "sp1", title: L10n.t6(ja: "たくさんいる", en: "A big circle", es: "Muchas personas", fr: "Beaucoup de monde", de: "Auf viele Menschen", ptBR: "Muitas pessoas")),
                      .init(id: "sp2", title: L10n.t6(ja: "数人いる", en: "A few people", es: "Algunas personas", fr: "Quelques personnes", de: "Auf ein paar Menschen", ptBR: "Algumas pessoas")),
                      .init(id: "sp3", title: L10n.t6(ja: "ひとりかふたり", en: "One or two", es: "Una o dos", fr: "Une ou deux", de: "Auf ein oder zwei", ptBR: "Uma ou duas")),
                      .init(id: "sp4", title: L10n.t6(ja: "ほとんどいない", en: "Hardly anyone", es: "Casi nadie", fr: "Presque personne", de: "Auf fast niemanden", ptBR: "Quase ninguém"))]),
                  title: L10n.t6(ja: "頼れる人は、どれくらいいる?", en: "How big is your support network?", es: "¿Con cuántas personas puedes contar?", fr: "Sur combien de personnes peux-tu compter ?", de: "Auf wie viele Menschen kannst du dich verlassen?", ptBR: "Com quantas pessoas você pode contar?"),
                  subtitle: "", mascot: "happy", source: "Finch s25 (Revyl Atlas)"),
            .init(kind: .choice(key: "routine", multi: false, optional: false, options: [
                      .init(id: "rt1", title: L10n.t6(ja: "満足している", en: "Happy with it", es: "Me gusta como está", fr: "Elle me convient", de: "Ich bin zufrieden", ptBR: "Estou feliz com ela")),
                      .init(id: "rt2", title: L10n.t6(ja: "まあまあ", en: "It's okay", es: "Está bien", fr: "Ça va", de: "Ganz okay", ptBR: "Está boa")),
                      .init(id: "rt3", title: L10n.t6(ja: "整えたい", en: "I want to improve it", es: "Quiero mejorarla", fr: "J’aimerais l’améliorer", de: "Ich möchte etwas ändern", ptBR: "Quero melhorar"))]),
                  title: L10n.t6(ja: "いまの毎日のリズムには、満足してる?", en: "How satisfied are you with your routine?", es: "¿Qué te parece tu rutina diaria actual?", fr: "Que penses-tu de ta routine actuelle ?", de: "Wie zufrieden bist du mit deinem Tagesablauf?", ptBR: "Como você se sente em relação à sua rotina atual?"),
                  subtitle: "", mascot: "happy", source: "Finch s26 (Revyl Atlas)"),
            // ツイン用の質問(自然な場面形式)。測る特性は従来と同じ。
            // Big Five は各特性2項目(正方向 x1 / 逆転 x2)。出典は Twin-2K-500 の Big Five 44項目(BFI-44, John et al., 1999)。
            // 1つの選択肢が両方の値を入れる: 高い→(5,1) / やや高い→(4,2) / やや低い→(2,4) / 低い→(1,5)。
            // リスク/損失は Twin-2K-500(CC BY 4.0)の項目と同じ金額・同じ選択の意味で、言い回しだけ変えている。
            trait("e", title: L10n.t6(ja: "休みの日は、どうすごすのが好き?", en: "How do you like to spend a free day?", es: "¿Cómo te gusta pasar un día libre?", fr: "Comment aimes-tu passer une journée libre ?", de: "Wie verbringst du am liebsten einen freien Tag?", ptBR: "Como você gosta de passar um dia de folga?"),
                  opts: [L10n.t6(ja: "友だちと大勢でわいわい", en: "Out with a big group of friends", es: "Salir con un grupo grande de amigos", fr: "Sortir avec une grande bande d’amis", de: "Mit vielen Freunden unterwegs sein", ptBR: "Sair com um grupo grande de amigos"),
                         L10n.t6(ja: "気の合う数人でゆっくり", en: "Relaxing with a few close friends", es: "Relajarme con unos pocos amigos cercanos", fr: "Me détendre avec quelques amis proches", de: "Mit ein paar guten Freunden entspannen", ptBR: "Relaxar com alguns amigos próximos"),
                         L10n.t6(ja: "家で静かに、ときどき人と", en: "Quiet at home, some company now and then", es: "Estar en casa con calma y ver a alguien de vez en cuando", fr: "Rester au calme chez moi, avec un peu de compagnie de temps en temps", de: "In Ruhe zu Hause sein, ab und zu mit Besuch", ptBR: "Ficar em casa com tranquilidade e ter companhia de vez em quando"),
                         L10n.t6(ja: "ひとりの時間がいちばん", en: "Time alone is best", es: "Lo que más me gusta es tener tiempo para mí", fr: "Je préfère avoir du temps pour moi", de: "Am liebsten bin ich allein", ptBR: "Prefiro ter um tempo só para mim")]),
            trait("a", title: L10n.t6(ja: "友だちが落ち込んで連絡してきたら?", en: "A friend reaches out feeling down. You...", es: "Alguien de tu grupo de amigos te escribe porque está triste. ¿Qué haces?", fr: "Un ami te contacte parce qu’il n’a pas le moral. Que fais-tu ?", de: "Jemand aus deinem Freundeskreis meldet sich, weil es ihm schlecht geht. Was tust du?", ptBR: "Um amigo procura você porque está pra baixo. O que você faz?"),
                  opts: [L10n.t6(ja: "すぐ会って、とことん聞く", en: "Meet up and listen for as long as it takes", es: "Quedo con esa persona y la escucho el tiempo que haga falta", fr: "Je vais le voir et je l’écoute aussi longtemps qu’il le faut", de: "Ich treffe die Person und höre zu, solange sie möchte", ptBR: "Vou encontrar meu amigo e escuto pelo tempo que for preciso"),
                         L10n.t6(ja: "時間を作って話を聞く", en: "Make time to listen", es: "Busco un momento para escucharla", fr: "Je prends le temps de l’écouter", de: "Ich nehme mir Zeit zum Zuhören", ptBR: "Reservo um tempo para ouvir"),
                         L10n.t6(ja: "励ましのメッセージを送る", en: "Send an encouraging message", es: "Le envío un mensaje de ánimo", fr: "Je lui envoie un message d’encouragement", de: "Ich schicke eine aufmunternde Nachricht", ptBR: "Mando uma mensagem de incentivo"),
                         L10n.t6(ja: "そっとしておく", en: "Give them space", es: "Le doy espacio", fr: "Je lui laisse de l’espace", de: "Ich lasse der Person Freiraum", ptBR: "Dou espaço a ele")]),
            trait("c", title: L10n.t6(ja: "やることがあるとき、どうする?", en: "When you have something to do, you...", es: "Cuando tienes algo que hacer, ¿cómo te organizas?", fr: "Quand tu as quelque chose à faire, comment t’y prends-tu ?", de: "Wie gehst du vor, wenn du etwas zu erledigen hast?", ptBR: "Quando você tem algo para fazer, como costuma agir?"),
                  opts: [L10n.t6(ja: "すぐ片づける", en: "Do it right away", es: "Lo hago enseguida", fr: "Je le fais tout de suite", de: "Ich erledige es sofort", ptBR: "Faço na hora"),
                         L10n.t6(ja: "段取りを決めてから", en: "Plan first, then do it", es: "Primero lo planifico y luego lo hago", fr: "Je fais un plan avant de m’y mettre", de: "Ich plane zuerst und lege dann los", ptBR: "Primeiro planejo, depois faço"),
                         L10n.t6(ja: "気分が乗ったら", en: "Wait until I feel like it", es: "Espero a que me apetezca", fr: "J’attends d’en avoir envie", de: "Ich warte, bis ich Lust dazu habe", ptBR: "Espero até sentir vontade"),
                         L10n.t6(ja: "ギリギリまで後回し", en: "Put it off until the last minute", es: "Lo dejo para el último momento", fr: "Je repousse jusqu’au dernier moment", de: "Ich schiebe es bis zur letzten Minute auf", ptBR: "Deixo para a última hora")]),
            trait("n", title: L10n.t6(ja: "予定が急に変わったら?", en: "Your plans suddenly change. You...", es: "Tus planes cambian de repente. ¿Cómo reaccionas?", fr: "Tes plans changent brusquement. Comment réagis-tu ?", de: "Deine Pläne ändern sich plötzlich. Wie reagierst du?", ptBR: "Seus planos mudam de repente. Como você reage?"),
                  opts: [L10n.t6(ja: "ずっと気になる", en: "Keep thinking about it", es: "No paro de darle vueltas", fr: "Je n’arrête pas d’y penser", de: "Ich muss ständig daran denken", ptBR: "Não paro de pensar nisso"),
                         L10n.t6(ja: "少しモヤモヤする", en: "Feel a bit uneasy", es: "Me inquieta un poco", fr: "Ça me perturbe un peu", de: "Das verunsichert mich ein wenig", ptBR: "Isso me incomoda um pouco"),
                         L10n.t6(ja: "わりと切り替えられる", en: "Switch gears fairly easily", es: "Me adapto con bastante facilidad", fr: "Je m’adapte assez facilement", de: "Ich kann mich recht leicht umstellen", ptBR: "Consigo me adaptar com facilidade"),
                         L10n.t6(ja: "まったく気にしない", en: "Don't mind at all", es: "No me molesta en absoluto", fr: "Ça ne me dérange pas du tout", de: "Das macht mir gar nichts aus", ptBR: "Isso não me incomoda nem um pouco")]),
            trait("o", title: L10n.t6(ja: "新しいことや、むずかしい話は?", en: "New things and big abstract ideas?", es: "¿Qué te parecen las novedades y las ideas abstractas?", fr: "Que penses-tu des nouveautés et des idées abstraites ?", de: "Wie findest du Neues und abstrakte Ideen?", ptBR: "O que você acha de novidades e ideias abstratas?"),
                  opts: [L10n.t6(ja: "大好き、もっと知りたい", en: "Love them, I want to know more", es: "Me encantan, quiero saber más", fr: "J’adore, j’ai envie d’en savoir plus", de: "Ich liebe das und möchte mehr erfahren", ptBR: "Adoro e quero saber mais"),
                         L10n.t6(ja: "面白そうなら試す", en: "I try them if they look fun", es: "Las pruebo si me parecen interesantes", fr: "J’essaie si ça me paraît intéressant", de: "Wenn es spannend klingt, probiere ich es aus", ptBR: "Experimento se parecer interessante"),
                         L10n.t6(ja: "実用的な話のほうがいい", en: "I prefer practical things", es: "Prefiero las cosas prácticas", fr: "Je préfère les choses concrètes", de: "Praktische Dinge sind mir lieber", ptBR: "Prefiro coisas práticas"),
                         L10n.t6(ja: "慣れたやり方がいちばん", en: "Familiar ways are best", es: "Prefiero lo que ya conozco", fr: "Je préfère mes habitudes", de: "Am liebsten bleibe ich beim Vertrauten", ptBR: "Prefiro o que já conheço")]),
            .init(kind: .input(key: "goal",
                               placeholder: L10n.t6(ja: "たとえば: 朝、ちゃんと起きたい", en: "e.g. wake up on time", es: "Por ejemplo, levantarme a tiempo", fr: "Par exemple, me lever à l’heure", de: "Zum Beispiel pünktlich aufstehen", ptBR: "Por exemplo, acordar na hora certa"),
                               optional: true),
                  title: L10n.t6(ja: "いま、いちばん叶えたいことは?", en: "What is your main goal right now?", es: "¿Cuál es tu objetivo principal ahora mismo?", fr: "Quel est ton objectif principal en ce moment ?", de: "Was ist gerade dein wichtigstes Ziel?", ptBR: "Qual é o seu principal objetivo agora?"),
                   subtitle: L10n.t6(ja: "空のままでもオーケー", en: "Optional", es: "Puedes dejarlo en blanco", fr: "Tu peux laisser ce champ vide", de: "Du kannst das Feld leer lassen", ptBR: "Pode deixar em branco"),
                   mascot: "happy", source: "I Am ch23"),
            .init(kind: .beforeAfter,
                  title: L10n.t6(ja: "ここから、変わっていくよ", en: "From here, things can change", es: "A partir de aquí, las cosas pueden cambiar", fr: "À partir d’ici, les choses peuvent changer", de: "Ab hier kann sich etwas ändern", ptBR: "A partir daqui, as coisas podem mudar"),
                  subtitle: L10n.t6(ja: "眠れない夜 → 一言で、少し落ち着く", en: "A sleepless night → one line, a little calmer", es: "Una noche sin dormir → una frase y un poco de calma", fr: "Une nuit sans sommeil → une phrase, un peu de calme", de: "Eine schlaflose Nacht → ein Satz, etwas ruhiger", ptBR: "Uma noite sem dormir → uma frase, um pouco mais calmo"),
                  mascot: "canonical", source: "25 tactics #4 #20"),
            .init(kind: .signature(key: "goal"),
                  title: L10n.t6(ja: "この目標に、サインしてね", en: "Sign the goal you choose", es: "Firma el objetivo que eliges", fr: "Signe l’objectif que tu choisis", de: "Unterschreibe dein Ziel", ptBR: "Assine o objetivo que você escolher"),
                  subtitle: L10n.t6(ja: "指で書くか、名前でサインできるよ", en: "Draw with your finger, or sign with your name", es: "Dibuja con el dedo o firma con tu nombre", fr: "Dessine avec ton doigt ou signe avec ton prénom", de: "Zeichne mit dem Finger oder unterschreibe mit deinem Namen", ptBR: "Desenhe com o dedo ou assine com seu nome"),
                  mascot: "happy", source: "25 tactics #2"),
        ]

        // ペイウォール(Issue未決: 価格・無料期間。showPaywall=falseで丸ごとスキップ可能)
        if showPaywall {
            for i in 0..<1 {  // 実課金は既存の RevenueCat ペイウォール(PaywallFlowContainer)を使う。偽の4枚は使わない
                list.append(.init(kind: .paywall(index: i), title: "", subtitle: "",
                                  mascot: i == 1 ? "canonical" : (i == 2 ? "excited" : "happy"),  // モックv13.html準拠: pw2=canonical, pw3=excited
                                  source: "Finch s\(34 + i)"))
            }
        }
        return list
    }
}
