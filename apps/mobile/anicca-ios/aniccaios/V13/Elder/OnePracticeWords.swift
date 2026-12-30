enum OnePracticeWords {
    static var title: String {
        L10n.lang == "ko" ? "14일 돌아보기" : L10n.t6(
            ja: "14日間の振り返り", en: "14 days of reflection",
            es: "14 días para reflexionar", fr: "14 jours pour faire le point",
            de: "14 Tage Rückblick", ptBR: "14 dias de reflexão"
        )
    }

    static var intro: String {
        L10n.lang == "ko" ? "이 실천을 14일 동안 함께 돌아볼까요? 매일 50% 확률로 이 화면에만 한마디가 추가돼요. 기존 종과 알림 설정은 그대로예요. 24시간 뒤부터 매일 같은 질문을 드려요." : L10n.t6(
            ja: "この実践を14日間、一緒に振り返ってみませんか。毎日1/2の確率で、この画面だけにひと言を添えます。いつもの鐘や通知の設定は変わりません。24時間後から毎日、同じ質問が出ます。",
            en: "Would you like to reflect on this together for 14 days? Each day there’s a 50% chance of an extra reminder on this screen only. Your bell and notification settings stay the same. The same daily question starts after 24 hours.",
            es: "¿Te gustaría que reflexionáramos sobre esto durante 14 días? Cada día hay un 50 % de probabilidad de ver un recordatorio extra solo aquí. Los ajustes de campanas y avisos no cambian. Tras 24 horas, verás la misma pregunta cada día.",
            fr: "Veux-tu qu’on fasse le point ensemble pendant 14 jours ? Chaque jour, une chance sur deux de voir un rappel en plus, ici seulement. Les réglages des cloches et notifications restent les mêmes. Après 24 h, la même question revient chaque jour.",
            de: "Möchtest du 14 Tage lang gemeinsam darauf zurückblicken? Jeden Tag erscheint mit 50 % Wahrscheinlichkeit ein zusätzlicher Hinweis nur hier. Deine Einstellungen für Glocken und Mitteilungen bleiben gleich. Nach 24 Stunden erscheint täglich dieselbe Frage.",
            ptBR: "Vamos refletir sobre isso juntos por 14 dias? A cada dia, há 50% de chance de um lembrete extra só aqui. Os ajustes do sino e das notificações não mudam. Após 24 horas, a pergunta se repete todo dia."
        )
    }

    static var consent: String {
        L10n.lang == "ko" ? "참여와 답변은 자유예요. 기록은 이 기기에만 저장되고 전송되지 않아요. 언제든 ‘기록 삭제’를 눌러 지울 수 있어요." : L10n.t6(
            ja: "参加も回答も自由です。記録はこの端末だけに保存し、送信しません。いつでも「記録を消す」で消せます。",
            en: "Taking part and answering are optional. Records stay on this device. Nothing is sent. Tap “Delete records” anytime to erase them.",
            es: "Participar y responder es opcional. Los datos se guardan solo aquí y no se envían. Puedes tocar «Borrar datos» cuando quieras.",
            fr: "Tu es libre de participer et de répondre. Tout reste sur cet appareil, rien n’est envoyé. Tu peux choisir « Effacer mes données » à tout moment.",
            de: "Teilnahme und Antworten sind freiwillig. Alles bleibt auf diesem Gerät. Nichts wird gesendet. Mit „Daten löschen“ kannst du die Einträge jederzeit entfernen.",
            ptBR: "Participar e responder é opcional. Os registros ficam só neste aparelho. Nada é enviado. Toque em “Apagar registros” quando quiser."
        )
    }

    static var alcoholSafety: String {
        L10n.lang == "ko" ? "평소 술을 많이 마시거나 알코올 의존이 의심되면 갑자기 술을 끊는 것이 위험할 수 있어요. 먼저 의료진과 상담하세요." : L10n.t6(
            ja: "ふだんからお酒を多く飲む方や、アルコール依存の可能性がある方は、急にやめると危険なことがあります。まず医療機関にご相談ください。",
            en: "If you regularly drink heavily or may be dependent on alcohol, stopping suddenly can be dangerous. Talk to a healthcare professional first.",
            es: "Si sueles beber mucho o podrías tener dependencia del alcohol, dejarlo de golpe puede ser peligroso. Consulta antes con un profesional de la salud.",
            fr: "Si tu bois souvent beaucoup d’alcool ou si tu penses en dépendre, arrêter brusquement peut être dangereux. Parles-en d’abord à un médecin.",
            de: "Wenn du regelmäßig viel Alkohol trinkst oder abhängig sein könntest, kann plötzliches Aufhören gefährlich sein. Hol dir vorher ärztlichen Rat.",
            ptBR: "Se você costuma beber muito ou pode ter dependência de álcool, parar de repente pode ser perigoso. Converse antes com um profissional de saúde."
        )
    }

    static var notNow: String {
        L10n.lang == "ko" ? "지금은 괜찮아요" : L10n.t6(
            ja: "いまはいい", en: "Not now",
            es: "Ahora no", fr: "Pas maintenant",
            de: "Jetzt nicht", ptBR: "Agora não"
        )
    }

    static var cueSaveFailed: String {
        L10n.lang == "ko" ? "오늘의 한마디를 보여 드린 기록을 저장하지 못했어요." : L10n.t6(
            ja: "今日のひと言を表示した記録を保存できませんでした。",
            en: "We couldn’t save a record of showing today’s reminder.",
            es: "No pudimos guardar que se mostró el recordatorio de hoy.",
            fr: "Nous n’avons pas pu enregistrer l’affichage du rappel du jour.",
            de: "Wir konnten nicht speichern, dass der heutige Hinweis angezeigt wurde.",
            ptBR: "Não foi possível registrar a exibição do lembrete de hoje."
        )
    }

    static var answerSaveFailed: String {
        L10n.lang == "ko" ? "답변이 저장되었는지 확인할 수 없어요." : L10n.t6(
            ja: "回答が保存されたことを確認できませんでした。",
            en: "We couldn’t confirm that your response was saved.",
            es: "No pudimos confirmar que se guardara tu respuesta.",
            fr: "Nous n’avons pas pu confirmer que ta réponse a été enregistrée.",
            de: "Wir konnten nicht bestätigen, dass deine Antwort gespeichert wurde.",
            ptBR: "Não foi possível confirmar se sua resposta foi salva."
        )
    }

    static var unavailable: String {
        L10n.lang == "ko" ? "지금은 기록을 열 수 없어요." : L10n.t6(
            ja: "今は振り返りを開けません。",
            en: "Reflection is unavailable right now.",
            es: "Ahora no se puede abrir la reflexión.",
            fr: "Le bilan est indisponible pour le moment.",
            de: "Der Rückblick ist gerade nicht verfügbar.",
            ptBR: "Não é possível abrir a reflexão agora."
        )
    }

    static var clockChanged: String {
        L10n.lang == "ko" ? "기기의 시계가 마지막 기록보다 이전으로 돌아갔어요. 그 시각까지 질문과 한마디를 잠시 멈춰요. 저장한 기록은 그대로예요." : L10n.t6(
            ja: "端末の時計が最後の記録より前に戻っています。その時刻に追いつくまで、質問とひと言をお休みします。保存した記録はそのままです。",
            en: "Your device clock is behind your last entry. Questions and reminders will pause until it catches up. Your saved records are unchanged.",
            es: "El reloj del dispositivo marca una hora anterior al último registro. Las preguntas y los recordatorios se pausarán hasta esa hora. Tus datos siguen intactos.",
            fr: "L’horloge de ton appareil indique une heure antérieure à ta dernière entrée. Questions et rappels sont en pause jusque-là. Tes données restent intactes.",
            de: "Deine Geräteuhr zeigt eine frühere Zeit als dein letzter Eintrag. Bis zu diesem Zeitpunkt pausieren Fragen und Hinweise. Deine Einträge bleiben unverändert.",
            ptBR: "O relógio do aparelho marca um horário anterior ao último registro. As perguntas e os lembretes ficam em pausa até esse horário. Seus registros continuam intactos."
        )
    }

    static var damaged: String {
        L10n.lang == "ko" ? "기록을 읽을 수 없어요. 저장된 기록은 그대로 있어요." : L10n.t6(
            ja: "記録を読み込めません。元の記録は残っています。",
            en: "These records can’t be read. They’re still here.",
            es: "No se pueden leer los datos. Siguen guardados.",
            fr: "Les données sont illisibles, mais toujours enregistrées.",
            de: "Die Einträge sind nicht lesbar, aber noch gespeichert.",
            ptBR: "Não foi possível ler os registros. Eles continuam salvos."
        )
    }

    static var yes: String {
        L10n.lang == "ko" ? "예" : L10n.t6(
            ja: "はい", en: "Yes",
            es: "Sí", fr: "Oui",
            de: "Ja", ptBR: "Sim"
        )
    }

    static var no: String {
        L10n.lang == "ko" ? "아니요" : L10n.t6(
            ja: "いいえ", en: "No",
            es: "No", fr: "Non",
            de: "Nein", ptBR: "Não"
        )
    }

    static var skip: String {
        L10n.lang == "ko" ? "이번에는 답하지 않기" : L10n.t6(
            ja: "今回は答えない", en: "Skip this question",
            es: "Omitir esta pregunta", fr: "Passer la question",
            de: "Frage überspringen", ptBR: "Pular esta pergunta"
        )
    }

    static var pause: String {
        L10n.lang == "ko" ? "잠시 멈추기" : L10n.t6(
            ja: "休止する", en: "Pause",
            es: "Pausar", fr: "Mettre en pause",
            de: "Pausieren", ptBR: "Pausar"
        )
    }

    static var resume: String {
        L10n.lang == "ko" ? "다시 시작하기" : L10n.t6(
            ja: "再開する", en: "Resume",
            es: "Reanudar", fr: "Reprendre",
            de: "Fortsetzen", ptBR: "Retomar"
        )
    }

    static var paused: String {
        L10n.lang == "ko" ? "잠시 멈춰도 14일은 계속 흘러가요. 멈춘 동안 끝난 날은 나중에 묻지 않아요." : L10n.t6(
            ja: "休止中も14日間のカウントは進みます。休止中に終わった日のことは、後から尋ねません。",
            en: "The 14 days keep running during a pause. You won’t be asked later about days that ended while paused.",
            es: "Los 14 días siguen contando durante la pausa. No se te preguntará después por los días que terminaron en pausa.",
            fr: "Les 14 jours continuent de s’écouler. On ne te posera pas de question sur les jours terminés pendant la pause.",
            de: "Die 14 Tage laufen weiter. Für Tage, die in der Pause enden, gibt es später keine Frage.",
            ptBR: "Os 14 dias continuam contando na pausa. Não vamos perguntar depois sobre os dias que terminaram durante a pausa."
        )
    }

    static var pausePending: String {
        L10n.lang == "ko" ? "일시 정지 설정이 저장되었는지 확인할 수 없어요." : L10n.t6(
            ja: "休止の設定が保存されたことを確認できませんでした。",
            en: "We couldn’t confirm that your pause was saved.",
            es: "No se pudo confirmar que se guardara la pausa.",
            fr: "Impossible de confirmer l’enregistrement de la pause.",
            de: "Es ließ sich nicht bestätigen, dass die Pause gespeichert wurde.",
            ptBR: "Não foi possível confirmar se a pausa foi salva."
        )
    }

    static var erasePending: String {
        L10n.lang == "ko" ? "기록이 삭제되었는지 확인할 수 없어요. 기록이 남아 있을 수 있어요." : L10n.t6(
            ja: "消去を確認できませんでした。記録が残っている可能性があります。",
            en: "We couldn’t confirm deletion. Your records may still be on this device.",
            es: "No se pudo confirmar el borrado. Tus datos podrían seguir en este dispositivo.",
            fr: "Impossible de confirmer la suppression. Tes données peuvent encore se trouver sur cet appareil.",
            de: "Die Löschung ließ sich nicht bestätigen. Deine Einträge könnten noch auf diesem Gerät sein.",
            ptBR: "Não foi possível confirmar a exclusão. Seus registros ainda podem estar neste aparelho."
        )
    }

    static var stopUntilRestart: String {
        L10n.lang == "ko" ? "지금은 질문과 한마디를 멈추고 새 답변을 받지 않아요. 중단 상태를 저장하지 못하면 앱을 다시 시작할 때 재개될 수 있어요." : L10n.t6(
            ja: "今は質問とひと言を止め、新しい回答を受け付けていません。停止状態を保存できないと、アプリの再起動後に再開することがあります。",
            en: "Questions and reminders are off, and new answers are disabled. If this device can’t save that setting, they may resume when you restart the app.",
            es: "Las preguntas y los avisos están en pausa y no se aceptan respuestas nuevas. Si el dispositivo no guarda la pausa, podrían reactivarse al reiniciar la app.",
            fr: "Les questions et rappels sont suspendus et les nouvelles réponses désactivées. Si cet état ne peut pas être enregistré, tout peut reprendre au redémarrage de l’app.",
            de: "Fragen und Hinweise sind gestoppt. Neue Antworten sind gesperrt. Kann das Gerät diesen Zustand nicht speichern, kann nach einem Neustart der App alles wieder aktiv sein.",
            ptBR: "As perguntas e os lembretes estão suspensos e não aceitamos novas respostas. Se o aparelho não salvar esse estado, tudo poderá voltar a funcionar ao reiniciar o app."
        )
    }

    static var retryStop: String {
        L10n.lang == "ko" ? "다시 시도" : L10n.t6(
            ja: "もう一度試す", en: "Try again",
            es: "Volver a intentar", fr: "Réessayer",
            de: "Erneut versuchen", ptBR: "Tentar novamente"
        )
    }

    static var erase: String {
        L10n.lang == "ko" ? "기록 삭제" : L10n.t6(
            ja: "記録を消す", en: "Delete records",
            es: "Borrar datos", fr: "Effacer mes données",
            de: "Daten löschen", ptBR: "Apagar registros"
        )
    }

    static var confirmErase: String {
        L10n.lang == "ko" ? "이번 기록을 모두 지울까요? 지우면 되돌릴 수 없어요." : L10n.t6(
            ja: "この振り返りの記録をすべて消しますか？元には戻せません。",
            en: "Delete all records for this reflection? This can’t be undone.",
            es: "¿Borrar todos los datos de esta reflexión? No se puede deshacer.",
            fr: "Effacer toutes les données de ce bilan ? Ce sera définitif.",
            de: "Alle Einträge zu diesem Rückblick löschen? Das lässt sich nicht rückgängig machen.",
            ptBR: "Apagar todos os registros desta reflexão? Não dá para desfazer."
        )
    }

    static var cancel: String {
        L10n.lang == "ko" ? "취소" : L10n.t6(
            ja: "キャンセル", en: "Cancel",
            es: "Cancelar", fr: "Annuler",
            de: "Abbrechen", ptBR: "Cancelar"
        )
    }

    static var summary: String {
        L10n.lang == "ko" ? "끝난 날의 기록" : L10n.t6(
            ja: "終了した日までの記録", en: "Records for completed days",
            es: "Registro de días completos", fr: "Bilan des jours écoulés",
            de: "Abgeschlossene Tage", ptBR: "Resumo dos dias concluídos"
        )
    }

    static var withCue: String {
        L10n.lang == "ko" ? "한마디가 예정된 날" : L10n.t6(
            ja: "ひと言を出す予定の日", en: "Days with a reminder planned",
            es: "Días con aviso previsto", fr: "Jours avec rappel prévu",
            de: "Tage mit geplantem Hinweis", ptBR: "Dias com lembrete previsto"
        )
    }

    static var withoutCue: String {
        L10n.lang == "ko" ? "한마디가 예정되지 않은 날" : L10n.t6(
            ja: "ひと言の予定がない日", en: "Days with no reminder planned",
            es: "Días sin aviso previsto", fr: "Jours sans rappel prévu",
            de: "Tage ohne geplanten Hinweis", ptBR: "Dias sem lembrete previsto"
        )
    }

    static var ended: String {
        L10n.lang == "ko" ? "지난 일수" : L10n.t6(
            ja: "終了日数", en: "Days elapsed",
            es: "Días finalizados", fr: "Jours écoulés",
            de: "Tage vorbei", ptBR: "Dias encerrados"
        )
    }

    static var shown: String {
        L10n.lang == "ko" ? "한마디 표시가 기록된 날" : L10n.t6(
            ja: "ひと言の表示を記録した日数", en: "Days with a recorded reminder",
            es: "Días con aviso registrado", fr: "Jours avec rappel enregistré",
            de: "Tage mit erfasstem Hinweis", ptBR: "Dias com lembrete registrado"
        )
    }

    static var answered: String {
        L10n.lang == "ko" ? "답한 날" : L10n.t6(
            ja: "回答日数", en: "Days answered",
            es: "Días con respuesta", fr: "Jours avec réponse",
            de: "Tage mit Antwort", ptBR: "Dias com resposta"
        )
    }

    static var achieved: String {
        L10n.lang == "ko" ? "목표를 이룬 날" : L10n.t6(
            ja: "達成日数", en: "Days goal met",
            es: "Días con meta lograda", fr: "Objectif atteint",
            de: "Ziel erreicht", ptBR: "Meta atingida"
        )
    }

    static var pending: String {
        L10n.lang == "ko" ? "답변 기한이 남은 날" : L10n.t6(
            ja: "回答期限内", en: "Time left to answer",
            es: "En plazo para responder", fr: "Délai de réponse en cours",
            de: "Antwortfrist läuft", ptBR: "Dentro do prazo de resposta"
        )
    }

    static var pausedDays: String {
        L10n.lang == "ko" ? "일시 정지 중 끝난 날" : L10n.t6(
            ja: "休止中に終了した日", en: "Days ending on pause",
            es: "Días que acabaron en pausa", fr: "Jours terminés en pause",
            de: "Während einer Pause beendete Tage", ptBR: "Dias encerrados em pausa"
        )
    }

    static var missing: String {
        L10n.lang == "ko" ? "미응답" : L10n.t6(
            ja: "未回答", en: "Unanswered",
            es: "Sin respuesta", fr: "Sans réponse",
            de: "Unbeantwortet", ptBR: "Sem resposta"
        )
    }

    static var skipped: String {
        L10n.lang == "ko" ? "답변을 건너뛴 날" : L10n.t6(
            ja: "回答を辞退", en: "Skipped",
            es: "Omitidas", fr: "Questions passées",
            de: "Übersprungen", ptBR: "Puladas"
        )
    }

    static var waiting: String {
        L10n.lang == "ko" ? "다음 질문은 여기에 표시돼요." : L10n.t6(
            ja: "次の振り返りまでお待ちください。",
            en: "Your next check-in will appear here.",
            es: "Tu próxima pregunta aparecerá aquí.",
            fr: "La prochaine question apparaîtra ici.",
            de: "Die nächste Frage erscheint hier.",
            ptBR: "A próxima pergunta vai aparecer aqui."
        )
    }

    static var finished: String {
        L10n.lang == "ko" ? "14일간의 돌아보기가 끝났어요." : L10n.t6(
            ja: "14日間の振り返りが終わりました。",
            en: "Your 14 days of reflection are complete.",
            es: "Terminaron los 14 días de reflexión.",
            fr: "Tes 14 jours de bilan sont terminés.",
            de: "Deine 14 Tage sind vorbei.",
            ptBR: "Seus 14 dias de reflexão terminaram."
        )
    }

    static var caution: String {
        L10n.lang == "ko" ? "답한 날만 목표 달성 여부를 확인해요. 이 기록만으로는 한마디가 도움이 됐는지 알 수 없어요." : L10n.t6(
            ja: "未回答と辞退は達成の判定に含めません。この記録だけでは、ひと言の効果はわかりません。",
            en: "Only answers count toward your goal. These records alone can’t show whether reminders helped.",
            es: "Solo cuentan las respuestas. Estos datos no bastan para saber si los recordatorios ayudaron.",
            fr: "Seules les réponses comptent. Ce bilan ne suffit pas pour savoir si les rappels ont aidé.",
            de: "Nur Antworten zählen. Die Einträge allein zeigen nicht, ob die Hinweise geholfen haben.",
            ptBR: "Só as respostas contam. Estes registros não bastam para saber se os lembretes ajudaram."
        )
    }

    static func goal(_ value: OnePractice.Goal) -> String {
        switch value {
        case .alcohol:
            return L10n.lang == "ko" ? "술 마시지 않기" : L10n.t6(
                ja: "お酒を飲まない", en: "Avoid alcohol",
                es: "No beber alcohol", fr: "Ne pas boire d’alcool",
                de: "Keinen Alkohol trinken", ptBR: "Não beber álcool"
            )
        case .tobacco:
            return L10n.lang == "ko" ? "담배 피우지 않기" : L10n.t6(
                ja: "たばこを吸わない", en: "Avoid smoking",
                es: "No fumar", fr: "Ne pas fumer",
                de: "Nicht rauchen", ptBR: "Não fumar"
            )
        case .aware:
            return L10n.lang == "ko" ? "마음이 다른 곳으로 간 걸 스스로 알아차리기" : L10n.t6(
                ja: "気がそれたと自分で気づく", en: "Notice when my mind wanders",
                es: "Notar cuando me distraigo", fr: "Remarquer quand mon esprit s’égare",
                de: "Selbst merken, wenn ich abschweife", ptBR: "Perceber quando me distraio"
            )
        }
    }

    static func question(_ value: OnePractice.Goal) -> String {
        switch value {
        case .alcohol:
            return L10n.lang == "ko" ? "이 기간에 술을 마셨나요?" : L10n.t6(
                ja: "この間にお酒を飲みましたか？",
                en: "Did you drink any alcohol during this time?",
                es: "¿Bebiste alcohol durante este tiempo?",
                fr: "As-tu bu de l’alcool pendant cette période ?",
                de: "Hast du in dieser Zeit Alkohol getrunken?",
                ptBR: "Você bebeu álcool nesse período?"
            )
        case .tobacco:
            return L10n.lang == "ko" ? "이 기간에 담배를 한 모금이라도 피웠나요?" : L10n.t6(
                ja: "この間に、たばこをひと口でも吸いましたか？",
                en: "Did you smoke tobacco, even one puff, during this time?",
                es: "¿Fumaste tabaco en este tiempo, aunque fuera una calada?",
                fr: "As-tu fumé du tabac pendant cette période, même une bouffée ?",
                de: "Hast du in dieser Zeit Tabak geraucht, auch nur einen Zug?",
                ptBR: "Você fumou tabaco nesse período, mesmo que só uma tragada?"
            )
        case .aware:
            return L10n.lang == "ko" ? "이 기간에 마음이 다른 곳으로 간 걸 스스로 알아차린 순간이 있었나요?" : L10n.t6(
                ja: "この間に、気がそれたと自分で気づいた瞬間はありましたか？",
                en: "Did you notice on your own that your mind had wandered at any point during this time?",
                es: "¿Notaste por tu cuenta que te habías distraído en algún momento de este período?",
                fr: "As-tu remarqué par toi-même que ton esprit s’était égaré pendant cette période ?",
                de: "Hast du in dieser Zeit selbst gemerkt, dass du abgeschweift bist?",
                ptBR: "Nesse período, você percebeu por conta própria que tinha se distraído?"
            )
        }
    }

    static func cue(_ value: OnePractice.Goal) -> String {
        switch value {
        case .alcohol:
            return L10n.lang == "ko" ? "마실 것을 고를 때 오늘의 목표를 떠올려 보세요." : L10n.t6(
                ja: "飲み物を選ぶとき、今日の目標を思い出してみよう。",
                en: "When you choose a drink, remember your goal for today.",
                es: "Al elegir una bebida, recuerda tu meta de hoy.",
                fr: "En choisissant une boisson, pense à ton objectif du jour.",
                de: "Denk bei der Getränkewahl an dein heutiges Ziel.",
                ptBR: "Ao escolher uma bebida, lembre da sua meta de hoje."
            )
        case .tobacco:
            return L10n.lang == "ko" ? "담배가 생각나면 지금 어떤 기분인지 잠시 살펴보세요." : L10n.t6(
                ja: "吸いたくなったら、今の気持ちに少し目を向けてみよう。",
                en: "If you feel like smoking, take a moment to notice how you feel.",
                es: "Si te apetece fumar, observa un momento cómo te sientes.",
                fr: "Si tu as envie de fumer, prends un instant pour observer ce que tu ressens.",
                de: "Wenn du rauchen möchtest, spür kurz nach, wie es dir geht.",
                ptBR: "Se der vontade de fumar, observe por um instante como você se sente."
            )
        case .aware:
            return L10n.lang == "ko" ? "잠시 멈춰 지금 어디에 마음이 가 있는지 살펴보세요." : L10n.t6(
                ja: "ふとしたとき、今どこに気持ちが向いているか、見てみよう。",
                en: "Take a moment to notice where your attention is.",
                es: "Tómate un momento para notar dónde está tu atención.",
                fr: "Prends un instant pour voir où va ton attention.",
                de: "Nimm dir kurz Zeit, um zu merken, wo deine Aufmerksamkeit ist.",
                ptBR: "Por um instante, perceba onde está sua atenção."
            )
        }
    }
}
