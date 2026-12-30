export interface Verse {
  id: number;
  text: string;
  textJa: string;
  source: string;
  chapter: string;
  verseNumber: string;
  isPremium: boolean;
}

// Every English text is F. Max Müller's Dhammapada (1881, public domain), whole or in part; the Japanese is our own.
// Never add a saying that is not in the Dhammapada: __tests__/verses.source.test.ts checks each one.
// IDs are persisted in bookmarks and notifications. Never recycle retired IDs or renumber by position.
export const verses: Verse[] = [
  {
    id: 1,
    text: "For hatred does not cease by hatred at any time: hatred ceases by love, this is an old rule.",
    textJa: "憎しみは、憎しみによっては、決して静まらない。憎しみを手放して、はじめて静まる。これは昔からの真理である。",
    source: "Dhammapada",
    chapter: "Chapter 1 (Yamaka Vagga)",
    verseNumber: "Verse 5",
    isPremium: false,
  },
  {
    id: 2,
    text: "‘All created things perish,’ he who knows and sees this becomes passive in pain; this is the way to purity.",
    textJa: "つくられたものは、すべて移り変わる。それを智慧で見るとき、苦しみから離れていく。これが清らかになる道である。",
    source: "Dhammapada",
    chapter: "Chapter 20 (Magga Vagga)",
    verseNumber: "Verse 277",
    isPremium: false,
  },
  {
    id: 3,
    text: "Through zeal knowledge is gotten, through lack of zeal knowledge is lost.",
    textJa: "励むことから智慧は生まれ、励まなければ智慧は失われる。",
    source: "Dhammapada",
    chapter: "Chapter 20 (Magga Vagga)",
    verseNumber: "Verse 282",
    isPremium: false,
  },
  {
    id: 25,
    text: "If a man speaks or acts with a pure thought, happiness follows him, like a shadow that never leaves him.",
    textJa: "清らかな心で話し、行うなら、楽しみがその人についてくる。離れることのない影のように。",
    source: "Dhammapada",
    chapter: "Chapter 1 (Yamaka Vagga)",
    verseNumber: "Verse 2",
    isPremium: false,
  },
  {
    id: 5,
    text: "Even though a speech be a thousand, but made up of senseless words, one word of sense is better, which if a man hears, he becomes quiet.",
    textJa: "意味のない言葉を千も連ねるより、聞いて心が静まる、意味のある一つの言葉のほうがよい。",
    source: "Dhammapada",
    chapter: "Chapter 8 (Sahassa Vagga)",
    verseNumber: "Verse 100",
    isPremium: false,
  },
  {
    id: 51,
    text: "If one man conquer in battle a thousand times thousand men, and if another conquer himself, he is the greatest of conquerors.",
    textJa: "戦場で百万人に勝つよりも、ただ一人の自分に勝つ人こそ、最高の勝利者である。",
    source: "Dhammapada",
    chapter: "Chapter 8 (Sahassa Vagga)",
    verseNumber: "Verse 103",
    isPremium: false,
  },
  {
    id: 52,
    text: "Self is the lord of self, who else could be the lord? With self well subdued, a man finds a lord such as few can find.",
    textJa: "自分こそ、自分の主人である。ほかに、だれが主人になれるだろう。自分をよく整えた人は、得がたい主人を得る。",
    source: "Dhammapada",
    chapter: "Chapter 12 (Atta Vagga)",
    verseNumber: "Verse 160",
    isPremium: false,
  },
  {
    id: 24,
    text: "Let a man overcome anger by love, let him overcome evil by good; let him overcome the greedy by liberality, the liar by truth!",
    textJa: "怒りには、怒らないことで勝て。悪いことには、よいことで勝て。もの惜しみには、分け与えることで、うそには、真実で勝て。",
    source: "Dhammapada",
    chapter: "Chapter 17 (Kodha Vagga)",
    verseNumber: "Verse 223",
    isPremium: false,
  },
  {
    id: 9,
    text: "You yourself must make an effort. The Tathagatas are only preachers.",
    textJa: "努め励むのは、あなた自身である。目覚めた人たちは、道を説くだけだ。",
    source: "Dhammapada",
    chapter: "Chapter 20 (Magga Vagga)",
    verseNumber: "Verse 276",
    isPremium: false,
  },
  {
    id: 10,
    text: "There is no fire like passion, there is no shark like hatred, there is no snare like folly, there is no torrent like greed.",
    textJa: "欲にひとしい火はない。怒りにひとしい、つかんで放さないものはない。迷いにひとしい網はない。渇きにひとしい川はない。",
    source: "Dhammapada",
    chapter: "Chapter 18 (Mala Vagga)",
    verseNumber: "Verse 251",
    isPremium: false,
  },
  {
    id: 11,
    text: "As a solid rock is not shaken by the wind, wise people falter not amidst blame and praise.",
    textJa: "一つの岩のかたまりが風に揺らがないように、賢い人は、けなされても、ほめられても、動じない。",
    source: "Dhammapada",
    chapter: "Chapter 6 (Pandita Vagga)",
    verseNumber: "Verse 81",
    isPremium: true,
  },
  {
    id: 35,
    text: "Well-makers lead the water; fletchers bend the arrow; carpenters bend a log of wood; wise people fashion themselves.",
    textJa: "水路をつくる人は水を導き、矢をつくる人は矢を曲げ整え、大工は木を整え、賢い人は自分を整える。",
    source: "Dhammapada",
    chapter: "Chapter 6 (Pandita Vagga)",
    verseNumber: "Verse 80",
    isPremium: true,
  },
  {
    id: 53,
    text: "The world does not know that we must all come to an end here;—but those who know it, their quarrels cease at once.",
    textJa: "わたしたちはみな、ここで終わりを迎える。人はそれに気づかない。気づいた人の争いは、静まる。",
    source: "Dhammapada",
    chapter: "Chapter 1 (Yamaka Vagga)",
    verseNumber: "Verse 6",
    isPremium: true,
  },
  {
    id: 14,
    text: "Health is the greatest of gifts, contentedness the best riches; trust is the best of relationships, Nirvana the highest happiness.",
    textJa: "健康は最高の得もの、足るを知ることは最高の財産、信頼は最高の身うち、涅槃は最高の安らぎ。",
    source: "Dhammapada",
    chapter: "Chapter 15 (Sukha Vagga)",
    verseNumber: "Verse 204",
    isPremium: true,
  },
  {
    id: 54,
    text: "Not to commit any sin, to do good, and to purify one's mind, that is the teaching of the Awakened.",
    textJa: "悪いことをしない。よいことをする。自分の心を清める。これが、目覚めた人たちの教えである。",
    source: "Dhammapada",
    chapter: "Chapter 14 (Buddha Vagga)",
    verseNumber: "Verse 183",
    isPremium: true,
  },
  {
    id: 55,
    text: "If a man speaks or acts with an evil thought, pain follows him, as the wheel follows the foot of the ox that draws the carriage.",
    textJa: "けがれた心で話し、行うなら、苦しみがその人についてくる。車を引く牛の足あとに、車輪がついていくように。",
    source: "Dhammapada",
    chapter: "Chapter 1 (Yamaka Vagga)",
    verseNumber: "Verse 1",
    isPremium: true,
  },
  {
    id: 56,
    text: "It is good to tame the mind, which is difficult to hold in and flighty, rushing wherever it listeth; a tamed mind brings happiness.",
    textJa: "心はとらえにくく、軽々しく、好きなところへ飛んでいく。その心をおさめるのは、よいことだ。おさめた心は、安らぎをもたらす。",
    source: "Dhammapada",
    chapter: "Chapter 3 (Citta Vagga)",
    verseNumber: "Verse 35",
    isPremium: true,
  },
  {
    id: 57,
    text: "As a fletcher makes straight his arrow, a wise man makes straight his trembling and unsteady thought, which is difficult to guard, difficult to hold back.",
    textJa: "ふるえ、揺れ動き、守りにくく、おさえにくい心を、賢い人はまっすぐにする。矢をつくる人が、矢をまっすぐにするように。",
    source: "Dhammapada",
    chapter: "Chapter 3 (Citta Vagga)",
    verseNumber: "Verse 33",
    isPremium: true,
  },
  {
    id: 58,
    text: "Whatever a hater may do to a hater, or an enemy to an enemy, a wrongly-directed mind will do us greater mischief.",
    textJa: "憎む人が憎む相手に、敵が敵にすることよりも、まちがった方へ向いた心は、もっとひどいことを自分にする。",
    source: "Dhammapada",
    chapter: "Chapter 3 (Citta Vagga)",
    verseNumber: "Verse 42",
    isPremium: true,
  },
  {
    id: 59,
    text: "Not a mother, not a father will do so much, nor any other relative; a well-directed mind will do us greater service.",
    textJa: "母も父も、ほかの身うちもしてくれないほどのことを、正しく向けられた心は、自分にしてくれる。",
    source: "Dhammapada",
    chapter: "Chapter 3 (Citta Vagga)",
    verseNumber: "Verse 43",
    isPremium: true,
  },
  {
    id: 60,
    text: "Not the perversities of others, not their sins of commission or omission, but his own misdeeds and negligences should a sage take notice of.",
    textJa: "ほかの人のまちがいや、したこと、しなかったことを見るな。自分が何をして、何をしなかったかだけを見よ。",
    source: "Dhammapada",
    chapter: "Chapter 4 (Puppha Vagga)",
    verseNumber: "Verse 50",
    isPremium: true,
  },
  {
    id: 61,
    text: "By rousing himself, by earnestness, by restraint and control, the wise man may make for himself an island which no flood can overwhelm.",
    textJa: "奮い立つこと、怠らないこと、自制と節度によって、賢い人は、大水にも沈まない島をつくる。",
    source: "Dhammapada",
    chapter: "Chapter 2 (Appamada Vagga)",
    verseNumber: "Verse 25",
    isPremium: true,
  },
  {
    id: 62,
    text: "Earnestness is the path of immortality, thoughtlessness the path of death.",
    textJa: "怠らないことは、不死への道である。怠ることは、死への道である。",
    source: "Dhammapada",
    chapter: "Chapter 2 (Appamada Vagga)",
    verseNumber: "Verse 21",
    isPremium: true,
  },
  {
    id: 63,
    text: "“He abused me, he beat me, he defeated me, he robbed me,”—in those who do not harbour such thoughts hatred will cease.",
    textJa: "「あの人はわたしをののしった。打った。負かした。奪った」。そう思い続けない人の憎しみは、静まる。",
    source: "Dhammapada",
    chapter: "Chapter 1 (Yamaka Vagga)",
    verseNumber: "Verse 4",
    isPremium: true,
  },
  {
    id: 64,
    text: "“These sons belong to me, and this wealth belongs to me,” with such thoughts a fool is tormented. He himself does not belong to himself; how much less sons and wealth?",
    textJa: "「子どもはわたしのもの、財産はわたしのもの」と、愚かな人は悩む。自分さえ自分のものではないのに、どうして子や財産が自分のものだろう。",
    source: "Dhammapada",
    chapter: "Chapter 5 (Bala Vagga)",
    verseNumber: "Verse 62",
    isPremium: true,
  },
  {
    id: 65,
    text: "Wise people, after they have listened to the laws, become serene, like a deep, smooth, and still lake.",
    textJa: "深く、澄んで、波立たない湖のように、賢い人は、教えを聞いて心が澄みわたる。",
    source: "Dhammapada",
    chapter: "Chapter 6 (Pandita Vagga)",
    verseNumber: "Verse 82",
    isPremium: true,
  },
  {
    id: 22,
    text: "If a man does what is good, let him do it again; let him delight in it: happiness is the outcome of good.",
    textJa: "よいことをしたなら、それをくり返すとよい。よいことを楽しむとよい。よいことが積もると、安らぎになる。",
    source: "Dhammapada",
    chapter: "Chapter 9 (Papa Vagga)",
    verseNumber: "Verse 118",
    isPremium: true,
  },
  {
    id: 66,
    text: "Let no man think lightly of evil, saying in his heart, It will not come nigh unto me. Even by the falling of water-drops a water-pot is filled; the fool becomes full of evil, even if he gather it little by little.",
    textJa: "「わたしには来ないだろう」と、悪いことを軽く見るな。一滴ずつ落ちる水でも、水がめは満ちる。愚かな人は、少しずつ悪を積んで、満たされてしまう。",
    source: "Dhammapada",
    chapter: "Chapter 9 (Papa Vagga)",
    verseNumber: "Verse 121",
    isPremium: true,
  },
  {
    id: 23,
    text: "Let no man think lightly of good, saying in his heart, It will not come nigh unto me. Even by the falling of water-drops a water-pot is filled; the wise man becomes full of good, even if he gather it little by little.",
    textJa: "「わたしには来ないだろう」と、よいことを軽く見るな。一滴ずつ落ちる水でも、水がめは満ちる。賢い人は、少しずつよいことを積んで、満たされる。",
    source: "Dhammapada",
    chapter: "Chapter 9 (Papa Vagga)",
    verseNumber: "Verse 122",
    isPremium: true,
  },
  {
    id: 67,
    text: "All men tremble at punishment, all men love life; remember that thou art like unto them, and do not kill, nor cause slaughter.",
    textJa: "すべての生きものは暴力をおそれ、すべての生きものにとって、命はいとしい。自分に置きかえて、殺してはならない。殺させてはならない。",
    source: "Dhammapada",
    chapter: "Chapter 10 (Danda Vagga)",
    verseNumber: "Verse 130",
    isPremium: true,
  },
  {
    id: 68,
    text: "If, like a shattered metal plate, thou utter not, then thou hast reached Nirvana; contention is not known to thee.",
    textJa: "こわれた銅鑼が鳴らないように、荒い言葉を返さないなら、あなたはもう安らぎに着いている。あなたに、争いはない。",
    source: "Dhammapada",
    chapter: "Chapter 10 (Danda Vagga)",
    verseNumber: "Verse 134",
    isPremium: true,
  },
  {
    id: 69,
    text: "How is there laughter, how is there joy, as this world is always burning? Why do you not seek a light, ye who are surrounded by darkness?",
    textJa: "世界はいつも燃えているのに、何の笑いがあり、何の喜びがあるだろう。暗やみに包まれているのに、どうして灯りを求めないのか。",
    source: "Dhammapada",
    chapter: "Chapter 11 (Jara Vagga)",
    verseNumber: "Verse 146",
    isPremium: true,
  },
  {
    id: 70,
    text: "By oneself the evil is done, by oneself one suffers; by oneself evil is left undone, by oneself one is purified. Purity and impurity belong to oneself, no one can purify another.",
    textJa: "自分で悪いことをして、自分でけがれる。悪いことをしないで、自分で清まる。清いか、けがれるかは、自分しだい。人がほかの人を清めることはできない。",
    source: "Dhammapada",
    chapter: "Chapter 12 (Atta Vagga)",
    verseNumber: "Verse 165",
    isPremium: true,
  },
  {
    id: 71,
    text: "He who formerly was reckless and afterwards became sober, brightens up this world, like the moon when freed from clouds.",
    textJa: "前に怠っていても、そのあと怠らなくなった人は、この世を照らす。雲を離れた月のように。",
    source: "Dhammapada",
    chapter: "Chapter 13 (Loka Vagga)",
    verseNumber: "Verse 172",
    isPremium: true,
  },
  {
    id: 72,
    text: "He whose evil deeds are covered by good deeds, brightens up this world, like the moon when freed from clouds.",
    textJa: "してしまった悪いことを、よい行いでおおう人は、この世を照らす。雲を離れた月のように。",
    source: "Dhammapada",
    chapter: "Chapter 13 (Loka Vagga)",
    verseNumber: "Verse 173",
    isPremium: true,
  },
  {
    id: 73,
    text: "Let us live happily then, not hating those who hate us! among men who hate us let us dwell free from hatred!",
    textJa: "憎む人たちの中で、憎まずに、さあ、安らかに生きよう。憎む人たちの中で、憎むことなく暮らそう。",
    source: "Dhammapada",
    chapter: "Chapter 15 (Sukha Vagga)",
    verseNumber: "Verse 197",
    isPremium: true,
  },
  {
    id: 74,
    text: "Let us live happily then, though we call nothing our own! We shall be like the bright gods, feeding on happiness!",
    textJa: "何も自分のものとせず、さあ、安らかに生きよう。光る神々のように、喜びを食べて生きよう。",
    source: "Dhammapada",
    chapter: "Chapter 15 (Sukha Vagga)",
    verseNumber: "Verse 200",
    isPremium: true,
  },
  {
    id: 75,
    text: "Victory breeds hatred, for the conquered is unhappy. He who has given up both victory and defeat, he, the contented, is happy.",
    textJa: "勝てば、うらみが生まれる。負けた人は、苦しんで眠る。勝ち負けを捨てた人は、安らかに眠る。",
    source: "Dhammapada",
    chapter: "Chapter 15 (Sukha Vagga)",
    verseNumber: "Verse 201",
    isPremium: true,
  },
  {
    id: 76,
    text: "From lust comes grief, from lust comes fear; he who is free from lust knows neither grief nor fear.",
    textJa: "楽しみへの執着から悲しみが生まれ、執着から恐れが生まれる。執着を離れた人に、悲しみはない。どうして恐れがあるだろう。",
    source: "Dhammapada",
    chapter: "Chapter 16 (Piya Vagga)",
    verseNumber: "Verse 214",
    isPremium: true,
  },
  {
    id: 77,
    text: "From greed comes grief, from greed comes fear; he who is free from greed knows neither grief nor fear.",
    textJa: "渇くように求めることから悲しみが生まれ、恐れが生まれる。それを離れた人に、悲しみはない。どうして恐れがあるだろう。",
    source: "Dhammapada",
    chapter: "Chapter 16 (Piya Vagga)",
    verseNumber: "Verse 216",
    isPremium: true,
  },
  {
    id: 78,
    text: "He who holds back rising anger like a rolling chariot, him I call a real driver; other people are but holding the reins.",
    textJa: "走る車をおさえるように、わき上がる怒りをおさえる人。その人を、わたしは御者とよぶ。ほかの人は、ただ手綱を持っているだけだ。",
    source: "Dhammapada",
    chapter: "Chapter 17 (Kodha Vagga)",
    verseNumber: "Verse 222",
    isPremium: true,
  },
  {
    id: 79,
    text: "Speak the truth, do not yield to anger; give, if thou art asked for little; by these three steps thou wilt go near the gods.",
    textJa: "真実を話そう。怒らないでいよう。求められたら、わずかな中からでも与えよう。この三つで、人は神々のそばへ行く。",
    source: "Dhammapada",
    chapter: "Chapter 17 (Kodha Vagga)",
    verseNumber: "Verse 224",
    isPremium: true,
  },
  {
    id: 80,
    text: "They blame him who sits silent, they blame him who speaks much, they also blame him who says little; there is no one on earth who is not blamed.",
    textJa: "だまっている人も、けなされる。多く話す人も、けなされる。少しだけ話す人も、けなされる。この世に、けなされない人はいない。",
    source: "Dhammapada",
    chapter: "Chapter 17 (Kodha Vagga)",
    verseNumber: "Verse 227",
    isPremium: true,
  },
  {
    id: 81,
    text: "Let a wise man blow off the impurities of his self, as a smith blows off the impurities of silver one by one, little by little, and from time to time.",
    textJa: "賢い人は、少しずつ、その時その時に、自分のよごれを取りのぞく。銀をみがく人が、銀のさびを取りのぞくように。",
    source: "Dhammapada",
    chapter: "Chapter 18 (Mala Vagga)",
    verseNumber: "Verse 239",
    isPremium: true,
  },
  {
    id: 82,
    text: "The fault of others is easily perceived, but that of oneself is difficult to perceive.",
    textJa: "ほかの人のまちがいは見えやすく、自分のまちがいは見えにくい。",
    source: "Dhammapada",
    chapter: "Chapter 18 (Mala Vagga)",
    verseNumber: "Verse 252",
    isPremium: true,
  },
  {
    id: 83,
    text: "If by leaving a small pleasure one sees a great pleasure, let a wise man leave the small pleasure, and look to the great.",
    textJa: "小さな楽しみを手放すことで、大きな安らぎが見えるなら、賢い人は、大きな安らぎを見て、小さな楽しみを手放すとよい。",
    source: "Dhammapada",
    chapter: "Chapter 21 (Pakinnaka Vagga)",
    verseNumber: "Verse 290",
    isPremium: true,
  },
  {
    id: 84,
    text: "Be not thoughtless, watch your thoughts! Draw yourself out of the evil way, like an elephant sunk in mud.",
    textJa: "怠らないことを喜び、自分の心を守れ。苦しい所から、自分を引き上げよ。泥に沈んだ象が、自分を引き上げるように。",
    source: "Dhammapada",
    chapter: "Chapter 23 (Naga Vagga)",
    verseNumber: "Verse 327",
    isPremium: true,
  },
  {
    id: 6,
    text: "Give up what is before, give up what is behind, give up what is in the middle, when thou goest to the other shore of existence; if thy mind is altogether free, thou wilt not again enter into birth and decay.",
    textJa: "前を手放せ。後ろを手放せ。まん中も手放せ。向こう岸へ渡る者は、どこにも心をとらわれず、二度と生まれ老いることはない。",
    source: "Dhammapada",
    chapter: "Chapter 24 (Tanha Vagga)",
    verseNumber: "Verse 348",
    isPremium: true,
  },
  {
    id: 85,
    text: "Without knowledge there is no meditation, without meditation there is no knowledge: he who has knowledge and meditation is near unto Nirvana.",
    textJa: "智慧のない人に、深い瞑想はない。深い瞑想のない人に、智慧はない。瞑想と智慧がそなわった人は、涅槃のすぐそばにいる。",
    source: "Dhammapada",
    chapter: "Chapter 25 (Bhikkhu Vagga)",
    verseNumber: "Verse 372",
    isPremium: true,
  },
  {
    id: 86,
    text: "Him I call indeed a Brahmana who is tolerant with the intolerant, mild with fault-finders, and free from passion among the passionate.",
    textJa: "敵意のある人たちの中で敵意を持たず、暴力をふるう人たちの中で静まり、つかむ人たちの中で、つかまない。その人を、わたしはバラモンとよぶ。",
    source: "Dhammapada",
    chapter: "Chapter 26 (Brahmana Vagga)",
    verseNumber: "Verse 406",
    isPremium: true,
  },
];

