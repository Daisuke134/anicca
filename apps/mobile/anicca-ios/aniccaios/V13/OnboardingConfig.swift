import Foundation

// MARK: - 言語・文言(体験練り込みで変更される前提。すべてここに変数化)
// 出所: files/design/onboarding-v13/screens.md(デザイン承認済み 2026-12-04)

enum L10n {
    static let supportedLocales: [String] = ["en", "ja", "es", "fr", "de", "pt-BR", "ko"]

    static func resolveLocale(_ identifier: String) -> String {
        let lower = identifier.trimmingCharacters(in: .whitespacesAndNewlines)
            .replacingOccurrences(of: "_", with: "-")
            .lowercased()
        if lower.hasPrefix("ja") { return "ja" }
        if lower.hasPrefix("ko") { return "ko" }
        if lower.hasPrefix("es") { return "es" }
        if lower.hasPrefix("fr") { return "fr" }
        if lower.hasPrefix("de") { return "de" }
        if lower.hasPrefix("pt") { return "pt-BR" }
        return "en"
    }

    // テスト用の上書き(起動引数 -ANICCA_LANG ja / en / es / fr / de / pt-BR / ko)。未指定なら端末優先言語に従う
    static var lang: String = {
        if let forced = UserDefaults.standard.string(forKey: "ANICCA_LANG"), !forced.isEmpty {
            return resolveLocale(forced)
        }
        let preferred = Locale.preferredLanguages.first ?? Locale.current.identifier
        return resolveLocale(preferred)
    }()

    static let koJourney: [String: String] = [
        "テーラワーダ仏教の教えをもとに話す、AI長老のアニッチャです。": "테라와다 불교의 가르침을 바탕으로 이야기하는 AI 노스님 아니짜입니다.",
        "既読・いまは見守ります": "읽음 · 지금은 지켜보는 중",
        "最新へ": "최신으로",
        "最新のメッセージへ移動": "최신 메시지로 이동",
        "声で話す": "음성으로 말하기",
        "友達に紹介": "친구에게 소개",
        "いまから行ってくる": "지금 다녀올게",
        "あとでやる": "나중에 할게",
        "ちょっとつらい": "조금 힘들어",
        "一緒にひと呼吸だけ瞑想してみたい": "같이 한 호흡만 명상해 보고 싶어",
        "後悔をどう手放せばいい？": "후회는 어떻게 내려놓으면 좋을까?",
        "キーボードを閉じる": "키보드 닫기",
        "メッセージ": "메시지",
        "送信": "보내기",
        "今日の無料メッセージ上限に達しました。下書きはこのままです。": "오늘의 무료 메시지 한도에 도달했어요. 초안은 그대로 남아 있습니다.",
        "プランを見る": "플랜 보기",
        "面談": "면담",
        "定型返信": "빠른 답장",
        "会話のメニュー": "대화 메뉴",
        "いまは返事を受け取れませんでした。": "지금은 답장을 받지 못했어요.",
        "もう一度送る": "다시 보내기",
        "いまの気分は？（任意・送信しません）": "지금 기분은? (선택 · 전송하지 않아요)",
        "少し楽": "조금 가벼워짐",
        "ここでひと息つこう。": "여기서 잠시 쉬어 가요.",
        "同じ": "같아요",
        "無理に笑わなくて大丈夫。": "억지로 웃지 않아도 괜찮아요.",
        "つらくなった": "힘들어졌어요",
        "ここで笑いはおしまい。話したいことがあれば聞くよ。": "웃음은 여기까지. 하고 싶은 이야기가 있으면 들을게.",
        "アニッチャが考え中": "아니짜가 생각 중",
        "返信を停止": "답장 멈추기",
        "返信の感想を伝える（任意）": "답장 평가하기 (선택)",
        "この返信を読んで、気持ちはどう変わりましたか？": "이 답장을 읽고 기분이 어떻게 달라졌나요?",
        "少し楽になった": "조금 가벼워졌어요",
        "送らずに閉じる": "보내지 않고 닫기",
        "回答は任意です。送信すると、研究のために今回の評価、回答時刻、仮名化した返信IDを Anicca に送ります。会話の本文は一緒に送りません。": "답변은 선택입니다. 보내면 연구를 위해 이번 평가, 답변 시각, 가명 처리한 답장 ID를 Anicca에 보냅니다. 대화 본문은 함께 보내지 않습니다.",
        "この評価を研究用に送る": "이 평가를 연구용으로 보내기",
        "とても良い": "아주 좋아요",
        "良い": "좋아요",
        "ふつう": "보통",
        "合わない": "맞지 않아요",
        "とても手放せた": "많이 내려놓았어요",
        "あまり変わらない": "별로 달라지지 않았어요",
        "逆につらくなった": "오히려 힘들어졌어요",
        "よく分かっている": "잘 알고 있어요",
        "だいたい良い": "대체로 좋아요",
        "ときどき外す": "가끔 놓쳐요",
        "話しかけすぎ": "너무 자주 말을 걸어요",
        "3問アンケート": "3문항 설문",
        "7日間使ってみて、どうでしたか？": "7일 써 보니 어떠셨어요?",
        "回答は任意です。端末だけに保存できます。": "답변은 선택입니다. 기기에만 저장할 수 있어요.",
        "1. 全体の体験はどうですか？": "1. 전반적인 경험은 어떠셨나요?",
        "2. 執着や考えすぎを手放す助けになりましたか？": "2. 집착과 지나친 생각을 내려놓는 데 도움이 되었나요?",
        "3. 黙るべきタイミングを分かっていますか？": "3. 조용히 있어야 할 때를 알고 있나요?",
        "端末だけに保存": "기기에만 저장",
        "共有を選ぶと、改善のため今回の3回答と分析用ID・端末情報をMixpanelに送ります。研究参加をオフにしても送信済みの回答は消えません。": "공유를 선택하면 개선을 위해 이번 3개 답변과 분석용 ID, 기기 정보를 Mixpanel로 보냅니다. 연구 참여를 꺼도 이미 보낸 답변은 삭제되지 않습니다.",
        "保存して今回だけ共有": "저장하고 이번만 공유",
        "回答を保存しました": "답변을 저장했어요",
        "チャットに戻る": "채팅으로 돌아가기",
        "3問だけ教えてください（15秒）": "3가지만 알려 주세요 (15초)",
        "執着を手放す助けになっているか、正直な実感を聞かせてください。": "집착을 내려놓는 데 도움이 되는지 솔직하게 들려주세요.",
        "3問に答える": "3문항에 답하기",
        "マイクと音声認識の許可が必要です。文字でも入力できます。": "마이크와 음성 인식 권한이 필요합니다. 글로도 입력할 수 있어요.",
        "端末内の音声認識が使えません。文字で入力してください。": "기기 내 음성 인식을 사용할 수 없습니다. 글로 입력해 주세요.",
        "読み上げを開始できません。": "읽어 주기를 시작할 수 없습니다.",
        "読み上げが完了しませんでした。もう一度お試しください。": "읽어 주기가 끝나지 않았습니다. 다시 시도해 주세요.",
        "気づいた +1": "알아차림 +1",
        "鐘": "종",
        "友だちに送る": "친구에게 보내기",
        "1日1分、鐘をひとつたたくだけ。": "하루 1분, 종을 한 번 울리는 것뿐.",
        "1分、坐る": "1분 앉기",
        "レベル４・ぜんぶ答えた": "레벨 4 · 모두 답했어요",
        "レベル３・あと少し": "레벨 3 · 조금 남았어요",
        "レベル２・半分まで来た": "레벨 2 · 절반 왔어요",
        "レベル１・はじめの一歩": "레벨 1 · 첫걸음",
        "これから": "앞으로",
        "まずひと息": "먼저 한숨 돌리기",
        "次に何をするか迷ったら、いま気になっていることを一つ、心の中で言葉にしてみて。ここに入力する必要はありません。": "다음에 무엇을 할지 망설여지면 지금 신경 쓰이는 것 하나를 마음속으로 말해 보세요. 여기에 입력할 필요는 없어요.",
        "アニッチャと話す": "아니짜와 이야기하기",
        "5時間未満": "5시간 미만",
        "5〜7時間": "5~7시간",
        "7〜9時間": "7~9시간",
        "9時間より多い": "9시간 이상",
        "ありがとう!教えてくれたこと、ちゃんと覚えたよ": "고마워요! 알려 준 것, 잘 기억했어요.",
        "ツインを更新したよ": "트윈을 업데이트했어요.",
        "この端末には保存したよ。サーバーへの同期に失敗したから、あとで自動で送り直すよ": "이 기기에 저장했어요. 서버 동기화에 실패해서 나중에 자동으로 다시 보낼게요.",
        "答えた質問": "답한 질문",
        "面談を閉じる": "면담 닫기",
        "ここに書いてね": "여기에 써 줘",
        "とじる": "닫기",
        "あとで": "나중에",
        "ツインを更新したよ (読み戻しは未確認)": "트윈을 업데이트했어요 (다시 읽기 미확인)",
        "面談で、わたしはもっとあなたを知れる": "면담을 하면 당신을 더 잘 알 수 있어요.",
        "5問までの短い面談。いつでも閉じられるよ。": "5문항까지의 짧은 면담. 언제든 닫을 수 있어요.",
        "面談をはじめる": "면담 시작하기",
        "アニッチャを友だちに紹介する": "친구에게 아니짜 소개하기",
        "朝が変わるきっかけを、大切な人にも": "소중한 사람에게도 아침이 달라지는 계기를",
        "紹介リンクを送る": "소개 링크 보내기",
        "未記録": "기록 없음",
        "生きものの命を奪わない": "살아 있는 것의 목숨을 빼앗지 않기",
        "与えられていないものを取らない": "주지 않은 것을 가져가지 않기",
        "性において相手を傷つけず、信頼を守る": "성적으로 상대를 해치지 않고 신뢰 지키기",
        "嘘をつかない": "거짓말하지 않기",
        "判断を曇らせる酒や薬物を避ける": "판단을 흐리는 술과 약물 피하기",
        "振り返り": "돌아보기",
        "書けるところだけで大丈夫。記録はこの端末にだけ残ります。": "쓸 수 있는 곳만 써도 괜찮아요. 기록은 이 기기에만 남습니다.",
        "実践の記録": "실천 기록",
        "できる日に、また一歩。休む日があっても大丈夫。": "할 수 있는 날에 다시 한 걸음. 쉬는 날이 있어도 괜찮아요.",
        "実践した日": "실천한 날",
        "五戒を振り返った日": "오계를 돌아본 날",
        "善行の記録（回）": "선행 기록 (회)",
        "瞑想した日": "명상한 날",
        "瞑想の合計（分）": "명상 합계 (분)",
        "瞑想の連続日数": "명상 연속 일수",
        "これまでの最長連続日数": "지금까지 최장 연속 일수",
        "直近7日間の瞑想（分）": "최근 7일 명상 (분)",
        "日付": "날짜",
        "記録した日": "기록한 날",
        "守れた": "지켰어요",
        "難しかった": "어려웠어요",
        "善行（回）": "선행 (회)",
        "瞑想（分）": "명상 (분)",
        "この日の瞑想の合計を設定": "이날의 명상 합계 설정",
        "この日の瞑想の合計を変更": "이날의 명상 합계 변경",
        "0を記録": "0 기록",
        "記録を消す": "기록 지우기",
        "https://aniccaai.com/ja#surfaces": "https://aniccaai.com/en#surfaces",
        "あなたに合う話し方をつくるために聞くよ": "당신에게 맞는 말투를 만들기 위해 물어볼게요",
        "わたしはアニッチャ。\n仏教の教えで話す、AI長老です": "나는 아니짜.\n불교의 가르침으로 이야기하는 AI 노스님이란다.",
        "悩みも、ふとした疑問も、ここで話せます。\n毎日ひとこと、あなたに合わせて届けます。": "고민도, 문득 든 질문도 여기서 이야기할 수 있어요.\n매일 한마디씩, 당신에게 맞춰 전해 드려요.",
        "名前": "이름",
        "あなたの名前は?": "이름이 무엇인가요?",
        "アニッチャがこう呼びます": "아니짜가 이렇게 불러요",
        "アニッチャから\nリマインドを受け取ろう": "아니짜에게서\n알림 받기",
        "18歳未満": "18세 미만",
        "何歳ですか?": "나이가 어떻게 되나요?",
        "あなたに合わせるために使います": "당신에게 맞추기 위해 사용해요",
        "男性": "남성",
        "女性": "여성",
        "ノンバイナリー": "논바이너리",
        "答えない": "답하지 않음",
        "性別は?": "성별은?",
        "5-7時間": "5-7시간",
        "7-9時間": "7-9시간",
        "ふだん、夜どれくらい眠る?": "평소 밤에 몇 시간 자나요?",
        "とても簡単": "아주 쉬워요",
        "ときどき簡単": "가끔 쉬워요",
        "つらい": "힘들어요",
        "布団から出るのは、どれくらい簡単?": "이불에서 나오는 게 얼마나 쉬운가요?",
        "ほとんどない": "거의 없어요",
        "ときどき": "가끔",
        "よくある": "자주 있어요",
        "ほとんどいつも": "거의 항상",
        "圧倒されると感じることは、どれくらいある?": "압도된다고 느끼는 일이 얼마나 자주 있나요?",
        "たくさんいる": "많아요",
        "数人いる": "몇 명 있어요",
        "ひとりかふたり": "한두 명",
        "ほとんどいない": "거의 없어요",
        "頼れる人は、どれくらいいる?": "의지할 수 있는 사람이 몇 명이나 되나요?",
        "満足している": "만족해요",
        "まあまあ": "그럭저럭",
        "整えたい": "정리하고 싶어요",
        "いまの毎日のリズムには、満足してる?": "지금의 일상 리듬에 만족하나요?",
        "休みの日は、どうすごすのが好き?": "쉬는 날은 어떻게 보내는 걸 좋아하나요?",
        "友だちと大勢でわいわい": "친구들과 여럿이 떠들썩하게",
        "気の合う数人でゆっくり": "마음 맞는 몇 명과 느긋하게",
        "家で静かに、ときどき人と": "집에서 조용히, 가끔 사람들과",
        "ひとりの時間がいちばん": "혼자 있는 시간이 제일 좋아요",
        "友だちが落ち込んで連絡してきたら?": "친구가 힘들다고 연락해 오면?",
        "すぐ会って、とことん聞く": "바로 만나서 끝까지 들어 준다",
        "時間を作って話を聞く": "시간을 내서 이야기를 듣는다",
        "励ましのメッセージを送る": "격려 메시지를 보낸다",
        "そっとしておく": "가만히 둔다",
        "やることがあるとき、どうする?": "해야 할 일이 있을 때는?",
        "すぐ片づける": "바로 끝낸다",
        "段取りを決めてから": "순서를 정하고 나서 한다",
        "気分が乗ったら": "기분이 오르면 한다",
        "ギリギリまで後回し": "마감 직전까지 미룬다",
        "予定が急に変わったら?": "일정이 갑자기 바뀌면?",
        "ずっと気になる": "계속 신경 쓰인다",
        "少しモヤモヤする": "조금 찝찝하다",
        "わりと切り替えられる": "비교적 빨리 전환한다",
        "まったく気にしない": "전혀 신경 쓰지 않는다",
        "新しいことや、むずかしい話は?": "새로운 것과 어려운 이야기는?",
        "大好き、もっと知りたい": "아주 좋아요, 더 알고 싶어요",
        "面白そうなら試す": "재미있어 보이면 해 봐요",
        "実用的な話のほうがいい": "실용적인 이야기가 좋아요",
        "慣れたやり方がいちばん": "익숙한 방법이 제일 좋아요",
        "たとえば: 朝、ちゃんと起きたい": "예: 아침에 제시간에 일어나고 싶어요",
        "いま、いちばん叶えたいことは?": "지금 가장 이루고 싶은 것은?",
        "空のままでもオーケー": "비워 둬도 괜찮아요",
        "アニッチャ · いま": "아니짜 · 지금",
        "今夜は、ちょっと話さない?": "오늘 밤, 잠깐 이야기할까?",
        "はじめる": "시작하기",
        "つぎへ": "다음",
        "通知をオンにする": "알림 켜기",
        "無料トライアルを開始": "무료 체험 시작하기",
        "オファー詳細を見る": "무료 혜택 자세히 보기",
        "無料オファーを見る": "무료 혜택 보기",
        "この1回限りのオファーをスキップ": "이 일회성 혜택 건너뛰기",
        "いまはスキップ": "지금은 건너뛰기",
        "もっと使いたいときに、プランを選べます": "더 쓰고 싶을 때 플랜을 고를 수 있어요",
        "アニッチャは無料で使えます": "아니짜는 무료로 쓸 수 있어요",
        "五つとも守れた": "다섯 가지 모두 지켰어요",
        "気づきに戻った（回）": "알아차림으로 돌아온 횟수 (회)",
        "今日から": "오늘부터",
        "いま、気づいていますか。": "지금, 알아차리고 있나요?",
        "足の裏、息、肩。どれか一つ感じたら、もう戻れています。": "발바닥, 숨, 어깨. 그중 하나라도 느끼면 이미 돌아온 거예요.",
        "いま、気づいた": "지금 알아차렸어요",
        "おかえりなさい。": "잘 돌아왔어요.",
        "今日を一緒に振り返りましょう。": "오늘을 함께 돌아봐요.",
        "一つずつ": "하나씩",
        "今日はここまで": "오늘은 여기까지",
        "なし": "없음",
        "記録しました": "기록했어요",
        "今日": "오늘",
        "通話にはサインインが必要です。チャットはそのまま使えます。": "통화에는 로그인이 필요합니다. 채팅은 그대로 쓸 수 있어요.",
        "アニッチャと通話": "아니짜와 통화",
        "通話の許可を確認中": "통화 권한 확인 중",
        "今は通話できません。チャットは使えます。": "지금은 통화할 수 없습니다. 채팅은 쓸 수 있어요.",
        "接続できませんでした。通信環境を確認して、もう一度お試しください。": "연결하지 못했습니다. 통신 상태를 확인하고 다시 시도해 주세요.",
        "通話の許可を確認できませんでした。": "통화 권한을 확인하지 못했습니다.",
        "通話中の音声は、会話に応答するためOpenAIにリアルタイムで送信されます。カメラは使いません。周りの人の声が入ることがあるので、事前に同意を得てください。同意はいつでも取り消せます。": "통화 중 음성은 대화에 응답하기 위해 OpenAI로 실시간 전송됩니다. 카메라는 사용하지 않습니다. 주변 사람의 목소리가 들어갈 수 있으니 미리 동의를 받아 주세요. 동의는 언제든 취소할 수 있습니다.",
        "同意して通話": "동의하고 통화",
        "通話を終了": "통화 종료",
        "通話できるか再確認": "통화 가능 여부 다시 확인",
        "許可を再確認して通話": "권한을 다시 확인하고 통화",
        "通話する": "통화하기",
        "マイクの許可を確認中": "마이크 권한 확인 중",
        "接続中": "연결 중",
        "つながりました。話してください": "연결되었습니다. 말씀하세요.",
        "通話時間の上限に達しました。もう一度かけるか、チャットを続けられます。": "통화 시간 한도에 도달했습니다. 다시 걸거나 채팅을 이어 갈 수 있어요.",
        "前の通話を終了しています。少し待ってから「通話する」を押してください。": "이전 통화를 종료하는 중입니다. 잠시 후 \"통화하기\"를 눌러 주세요.",
        "設定を開く": "설정 열기",
        "通話にはマイクの許可が必要です。端末の設定で変更できます。": "통화에는 마이크 권한이 필요합니다. 기기 설정에서 바꿀 수 있어요.",
        "二つの暮らし": "두 가지 삶",
        "今の暮らしを続けたら": "지금 생활을 계속한다면",
        "今の習慣": "지금의 습관",
        "例　朝に散歩する": "예: 아침에 산책하기",
        "別の習慣と比べる（任意）": "다른 습관과 비교하기 (선택)",
        "例　夕方に散歩する": "예: 저녁에 산책하기",
        "違う習慣を入力するか、別の習慣を空欄にしてください。": "다른 습관을 입력하거나 다른 습관 칸을 비워 주세요.",
        "こうなりたい（任意）": "이렇게 되고 싶어요 (선택)",
        "目標": "목표",
        "二つの習慣を同じ目標と一緒に別々にAIに送ります。それぞれの暮らしを想像してみましょう。": "두 습관을 같은 목표와 함께 각각 AI에 보냅니다. 각각의 삶을 상상해 봐요.",
        "上の内容をAIに送り、今の習慣が続いた場合の一例を描きます。": "위 내용을 AI에 보내 지금 습관이 이어질 때의 한 예를 그려요.",
        "各欄を2,000文字以内にしてください": "각 칸을 2,000자 이내로 써 주세요",
        "今は描けませんでした。時間をおいて、もう一度試せます。": "지금은 그리지 못했어요. 시간을 두고 다시 시도할 수 있어요.",
        "これからの暮らしを描いています": "앞으로의 삶을 그리고 있어요",
        "キャンセル": "취소",
        "30日後の暮らしを比べる": "30일 후의 삶을 비교하기",
        "30日後の暮らしを見る": "30일 후의 삶 보기",
        "AIが描いた一例です。一つだけ見ると、その方向に気持ちが傾くこともあります。別の習慣も比べられます。": "AI가 그린 한 예입니다. 하나만 보면 그 방향으로 마음이 기울 수도 있어요. 다른 습관과도 비교할 수 있어요.",
        "AIが想像した二つの暮らしです。どちらを選ぶか、今決める必要はありません。": "AI가 상상한 두 가지 삶입니다. 어느 쪽을 고를지는 지금 정하지 않아도 돼요.",
        "あなたの目標": "당신의 목표",
        "表示順を入れ替える": "표시 순서 바꾸기",
        "しっくりこなければ、習慣や目標を書き直せます。": "마음에 들지 않으면 습관이나 목표를 다시 쓸 수 있어요.",
        "入力を見直す": "입력 다시 보기",
        "別の習慣": "다른 습관",
        "7日後": "7일 후",
        "30日後": "30일 후",
        "周りの景色": "주변 풍경",
        "初めましての人にも、けっこう自分から話しかけちゃうほう?": "처음 보는 사람에게도 꽤 먼저 말을 거는 편인가요?",
        "ひとりの時間って、実はけっこう大事?": "혼자 있는 시간이 사실 꽤 중요한가요?",
        "相手の気持ち、考えすぎちゃうくらい考えるほう?": "상대의 마음을 지나치게 생각하는 편인가요?",
        "つい人のあら探しをしちゃうこと、ある?": "무심코 남의 흠을 찾게 될 때가 있나요?",
        "やるって決めたことは、最後までやりきるタイプ?": "하기로 정한 일은 끝까지 해내는 편인가요?",
        "計画より、その日の気分で動いちゃうこと多い?": "계획보다 그날 기분에 따라 움직일 때가 많나요?",
        "ちょっとのことでソワソワしちゃうこと、ある?": "사소한 일에도 안절부절할 때가 있나요?",
        "しめ切りが迫っても、案外おだやかでいられる?": "마감이 다가와도 의외로 침착할 수 있나요?",
        "新しいことって、ワクワクする?": "새로운 일에 설레나요?",
        "「慣れたやり方があるなら、変えなくてよくない?」って思うほう?": "\"익숙한 방법이 있으면 바꾸지 않아도 되지 않나?\"라고 생각하는 편인가요?",
        "平日、だいたい何時間くらい寝てる?": "평일에는 보통 몇 시간 정도 자나요?",
        "朝、布団から出るのって?": "아침에 이불에서 나오는 건 어떤가요?",
        "頭がパンパンになる感覚って、どのくらいある?": "머리가 꽉 찬다는 느낌이 얼마나 자주 있나요?",
        "つらいとき、頼れる人っている?": "힘들 때 의지할 사람이 있나요?",
        "いまの毎日のリズム、どう?": "지금의 일상 리듬은 어떤가요?",
        "いまいちばん叶えたいことって何?": "지금 가장 이루고 싶은 것은 무엇인가요?",
        "へっちゃら": "아무렇지 않아요",
        "たまにラク": "가끔 편해요",
        "けっこうツラい": "꽤 힘들어요",
        "ほぼない": "거의 없어요",
        "たまに": "가끔",
        "いつも": "항상",
        "1、2人": "한두 명",
        "あんまりいない": "별로 없어요",
        "気に入ってる": "마음에 들어요",
        "変えたい": "바꾸고 싶어요",
        "まったく違う": "전혀 아니에요",
        "あまり違う": "별로 아니에요",
        "どっちとも": "반반이에요",
        "まあそう": "그런 편이에요",
        "まさにそれ": "바로 그래요",
        "同期中...": "동기화 중...",
        "もういちど同期する": "다시 동기화하기",
        "おわり": "끝",
        "こんにちは。": "안녕하세요.",
        "メニュー": "메뉴",
        "アニッチャ": "아니짜",
        "変わらない": "그대로",
        "閉じる": "닫기",
        "五戒": "오계",
        "気づき": "알아차림",
        "善行": "선행",
        "瞑想": "명상",
        "https://www.tiktok.com/@anicca.jp": "https://www.tiktok.com/@aniccaen2",
        "https://www.instagram.com/anicca.jp.videos/": "https://www.instagram.com/anicca.en/",
        "9時間以上": "9시간 이상",
    ]