export const stayPresentMessages = [
  "Are you present right now?",
  "Notice this moment.",
  "Where is your mind?",
  "Breathe. You are here.",
  "This too shall pass.",
  "Return to your breath.",
  "Feel your feet on the ground.",
  "What do you hear right now?",
  "Let thoughts pass like clouds.",
  "This moment is enough.",
];

export const stayPresentMessagesJa = [
  "今、ここにいますか？",
  "この瞬間に気づいてください。",
  "心はどこにありますか？",
  "息をして。あなたは今ここにいる。",
  "これもまた過ぎ去る。",
  "呼吸に戻りましょう。",
  "足が地面に触れているのを感じて。",
  "今、何が聞こえますか？",
  "思いを雲のように流して。",
  "この瞬間で十分。",
];

export const getFreeVerses = (): Verse[] => verses.filter(v => !v.isPremium);
export const getAllVerses = (): Verse[] => verses;

export const getLocalizedVerse = (verse: Verse, locale: string): string => {
  const lang = locale.toLowerCase().replace('_', '-').split('-')[0];
  if (lang === 'ja') return verse.textJa;
  return verse.text;
};

const SOURCE_JA: Record<string, string> = {
  'Dhammapada': '法句経',
  'Buddha': 'ブッダ',
  'Khaggavisana Sutta': '犀角経',
  'Majjhima Nikaya': '中部経典',
  'Metta Sutta': '慈悲経',
};