    static func t(_ ja: String, _ en: String, ko: String? = nil) -> String {
        if lang == "ko" { return ko ?? en }
        return lang == "ja" ? ja : en
    }

    static func t6(ko: String? = nil, ja: String, en: String, es: String, fr: String, de: String, ptBR: String) -> String {
        switch lang {
        case "ja": return ja
        case "ko": return ko ?? en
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
    // 価格・無料期間は StoreKit（RevenueCat の offering）から読む。コードに定数で置かない。
    static var showPaywall = true               // ソフトペイウォール(スキップ可)

    /// Big Five 1特性ぶんの場面質問。key は b5_<trait>1(正方向)と b5_<trait>2(逆転項目)に同時に値を入れる。
    private static func trait(_ t: String, title: String, opts: [String]) -> V13OnboardingStep {
        let levels: [(String, String)] = [("5", "1"), ("4", "2"), ("2", "4"), ("1", "5")]
        let options = opts.enumerated().map { i, o in
            ScenarioOption(id: "\(t)\(i)", title: o, values: ["b5_\(t)1": levels[i].0, "b5_\(t)2": levels[i].1])
        }
        return .init(kind: .scenario(key: "scn_\(t)", options: options),
                     title: title,
                     subtitle: L10n.t6(ko: "당신에게 맞는 말투를 만들기 위해 물어볼게요", ja: "あなたに合う話し方をつくるために聞くよ", en: "So I can talk the way that fits you", es: "Así puedo adaptar mi forma de hablar a ti", fr: "Ça m’aide à trouver le ton qui te convient", de: "So kann ich meinen Ton auf dich abstimmen", ptBR: "Assim posso conversar com você do jeito que você prefere"),
                     mascot: "happy", source: "Big Five scenario (own wording; BFI-44 style)")
    }

    static var mascotName: String { L10n.t6(ko: "아니짜", ja: "アニッチャ", en: "Anicca", es: "Anicca", fr: "Anicca", de: "Anicca", ptBR: "Anicca") }

    private static var welcomeStep: V13OnboardingStep {
        return .init(kind: .welcome,
            title: L10n.t6(ko: "나는 아니짜.\n불교의 가르침으로 이야기하는 AI 노스님이란다.", ja: "わたしはアニッチャ。\n仏教の教えで話す、AI長老です", en: "I'm Anicca,\nan AI elder guided by Buddhism", es: "Soy Anicca,\nun anciano de IA inspirado en el budismo", fr: "Je m’appelle Anicca,\nun ancien, une IA inspirée du bouddhisme", de: "Ich bin Anicca,\nein KI-Ältester, geleitet vom Buddhismus", ptBR: "Eu sou o Anicca,\num ancião de IA inspirado no budismo"),
            subtitle: L10n.t6(ko: "고민도, 문득 든 질문도 여기서 이야기할 수 있어요.\n매일 한마디씩, 당신에게 맞춰 전해 드려요.", ja: "悩みも、ふとした疑問も、ここで話せます。\n毎日ひとこと、あなたに合わせて届けます。", en: "Talk through a worry or ask me anything.\nI can also send you a word each day.", es: "Cuéntame lo que te preocupa o pregunta lo que quieras.\nTambién puedo enviarte unas palabras cada día.", fr: "Confie-moi un souci ou pose-moi une question.\nJe peux aussi t’envoyer un mot chaque jour.", de: "Erzähl mir, was dich beschäftigt, oder frag mich etwas.\nIch kann dir auch jeden Tag ein Wort schicken.", ptBR: "Conte o que preocupa você ou pergunte o que quiser.\nTambém posso enviar uma mensagem por dia."), mascot: "canonical",
            source: "I Am ch2 Welcome (screensdesign)")
    }

    // Ordinary entry contains just the welcome screen. Research screenshots and
    // historical intake fixtures must explicitly opt into their diagnostics.
    static var steps: [V13OnboardingStep] {
        let args = ProcessInfo.processInfo.arguments
        if args.contains("-ANICCA_DIAGNOSTIC_INTAKE") || args.contains("--screenshot-paywall") ||
            args.contains("-screenshot-paywall") {
            return diagnosticSteps
        }
        return [welcomeStep]
    }

    static var diagnosticSteps: [V13OnboardingStep] {
        var list: [V13OnboardingStep] = [
            welcomeStep,
            .init(kind: .input(key: "name",
                               placeholder: L10n.t6(ko: "이름", ja: "名前", en: "Name", es: "Nombre", fr: "Prénom", de: "Dein Name", ptBR: "Nome"), optional: false),
                  title: L10n.t6(ko: "이름이 무엇인가요?", ja: "あなたの名前は?", en: "What is your name?", es: "¿Cómo te llamas?", fr: "Comment tu t’appelles ?", de: "Wie heißt du?", ptBR: "Como você se chama?"),
                  subtitle: L10n.t6(ko: "아니짜가 이렇게 불러요", ja: "アニッチャがこう呼びます", en: "Anicca will call you this", es: "Así te llamará Anicca", fr: "C’est comme ça qu’Anicca t’appellera", de: "So wird Anicca dich nennen", ptBR: "É assim que a Anicca vai chamar você"),
                  mascot: "happy", source: "Finch s11 (Revyl Atlas)"),
            .init(kind: .notification,
                  title: L10n.t6(ko: "아니짜에게서\n알림 받기", ja: "アニッチャから\nリマインドを受け取ろう", en: "Get reminders\nfrom Anicca", es: "Recibe recordatorios\nde Anicca", fr: "Reçois des rappels\nd’Anicca", de: "Lass dich von Anicca\nerinnern", ptBR: "Receba lembretes\nda Anicca"),
                  subtitle: "", mascot: "happy", source: "Finch s16"),
        ]

        // 年齢(Issue未決: includeUnder18Option)
        var ageOptions: [ChoiceOption] = []
        if includeUnder18Option { ageOptions.append(.init(id: "u18", title: L10n.t6(ko: "18세 미만", ja: "18歳未満", en: "Under 18", es: "Menos de 18 años", fr: "Moins de 18 ans", de: "Unter 18 Jahren", ptBR: "Menos de 18 anos"))) }
        ageOptions += ["18-24", "25-34", "35-44", "45-54", "55+"].map { .init(id: $0, title: $0) }
        list.append(.init(kind: .choice(key: "age", multi: false, optional: true, options: ageOptions),
                          title: L10n.t6(ko: "나이가 어떻게 되나요?", ja: "何歳ですか?", en: "How old are you?", es: "¿Cuántos años tienes?", fr: "Quel âge as-tu ?", de: "Wie alt bist du?", ptBR: "Qual é a sua idade?"),
                          subtitle: L10n.t6(ko: "당신에게 맞추기 위해 사용해요", ja: "あなたに合わせるために使います", en: "This helps us personalize", es: "Esto nos ayuda a adaptar la experiencia a ti", fr: "Ça nous aide à personnaliser ton expérience", de: "So können wir die App auf dich abstimmen", ptBR: "Isso ajuda a personalizar sua experiência"),
                          mascot: "happy", source: "Finch s18"))

        // 性別(Issue未決: includeGenderQuestion)
        if includeGenderQuestion {
            list.append(.init(kind: .choice(key: "gender", multi: false, optional: true, options: [
                                  .init(id: "m", title: L10n.t6(ko: "남성", ja: "男性", en: "Male", es: "Hombre", fr: "Homme", de: "Männlich", ptBR: "Masculino")),
                                  .init(id: "f", title: L10n.t6(ko: "여성", ja: "女性", en: "Female", es: "Mujer", fr: "Femme", de: "Weiblich", ptBR: "Feminino")),
                                  .init(id: "nb", title: L10n.t6(ko: "논바이너리", ja: "ノンバイナリー", en: "Non-binary", es: "Persona no binaria", fr: "Non binaire", de: "Nichtbinär", ptBR: "Pessoa não binária")),
                                  .init(id: "x", title: L10n.t6(ko: "답하지 않음", ja: "答えない", en: "Prefer not to answer", es: "Prefiero no responder", fr: "Je préfère ne pas répondre", de: "Keine Angabe", ptBR: "Prefiro não responder"))]),
                              title: L10n.t6(ko: "성별은?", ja: "性別は?", en: "What's your gender?", es: "¿Cuál es tu género?", fr: "Quel est ton genre ?", de: "Welches Geschlecht hast du?", ptBR: "Qual é o seu gênero?"),
                              subtitle: "", mascot: "happy", source: "Finch s19"))
        }

        list += [
            .init(kind: .choice(key: "sleep", multi: false, optional: false, options: [
                      .init(id: "5", title: L10n.t6(ko: "5시간 미만", ja: "5時間未満", en: "Less than 5 hours", es: "Menos de 5 horas", fr: "Moins de 5 heures", de: "Weniger als 5 Stunden", ptBR: "Menos de 5 horas")),
                      .init(id: "57", title: L10n.t6(ko: "5-7시간", ja: "5-7時間", en: "5-7 hours", es: "De 5 a 7 horas", fr: "De 5 à 7 heures", de: "5 bis 7 Stunden", ptBR: "De 5 a 7 horas")),
                      .init(id: "79", title: L10n.t6(ko: "7-9시간", ja: "7-9時間", en: "7-9 hours", es: "De 7 a 9 horas", fr: "De 7 à 9 heures", de: "7 bis 9 Stunden", ptBR: "De 7 a 9 horas")),
                      .init(id: "9", title: L10n.t6(ko: "9시간 이상", ja: "9時間より多い", en: "More than 9 hours", es: "Más de 9 horas", fr: "Plus de 9 heures", de: "Mehr als 9 Stunden", ptBR: "Mais de 9 horas"))]),
                  title: L10n.t6(ko: "평소 밤에 몇 시간 자나요?", ja: "ふだん、夜どれくらい眠る?", en: "How long do you usually sleep at night?", es: "¿Cuántas horas sueles dormir por la noche?", fr: "Combien d’heures dors-tu en général par nuit ?", de: "Wie lange schläfst du normalerweise nachts?", ptBR: "Quantas horas você costuma dormir por noite?"),
                  subtitle: "", mascot: "sleepy", source: "Finch s21"),
            .init(kind: .choice(key: "morning", multi: false, optional: false, options: [
                      .init(id: "e", title: L10n.t6(ko: "아주 쉬워요", ja: "とても簡単", en: "Very easy", es: "Me resulta muy fácil", fr: "C’est très facile", de: "Sehr leicht", ptBR: "É muito fácil")),
                      .init(id: "m", title: L10n.t6(ko: "가끔 쉬워요", ja: "ときどき簡単", en: "Sometimes easy", es: "A veces me resulta fácil", fr: "Parfois, c’est facile", de: "Manchmal leicht", ptBR: "Às vezes é fácil")),
                      .init(id: "h", title: L10n.t6(ko: "힘들어요", ja: "つらい", en: "Hard struggle", es: "Me cuesta mucho", fr: "J’ai beaucoup de mal", de: "Es fällt mir sehr schwer", ptBR: "Tenho muita dificuldade"))]),
                  title: L10n.t6(ko: "이불에서 나오는 게 얼마나 쉬운가요?", ja: "布団から出るのは、どれくらい簡単?", en: "How easy is it for you to get out of bed?", es: "¿Te resulta fácil levantarte de la cama?", fr: "Est-ce facile pour toi de sortir du lit ?", de: "Wie leicht fällt es dir, aus dem Bett zu kommen?", ptBR: "É fácil para você sair da cama?"),
                  subtitle: "", mascot: "sleepy", source: "Finch s22"),
            // Finch s24-s26 「How's Life」3問(Revyl Atlas で題材を確認)。選択肢の文言は言い換え。
            .init(kind: .choice(key: "overwhelm", multi: false, optional: false, options: [
                      .init(id: "ow1", title: L10n.t6(ko: "거의 없어요", ja: "ほとんどない", en: "Almost never", es: "Casi nunca", fr: "Presque jamais", de: "Fast nie", ptBR: "Quase nunca")),
                      .init(id: "ow2", title: L10n.t6(ko: "가끔", ja: "ときどき", en: "Sometimes", es: "A veces", fr: "Parfois", de: "Manchmal", ptBR: "Às vezes")),
                      .init(id: "ow3", title: L10n.t6(ko: "자주 있어요", ja: "よくある", en: "Often", es: "A menudo", fr: "Souvent", de: "Häufig", ptBR: "Com frequência")),
                      .init(id: "ow4", title: L10n.t6(ko: "거의 항상", ja: "ほとんどいつも", en: "Almost always", es: "Casi siempre", fr: "Presque toujours", de: "Fast immer", ptBR: "Quase sempre"))]),
                  title: L10n.t6(ko: "압도된다고 느끼는 일이 얼마나 자주 있나요?", ja: "圧倒されると感じることは、どれくらいある?", en: "How often do you feel overwhelmed?", es: "¿Con qué frecuencia sientes que todo te supera?", fr: "À quelle fréquence as-tu l’impression que tout te dépasse ?", de: "Wie oft hast du das Gefühl, dass dir alles zu viel wird?", ptBR: "Com que frequência você sente que é tudo demais para você?"),
                  subtitle: "", mascot: "happy", source: "Finch s24 (Revyl Atlas)"),
            .init(kind: .choice(key: "support", multi: false, optional: false, options: [
                      .init(id: "sp1", title: L10n.t6(ko: "많아요", ja: "たくさんいる", en: "A big circle", es: "Muchas personas", fr: "Beaucoup de monde", de: "Auf viele Menschen", ptBR: "Muitas pessoas")),
                      .init(id: "sp2", title: L10n.t6(ko: "몇 명 있어요", ja: "数人いる", en: "A few people", es: "Algunas personas", fr: "Quelques personnes", de: "Auf ein paar Menschen", ptBR: "Algumas pessoas")),
                      .init(id: "sp3", title: L10n.t6(ko: "한두 명", ja: "ひとりかふたり", en: "One or two", es: "Una o dos", fr: "Une ou deux", de: "Auf ein oder zwei", ptBR: "Uma ou duas")),
                      .init(id: "sp4", title: L10n.t6(ko: "거의 없어요", ja: "ほとんどいない", en: "Hardly anyone", es: "Casi nadie", fr: "Presque personne", de: "Auf fast niemanden", ptBR: "Quase ninguém"))]),
                  title: L10n.t6(ko: "의지할 수 있는 사람이 몇 명이나 되나요?", ja: "頼れる人は、どれくらいいる?", en: "How big is your support network?", es: "¿Con cuántas personas puedes contar?", fr: "Sur combien de personnes peux-tu compter ?", de: "Auf wie viele Menschen kannst du dich verlassen?", ptBR: "Com quantas pessoas você pode contar?"),
                  subtitle: "", mascot: "happy", source: "Finch s25 (Revyl Atlas)"),
            .init(kind: .choice(key: "routine", multi: false, optional: false, options: [
                      .init(id: "rt1", title: L10n.t6(ko: "만족해요", ja: "満足している", en: "Happy with it", es: "Me gusta como está", fr: "Elle me convient", de: "Ich bin zufrieden", ptBR: "Estou feliz com ela")),
                      .init(id: "rt2", title: L10n.t6(ko: "그럭저럭", ja: "まあまあ", en: "It's okay", es: "Está bien", fr: "Ça va", de: "Ganz okay", ptBR: "Está boa")),
                      .init(id: "rt3", title: L10n.t6(ko: "정리하고 싶어요", ja: "整えたい", en: "I want to improve it", es: "Quiero mejorarla", fr: "J’aimerais l’améliorer", de: "Ich möchte etwas ändern", ptBR: "Quero melhorar"))]),
                  title: L10n.t6(ko: "지금의 일상 리듬에 만족하나요?", ja: "いまの毎日のリズムには、満足してる?", en: "How satisfied are you with your routine?", es: "¿Qué te parece tu rutina diaria actual?", fr: "Que penses-tu de ta routine actuelle ?", de: "Wie zufrieden bist du mit deinem Tagesablauf?", ptBR: "Como você se sente em relação à sua rotina atual?"),
                  subtitle: "", mascot: "happy", source: "Finch s26 (Revyl Atlas)"),
            // ツイン用の質問(自然な場面形式)。測る特性は従来と同じ。
            // Big Five は各特性2項目(正方向 x1 / 逆転 x2)。出典は Twin-2K-500 の Big Five 44項目(BFI-44, John et al., 1999)。
            // 1つの選択肢が両方の値を入れる: 高い→(5,1) / やや高い→(4,2) / やや低い→(2,4) / 低い→(1,5)。
            // リスク/損失は Twin-2K-500(CC BY 4.0)の項目と同じ金額・同じ選択の意味で、言い回しだけ変えている。
            trait("e", title: L10n.t6(ko: "쉬는 날은 어떻게 보내는 걸 좋아하나요?", ja: "休みの日は、どうすごすのが好き?", en: "How do you like to spend a free day?", es: "¿Cómo te gusta pasar un día libre?", fr: "Comment aimes-tu passer une journée libre ?", de: "Wie verbringst du am liebsten einen freien Tag?", ptBR: "Como você gosta de passar um dia de folga?"),
                  opts: [L10n.t6(ko: "친구들과 여럿이 떠들썩하게", ja: "友だちと大勢でわいわい", en: "Out with a big group of friends", es: "Salir con un grupo grande de amigos", fr: "Sortir avec une grande bande d’amis", de: "Mit vielen Freunden unterwegs sein", ptBR: "Sair com um grupo grande de amigos"),
                         L10n.t6(ko: "마음 맞는 몇 명과 느긋하게", ja: "気の合う数人でゆっくり", en: "Relaxing with a few close friends", es: "Relajarme con unos pocos amigos cercanos", fr: "Me détendre avec quelques amis proches", de: "Mit ein paar guten Freunden entspannen", ptBR: "Relaxar com alguns amigos próximos"),
                         L10n.t6(ko: "집에서 조용히, 가끔 사람들과", ja: "家で静かに、ときどき人と", en: "Quiet at home, some company now and then", es: "Estar en casa con calma y ver a alguien de vez en cuando", fr: "Rester au calme chez moi, avec un peu de compagnie de temps en temps", de: "In Ruhe zu Hause sein, ab und zu mit Besuch", ptBR: "Ficar em casa com tranquilidade e ter companhia de vez em quando"),
                         L10n.t6(ko: "혼자 있는 시간이 제일 좋아요", ja: "ひとりの時間がいちばん", en: "Time alone is best", es: "Lo que más me gusta es tener tiempo para mí", fr: "Je préfère avoir du temps pour moi", de: "Am liebsten bin ich allein", ptBR: "Prefiro ter um tempo só para mim")]),
            trait("a", title: L10n.t6(ko: "친구가 힘들다고 연락해 오면?", ja: "友だちが落ち込んで連絡してきたら?", en: "A friend reaches out feeling down. You...", es: "Alguien de tu grupo de amigos te escribe porque está triste. ¿Qué haces?", fr: "Un ami te contacte parce qu’il n’a pas le moral. Que fais-tu ?", de: "Jemand aus deinem Freundeskreis meldet sich, weil es ihm schlecht geht. Was tust du?", ptBR: "Um amigo procura você porque está pra baixo. O que você faz?"),
                  opts: [L10n.t6(ko: "바로 만나서 끝까지 들어 준다", ja: "すぐ会って、とことん聞く", en: "Meet up and listen for as long as it takes", es: "Quedo con esa persona y la escucho el tiempo que haga falta", fr: "Je vais le voir et je l’écoute aussi longtemps qu’il le faut", de: "Ich treffe die Person und höre zu, solange sie möchte", ptBR: "Vou encontrar meu amigo e escuto pelo tempo que for preciso"),
                         L10n.t6(ko: "시간을 내서 이야기를 듣는다", ja: "時間を作って話を聞く", en: "Make time to listen", es: "Busco un momento para escucharla", fr: "Je prends le temps de l’écouter", de: "Ich nehme mir Zeit zum Zuhören", ptBR: "Reservo um tempo para ouvir"),
                         L10n.t6(ko: "격려 메시지를 보낸다", ja: "励ましのメッセージを送る", en: "Send an encouraging message", es: "Le envío un mensaje de ánimo", fr: "Je lui envoie un message d’encouragement", de: "Ich schicke eine aufmunternde Nachricht", ptBR: "Mando uma mensagem de incentivo"),
                         L10n.t6(ko: "가만히 둔다", ja: "そっとしておく", en: "Give them space", es: "Le doy espacio", fr: "Je lui laisse de l’espace", de: "Ich lasse der Person Freiraum", ptBR: "Dou espaço a ele")]),
            trait("c", title: L10n.t6(ko: "해야 할 일이 있을 때는?", ja: "やることがあるとき、どうする?", en: "When you have something to do, you...", es: "Cuando tienes algo que hacer, ¿cómo te organizas?", fr: "Quand tu as quelque chose à faire, comment t’y prends-tu ?", de: "Wie gehst du vor, wenn du etwas zu erledigen hast?", ptBR: "Quando você tem algo para fazer, como costuma agir?"),
                  opts: [L10n.t6(ko: "바로 끝낸다", ja: "すぐ片づける", en: "Do it right away", es: "Lo hago enseguida", fr: "Je le fais tout de suite", de: "Ich erledige es sofort", ptBR: "Faço na hora"),
                         L10n.t6(ko: "순서를 정하고 나서 한다", ja: "段取りを決めてから", en: "Plan first, then do it", es: "Primero lo planifico y luego lo hago", fr: "Je fais un plan avant de m’y mettre", de: "Ich plane zuerst und lege dann los", ptBR: "Primeiro planejo, depois faço"),
                         L10n.t6(ko: "기분이 오르면 한다", ja: "気分が乗ったら", en: "Wait until I feel like it", es: "Espero a que me apetezca", fr: "J’attends d’en avoir envie", de: "Ich warte, bis ich Lust dazu habe", ptBR: "Espero até sentir vontade"),
                         L10n.t6(ko: "마감 직전까지 미룬다", ja: "ギリギリまで後回し", en: "Put it off until the last minute", es: "Lo dejo para el último momento", fr: "Je repousse jusqu’au dernier moment", de: "Ich schiebe es bis zur letzten Minute auf", ptBR: "Deixo para a última hora")]),
            trait("n", title: L10n.t6(ko: "일정이 갑자기 바뀌면?", ja: "予定が急に変わったら?", en: "Your plans suddenly change. You...", es: "Tus planes cambian de repente. ¿Cómo reaccionas?", fr: "Tes plans changent brusquement. Comment réagis-tu ?", de: "Deine Pläne ändern sich plötzlich. Wie reagierst du?", ptBR: "Seus planos mudam de repente. Como você reage?"),
                  opts: [L10n.t6(ko: "계속 신경 쓰인다", ja: "ずっと気になる", en: "Keep thinking about it", es: "No paro de darle vueltas", fr: "Je n’arrête pas d’y penser", de: "Ich muss ständig daran denken", ptBR: "Não paro de pensar nisso"),
                         L10n.t6(ko: "조금 찝찝하다", ja: "少しモヤモヤする", en: "Feel a bit uneasy", es: "Me inquieta un poco", fr: "Ça me perturbe un peu", de: "Das verunsichert mich ein wenig", ptBR: "Isso me incomoda um pouco"),
                         L10n.t6(ko: "비교적 빨리 전환한다", ja: "わりと切り替えられる", en: "Switch gears fairly easily", es: "Me adapto con bastante facilidad", fr: "Je m’adapte assez facilement", de: "Ich kann mich recht leicht umstellen", ptBR: "Consigo me adaptar com facilidade"),
                         L10n.t6(ko: "전혀 신경 쓰지 않는다", ja: "まったく気にしない", en: "Don't mind at all", es: "No me molesta en absoluto", fr: "Ça ne me dérange pas du tout", de: "Das macht mir gar nichts aus", ptBR: "Isso não me incomoda nem um pouco")]),
            trait("o", title: L10n.t6(ko: "새로운 것과 어려운 이야기는?", ja: "新しいことや、むずかしい話は?", en: "New things and big abstract ideas?", es: "¿Qué te parecen las novedades y las ideas abstractas?", fr: "Que penses-tu des nouveautés et des idées abstraites ?", de: "Wie findest du Neues und abstrakte Ideen?", ptBR: "O que você acha de novidades e ideias abstratas?"),
                  opts: [L10n.t6(ko: "아주 좋아요, 더 알고 싶어요", ja: "大好き、もっと知りたい", en: "Love them, I want to know more", es: "Me encantan, quiero saber más", fr: "J’adore, j’ai envie d’en savoir plus", de: "Ich liebe das und möchte mehr erfahren", ptBR: "Adoro e quero saber mais"),
                         L10n.t6(ko: "재미있어 보이면 해 봐요", ja: "面白そうなら試す", en: "I try them if they look fun", es: "Las pruebo si me parecen interesantes", fr: "J’essaie si ça me paraît intéressant", de: "Wenn es spannend klingt, probiere ich es aus", ptBR: "Experimento se parecer interessante"),
                         L10n.t6(ko: "실용적인 이야기가 좋아요", ja: "実用的な話のほうがいい", en: "I prefer practical things", es: "Prefiero las cosas prácticas", fr: "Je préfère les choses concrètes", de: "Praktische Dinge sind mir lieber", ptBR: "Prefiro coisas práticas"),
                         L10n.t6(ko: "익숙한 방법이 제일 좋아요", ja: "慣れたやり方がいちばん", en: "Familiar ways are best", es: "Prefiero lo que ya conozco", fr: "Je préfère mes habitudes", de: "Am liebsten bleibe ich beim Vertrauten", ptBR: "Prefiro o que já conheço")]),
            .init(kind: .input(key: "goal",
                               placeholder: L10n.t6(ko: "예: 아침에 제시간에 일어나고 싶어요", ja: "たとえば: 朝、ちゃんと起きたい", en: "e.g. wake up on time", es: "Por ejemplo, levantarme a tiempo", fr: "Par exemple, me lever à l’heure", de: "Zum Beispiel pünktlich aufstehen", ptBR: "Por exemplo, acordar na hora certa"),
                               optional: true),
                  title: L10n.t6(ko: "지금 가장 이루고 싶은 것은?", ja: "いま、いちばん叶えたいことは?", en: "What is your main goal right now?", es: "¿Cuál es tu objetivo principal ahora mismo?", fr: "Quel est ton objectif principal en ce moment ?", de: "Was ist gerade dein wichtigstes Ziel?", ptBR: "Qual é o seu principal objetivo agora?"),
                  subtitle: L10n.t6(ko: "비워 둬도 괜찮아요", ja: "空のままでもオーケー", en: "Optional", es: "Puedes dejarlo en blanco", fr: "Tu peux laisser ce champ vide", de: "Du kannst das Feld leer lassen", ptBR: "Pode deixar em branco"),
                  mascot: "happy", source: "I Am ch23"),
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