export const getLocalizedSource = (source: string, locale: string): string => {
  const lang = locale.toLowerCase().replace('_', '-').split('-')[0];
  if (lang !== 'ja') return source;
  return SOURCE_JA[source] ?? source;
};

export const getLocalizedChapter = (chapter: string, verseNumber: string, locale: string): string => {
  const lang = locale.toLowerCase().replace('_', '-').split('-')[0];
  if (lang !== 'ja') return verseNumber ? `${chapter}, ${verseNumber}` : chapter;
  // "Chapter 3 (Citta Vagga)" → "第3章（チッタ品）" style: keep chapter number, translate label
  const chapterMatch = chapter.match(/Chapter (\d+) \((.+)\)/);
  const verseMatch = verseNumber.match(/Verse (.+)/);
  const chapterNum = chapterMatch ? `第${chapterMatch[1]}章` : chapter;
  const versePart = verseMatch ? `第${verseMatch[1]}偈` : verseNumber;
  return versePart ? `${chapterNum}、${versePart}` : chapterNum;
};

export const getDailyVerse = (isPremium: boolean = false, date: Date = new Date()): Verse => {
  const availableVerses = isPremium ? verses : getFreeVerses();
  const dayOfYear = Math.floor(
    (date.getTime() - new Date(date.getFullYear(), 0, 0).getTime()) / (1000 * 60 * 60 * 24)
  );
  return availableVerses[dayOfYear % availableVerses.length];
};

export const getRandomStayPresentMessage = (): string => {
  return stayPresentMessages[Math.floor(Math.random() * stayPresentMessages.length)];
};
