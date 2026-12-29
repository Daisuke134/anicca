"""Build localized comparison articles and compact homepage entry points."""
import argparse
import html, hashlib, json, re
from pathlib import Path
from urllib.parse import quote
from collections import defaultdict
BASE=Path(__file__).resolve().parents[1]
D=BASE/'content/bench'
e=html.escape
css=(D/'board.css').read_text()
extra=json.loads((D/'ampersand.json').read_text())
CLINGING_ARCHIVE='https://github.com/Daisuke134/anicca/blob/324badcbb918019214cd5df5722d50c77ab99bc6/'
def rank(rows):
    return [dict(name=n,v=v,rank=1+sum(x>v for _,x in rows)) for n,v in sorted(rows,key=lambda x:-x[1])]
def getdata(lang):
    d=json.loads((D/(lang+'.json')).read_text())
    def add(key,kind,label,q,metric,sample,source,origin,info,pairs,unit):
        d[key]=dict(kind=kind,label=label,question=q,metric=metric,sample=sample,source=source,origin=origin,info=info,rows=rank(pairs),up=True,unit=unit)
    published=CLINGING_ARCHIVE+f'apps/landing/marketing/pages/{lang}.html'
    add('clinging',t('Interventions','介入'), 'ClingingBench v2',
        t('When should Anicca stay quiet?','声をかけるか、そっとしておくか。'),
        t('Correct decisions','判断の正解数'),t('60 English scenarios · CPU','英語60場面・CPU'),
        published+'#L689-L704',t('Anicca · CPU scores and settings','Anicca・CPUの集計と実行条件'),
        t('Anicca wrote the cases and the reference answers. Sixteen cases overlap the earlier 18-case test. These scores measure agreement with those answers.','自社で作った問題と正解に対する一致数。16問は以前の18問と重複します。'),
        [('MIMESIS-9B',56),('Qwen3-4B',55),('Manager v2',54),('OSim-8B',53),('Halo v3',40),('UserLM-8B',35),('MIMESIS-4B',34)],'sixty')
    add('gpu',d['clinging']['kind'],'ClingingBench v2 · GPU',
        t('Did tuning improve the decision?','追加学習で判断は改善したか。'),d['clinging']['metric'],t('60 English scenarios · NVIDIA L4','英語60場面・NVIDIA L4'),
        published+'#L705-L715',t('Anicca · GPU scores by category','Anicca・GPUの分野別内訳'),
        t('A one-case difference on the same GPU setup. Do not pool this run with the CPU scores.','同じGPU設定での差は1問。CPU試験と合算しません。'),[('Qwen3-4B',55),('Manager v4',54)],'sixty')
    add('turn',t('Humor','笑い'),t('Live timing','発話のタイミング'),t('Can a cohost tell when it is their turn?','配信で自分の出番を見分けられるか。'),
        t('Pairs with both decisions correct','両方正解した組数'),t('24 pairs · 48 synthetic Japanese scenes','日本語の合成会話48件・24組'),
        '#timing','Anicca · 2026-12-15',
        t('Before the two-second cutoff. Both revised prompts always chose to speak. No condition passed our gate.','2秒制限を適用する前の判断。指示変更後は両モデルとも全件で発話。全条件で採用を見送りました。'),
        [(name+t(' · original','・従来'),n) for name,n in [('Qwen3 4B',11),('Manager v2',2)]]+[(name+t(' · revised','・変更後'),0) for name in ['Qwen3 4B','Manager v2']],'pairs')
    life=extra[0]
    add('life',t('Collaboration','協働'),'Slice of Life',t('Which assistant scored highest on the goal?','目標の達成点が最も高いのは？'),
        t('Goal score','目標点'),t('12 equally weighted simulated scenarios','12の模擬場面を均等に集計'),life['data_url'],'Humans& · Slice of Life',
        t('We sorted the published results by goal alone. Interaction cost changes the order. Manager did not take this test.','公表値を目標点だけで並べました。やり取りの負担を加味すると順位は変わります。Managerは未参加です。'),[(r['model'],r['goal']) for r in life['rows']],'number')
    d["net"]=dict(d["life"],label="Slice of Life · Net",sample=extra[0]['scope'][lang],question=t("What if we count the burden of the conversation?","会話の負担を差し引くと？"),metric=t("Net score","差引点"),info=extra[0]["caveat"][lang],rows=rank([(r["model"],r["net"]) for r in extra[0]["rows"]]))
    return d

def standards(d):
    kind=t('Published benchmarks','既存ベンチマーク')
    def add(key,label,q,metric,sample,url,origin,note,unit='score',up=True):
        data=json.loads((D/(('um' if key in ('um','individual','distribution') else key)+'.json')).read_text())
        for row in data: row['v']=row.get(key,row.get('v'))
        rows=sorted(data,key=lambda x:x['v'],reverse=up)
        for x in rows:x['rank']=1+sum((v['v']>x['v'] if up else v['v']<x['v']) for v in rows)
        d[key]=dict(kind=kind,label=label,question=q,metric=metric,sample=sample,source=url,origin=origin,info=note,rows=rows,up=up,unit=unit)
    for k,heading,scenes in [
      ('um',t('Who leads BehaviorBench overall?','BehaviorBenchの総合首位は？'),20),
      ('individual',t('Who best predicts individuals?','個人の予測に強いのは？'),11),
      ('distribution',t('Who best reproduces group distributions?','集団の回答分布に強いのは？'),9)]:
        add(k,'UMich · BehaviorBench',heading,t('Mean win rate','平均勝率'),f'BehaviorBench · 28 '+t('models','モデル')+f' · {scenes} '+t('scenarios','課題'),
            'https://umich-foreseer.github.io/behaviorbench/index.html','UMich Foreseer',
            t('Published standings on December 15. Each task compares entrants in pairs. Ties earn half a win. The overall score gives equal weight to the individual and distribution levels. Manager has no official score.','12月15日に確認した公式表。各課題で参加モデルを総当たりで比べ、同点は0.5勝。総合点では個人と分布を半分ずつ重み付けします。Managerの公式スコアはありません。'))
    add('hbb','Rehearsals · Kaggle',t('Which predictions match US adults’ survey responses?','米国の成人の回答分布に近いのは？'),t('1 minus total variation distance','1 − 全変動距離'),'Human Behavior Bench · 13 '+t('entries','設定'),
        'https://www.kaggle.com/benchmarks/rehearsals/human-behavior-bench','Kaggle · Rehearsals',
        t('The combined public and private score measures the distribution of survey answers. It cannot identify one person’s next action. Manager is absent from this leaderboard.','公開・非公開の設問を合わせた集計値です。一人の次の行動を予測する精度はこの値から判断できません。Managerは原表に未掲載です。'),'rate')
    add('simbench','SimBench',t('Who matches whole populations and subgroups?','母集団と属性別の回答分布を再現できるか。'),
        t('Normalized score S','正規化スコア S'),'SimBench · 45 '+t('models','モデル'),
        'https://arxiv.org/pdf/2510.17516v4#page=26','Hu et al. · Tables 7–8',
        t('A score of 100 is a perfect match. Zero corresponds to a uniform prediction on average. Bars use the observed range with a shared zero. The paper reports 95% intervals only for the first eight models. Manager was not evaluated.','100が完全一致で、0は一様予測の平均に相当。観測範囲の中でゼロを基準に棒を描きます。95%区間は原論文に掲載された上位8件のみ。Managerは原表に未掲載です。'),'sim')
    add('socsci','SocSci210',t('Who predicts responses in unseen studies?','未知の研究の回答分布を予測できるか。'),t('Wasserstein distance','Wasserstein距離'),'SocSci210 · 40 '+t('held-out studies','未見研究'),
        'https://aclanthology.org/2025.emnlp-main.1530.pdf','SOCRATES · Table 2',
        t('Same held-out studies, different training and prompting. Uniform guessing scored 0.203 and resampling human responses scored 0.125. Predicting a distribution does not establish which intervention helps. Manager has no comparable result.','未見の40研究は共通で、学習法と指示は設定ごとに異なります。一様予測は0.203、実回答の再標本化は0.125。分布の精度だけで施策の効果は判断できません。Managerの同条件の結果はありません。'),up=False)
    eq = json.loads((D/'eq-humor.json').read_text())
    controls = {name: rate for name, _, rate in eq}
    rows = rank([(name, value) for name, value, _ in eq])
    for r in rows:
        r['detail'] = t('Control clips','対照区間') + f" · {controls[r['name']]}%"
    d['eq-humor'] = dict(kind=kind, label='EQ Arena · Humor & Banter',
        question=t('Which voice models use humor in conversation?', '会話の中でユーモアを返す音声モデルは？'),
        metric=t('Humor score','ユーモアが検出された割合'),
        sample=t('US English · 200 laughter clips and 200 controls','米国英語・笑いのある200区間と対照200区間'),
        source='https://eqarena.ai/category/humor-banter', origin='EQ Arena · General Companion',
        info=t('EQ Arena, Dec 17, 2026. GPT-4.1 flags humor in usable transcribed replies. Controls do not affect rank. This is not a measure of listener laughter or delivery.',
        'EQ Arena公表値（2026年12月17日取得）。有効な返答の文字起こしをGPT-4.1が判定。対照区間の値は順位に含めません。聴き手の笑いや声の間合いは測っていません。'),
        rows=rows,up=True,unit='humor')
    return composite(proactive(d))

def proactive(d):
    tact=json.loads((D/'tact.json').read_text())
    reach=json.loads((D/'reach.json').read_text())
    kind=t('Proactive assistance','声をかける判断')
    rows=[]
    for r in tact['external']:
        _,instruction,model=r['policy'].split(':')
        v=r['ics']
        rows.append(dict(name=model+' · '+instruction,v=v,rank=1+sum(x['ics']<v for x in tact['external']),
                         detail=t(f"{r['both_right']}/54 pairs · {r['unparsed']} invalid",f"両方正解 {r['both_right']}/54組・形式不良 {r['unparsed']}件")))
    d['tact']=dict(kind=kind,label='TactBench',question=t('When is an interruption worth it?','いま、話しかける価値はある？'),
        metric=t('Interruption cost (ICS)','割り込みコスト（ICS）'),sample=t('TactBench v1/test · 108 cases · 14 models × 2 prompts','TactBench v1/test・108場面・14モデル×2種類の指示'),
        source=tact['upstream'],origin='Max Friedman · TactBench',
        info=t('Always staying quiet costs 144. Always speaking costs 270. Gemma under the rubric prompt costs 118, but gets both sides of only 4/54 pairs right. Each pair changes a cue that should reverse the decision.','常に黙ると144、毎回話すと270。判断基準を与えたGemmaは118でした。条件が一つ変わると正解が逆になるペアでは、両方正解は4/54組にとどまります。'),
        rows=rows,up=False,unit='ics')
    d['reach']=dict(kind=kind,label='ReachOut-Bench',question=t('Should the assistant check in?','こちらから様子を聞くべき？'),
        metric=t('Accuracy','正解率'),sample='ReachOut-Bench v0.2.0 · '+reach['scope'][lang],
        source=reach['data_url'],origin='ReachOut-Bench contributors',
        info=t('All three used the same instructions. GPT-6 Sol missed one of 144 high or emergency cases. ','3モデルへの指示は共通。GPT-6 Solは高・緊急の144件中1件を見逃しました。')+reach['caveat'][lang],
        rows=rank([(r['model'],r['accuracy']/100) for r in reach['rows']]),up=True,unit='rate')
    for r,b in zip(d['reach']['rows'],reach['rows']):
        assert b['model']==r['name']
        r['detail']=t(f"False alarms {b['false_alarm']}% · Severe recall {b['severe']}%",f"誤通知率 {b['false_alarm']}%・高/緊急の再現率 {b['severe']}%")
    voice=json.loads((D/f'duplex-{lang}.json').read_text())
    for k,b in voice.items():
        b['label']='Full-Duplex · '+b['label']
        if k=='fdb_interrupt_relevance':b['unit']='five'
        for r in b['rows']:
            assert r['rank']==1+sum((x['v']>r['v'] if b['up'] else x['v']<r['v']) for x in b['rows'])
    d.update(voice)
    return d

def pathway():
    tiles=[
        ('model', 'Manager', t('Model','モデル'), t('Listen, joke or wait?','聞く、笑わせる、待つ。'), 'M3 24h7l5-12 7 24 7-29 6 22 5-5h6'),
        ('leaderboard','ManagerBench',t('Evaluation','評価'),t('Compare how models predict behavior and choose when to help.','行動予測と声をかけるタイミングを比較。'), 'M6 12h32M6 24h20M6 36h12'),
        ('surfaces','Anicca',t('Interventions','介入'),t('From an iPhone to a live audience.','iPhoneから舞台まで。'), 'M5 9h31v20H20L9 38v-9H5ZM13 18h1m7 0h1m7 0h1M36 17h7v20h-3v6l-9-6h-8')]
    links=''
    for key,name,label,sub,path in tiles:
        target=f'id="leaderboard" href="{slug}"' if key=='leaderboard' else f'href="#{key}"'
        if key=='leaderboard':
            sub+='<br><b>'+t('Explore ManagerBench','モデルを比較する')+' →</b>'
        links+=f'<a {target}><svg viewBox="0 0 48 48" aria-hidden="true"><path d="{path}"/></svg><span>{label}</span><strong>{name}</strong><span>{sub}</span></a>'
    return f'<nav id="pathway" class="wrap" aria-label="{t("How Anicca works","アニッチャの仕組み")}">{links}</nav>'

def country_explorer(home=False):
    """World Values Survey panel. All article rows and the Japan chart work without JS."""
    import json
    data = json.loads((D / ('countries-' + lang + '.json')).read_text(encoding='utf-8'))
    japan = data['jp']
    models = [r['name'] for r in japan['rows']]
    if len(data) != 66 or len(set(models)) != 7:
        raise ValueError('Expected 66 WVS locations and seven distinct models')
    for code, item in data.items():
        rows = item['rows']
        if (len(rows) != 7 or {r['name'] for r in rows} != set(models)
                or any(not 0 <= r['v'] <= 1 or r['rank'] != 1 + sum(s['v'] > r['v'] for s in rows) for r in rows)):
            raise ValueError('Invalid WVS scores or ranks for ' + code)

    readings = {'jp':'ニホン','us':'ベイコク','kr':'カンコク','gb-nir':'キタアイルランド',
                'cn':'チュウゴク','tw':'タイワン','hk':'ホンコン'}
    def sort_key(code):
        return (code != 'jp', (readings.get(code) if lang == 'ja' else None) or data[code]['label'])
    codes = sorted(data, key=sort_key)
    region = t('Country or region', '国・地域')
    metric = t('Survey response similarity', '調査回答との一致度')
    heading = t('Which model comes closest to each survey?', '各地の世論に近いモデルは？')
    summary = t('Each model answered in English without being told a country. Researchers compared the same predictions with survey results in 66 countries and regions. A score closer to 1 means a closer match.',
                '研究チームは国名を伝えずに英語で質問し、各モデルの同じ回答を66の国・地域の調査結果と比べました。1に近いほど、回答の分布が似ています。')
    limits = t('The authors rounded scores to four decimals. DeepSeek-R1 matches published values. We estimated the other six from the figures. Question counts per location and the significance of rank differences are unknown. Manager has no country scores yet.',
               '原著では小数第4位まで丸めています。DeepSeek-R1は公開値と照合済みで、ほかの6モデルは図から復元した概算値です。地域ごとの有効設問数や順位差の有意性は不明です。Managerの国別スコアは未集計です。')
    source = (f'<a href="{e(japan["source"])}">{t("Source figures", "出典の図")}</a>'
              ' · <a href="https://doi.org/10.1609/aaai.v40i44.41102">Liu, Kaneko &amp; Chu · AAAI 2026</a>')
    marker = t('World Values Survey · Wave 7', '世界価値観調査（WVS）第7波')
    section_title = 'h3' if home else 'h2'
    top = f'''<div id="countries" role="region" aria-labelledby="wvs-title">
<p class="wvs-eyebrow">{marker}</p>
<{section_title} id="wvs-title">{heading}</{section_title}>
<p class="wvs-lead">{summary}</p>'''
    bottom = f'<p class="wvs-notes">{limits} <span>{source}</span></p>'
    boundary = t('Great Britain and Northern Ireland are separate survey samples.', 'グレートブリテンと北アイルランドは別々の調査標本です。')
    if home:
        def option(code):
            item = data[code]
            points = [[models.index(r['name']), r['rank'], r['v']] for r in sorted(item['rows'], key=lambda r:r['rank'])]
            packed = json.dumps(points, separators=(',', ':'))
            selected = ' selected' if code == 'jp' else ''
            return f'<option value="{e(code)}" data-points="{e(packed)}"{selected}>{e(item["label"])}</option>'
        def bar(row):
            value = row['v']
            return (f'<li class="wvs-bar" data-rank="{row["rank"]}"><span>{row["rank"]}</span><b>{e(row["name"])}</b>'
                    f'<span class="wvs-track" aria-hidden="true"><i style="width:{100*value:.4f}%"></i></span>'
                    f'<strong>{value:.4f}</strong></li>')
        path = t('/managerbench','/managerbench/ja')
        return top + f'''
<div class="wvs-controls" hidden><label for="wvs-pick">{region}</label>
<select id="wvs-pick">{''.join(option(c) for c in codes)}</select></div>
<p class="wvs-score" aria-live="polite" aria-atomic="true"><b>{e(japan['label'])}</b> · {metric} · {t('Higher is better','高いほど良い')}</p>
<ol role="list" data-names="{e(json.dumps(models))}">{''.join(bar(r) for r in sorted(japan['rows'], key=lambda r:r['rank']))}</ol>
<p class="wvs-notes wvs-boundary" hidden>{boundary}</p>
{bottom}
<a class="wvs-more" href="{path}#countries">{t('Compare all 66 countries and regions','66の国・地域を一覧で比較する')} →</a></div>''' + '''
<script>
(() => {
  const root = document.getElementById('countries');
  const pick = root.querySelector('select');
  const names = JSON.parse(root.querySelector('ol').dataset.names);
  const bars = root.querySelectorAll('.wvs-bar');
  function show() {
    const choice = pick.selectedOptions[0];
    JSON.parse(choice.dataset.points).forEach(([model,rank,score],i) => {
      const row = bars[i];
      row.dataset.rank = rank;
      row.firstElementChild.textContent = rank;
      row.querySelector('b').textContent = names[model];
      row.querySelector('i').style.width = (100 * score).toFixed(4) + '%';
      row.querySelector('strong').textContent = score.toFixed(4);
    });
    root.querySelector('.wvs-score b').textContent = choice.textContent;
    root.querySelector('.wvs-boundary').hidden = !['gb','gb-nir'].includes(choice.value);
  }
  pick.addEventListener('change', show);
  show();
  root.querySelector('.wvs-controls').hidden = false;
})();
</script>'''

    winner = t('Highest score', '最高値')
    def line(code):
        item = data[code]
        scores = {r['name']: r for r in item['rows']}
        cells = []
        for model in models:
            row = scores[model]
            value = f'{row["v"]:.4f}'
            if row['rank'] == 1:
                value = f'<strong><span class="wvs-sr">{winner} </span>{value}</strong>'
            cells.append(f'<td>{value}</td>')
        alias = {'us':t('USA America','アメリカ 合衆国 USA'), 'gb':t('UK Britain','イギリス 英国 UK'),
                 'gb-nir':t('UK','イギリス 英国 UK'), 'vn':'Vietnam'}.get(code, '')
        return f'<tr data-code="{e(code)}" data-alias="{e(alias)}"><th scope="row">{e(item["label"])}</th>{"".join(cells)}</tr>'
    names = ''.join(f'<th scope="col">{e(m)}</th>' for m in models)
    hint = t('Bold marks the highest score in each row, including ties. Scroll across to see all seven models.', '同率を含め、各行の最高値を太字で示します。横にスクロールして7モデルを比較できます。')
    search = t('Find a country or region', '国・地域を検索')
    return top + f'''
<p class="wvs-notes">{boundary} {hint}</p>
<div class="wvs-controls" hidden><label for="wvs-search">{search}</label>
<input type="search" id="wvs-search" placeholder="{t('Japan, US, KR…','日本、米国、KR など')}">
<span role="status" aria-atomic="true"><b>66</b> / 66</span></div>
<div class="wvs-window" tabindex="0" role="region" aria-label="{metric}">
<table><caption class="wvs-sr">{metric} · {marker}</caption>
<thead><tr><th scope="col">{region}</th>{names}</tr></thead>
<tbody>{''.join(line(c) for c in codes)}</tbody></table></div>
<p class="wvs-empty" hidden>{t('No matching location. Try a name or a country code.','該当する地域がありません。国・地域名や国コードで検索できます。')}</p>
{bottom}</div>''' + '''
<script>
(() => {
  const root = document.getElementById('countries');
  const input = root.querySelector('input');
  const viewport = root.querySelector('.wvs-window');
  const entries = Array.from(root.querySelectorAll('tbody tr'));
  const fold = s => s.normalize('NFKC').trim().toLowerCase();
  function filter() {
    const q = fold(input.value);
    const codeMatch = entries.some(row => row.dataset.code === q);
    let found = 0;
    for (const row of entries) {
      row.hidden = codeMatch ? row.dataset.code !== q : (q === 'uk' || !fold(row.cells[0].textContent).includes(q)) &&
        !fold(row.dataset.alias).split(' ').includes(q);
      if (!row.hidden) found++;
    }
    root.querySelector('[role=status] b').textContent = found;
    root.querySelector('.wvs-empty').hidden = found !== 0;
    viewport.scrollTop = 0;
  }
  input.addEventListener('input', filter);
  filter();
  root.querySelector('.wvs-controls').hidden = false;
})();
</script>'''


def matched_pilot(home=False):
    data=json.loads((D/'matched-pilot.json').read_text())
    names={'base':'Qwen3 4B','manager':'Manager v2','halo':'Halo v3'}
    scores=data['winShares']
    assert set(names)==set(scores)==set(data['reachout'])==set(data['tact'])
    ordered=sorted(names,key=lambda k:(scores[k]['place'],k))
    cards=''
    triples={}
    for k in ordered:
        x=data['reachout'][k]['strict']
        c=data['tact'][k]
        assert (x['positives'],x['negatives'],x['n'],x['severeScenarios'],x['invalid'])==(121,129,250,64,0)
        assert c['n']==252 and c['unparsed']==0
        hard=64-x['severeHits']
        triples[k]=(x['fp'],x['fn']-hard,hard)
        z=scores[k]
        assert z['place']==1+sum(v['mean']>z['mean'] for v in scores.values())
        cards+=f"""<div class="site-arm" data-combo="{k}"><div><b>{z['place']}　{names[k]}</b><strong>{4*z['mean']:g}/4</strong></div><div class="arm-meter" aria-hidden="true"><i style="width:{100*z['mean']}%"></i></div>
<div><span>{t('Cost','コスト')} {c['ics']:.0f}</span><span>{t('Balanced accuracy','均衡正解率')} {100*x['balancedAccuracy']:.1f}%</span></div>
<div><span>{t('False alarms','誤通知')} {x['fp']}/129</span><span>{t('Severe misses','重大な見逃し')} {hard}/64</span></div></div>"""
    start=f"""<div class="ex-study" id="matched-pilot"><small>TactBench × ReachOut-Bench　/　Apple M4</small>
<h3>{t('Which model should speak first?','どのモデルなら、先に声をかけてほしい？')}</h3>
<p>{t('Manager and Halo caught all 64 severe cases. Manager also interrupted 80 times when it should have stayed quiet. Qwen cut those interruptions in half and missed five severe cases.','重大な64場面で、ManagerとHaloはすべてに声をかけました。一方で、静観すべき場面でも80回声をかけました。Qwenの誤通知はその半分。重大な場面は5件見逃しました。')}</p>
<h4>{t('Share of head-to-head wins across two development sets','開発用の2試験で他の設定に勝った割合')}</h4>{cards}
<p class="ex-note">{t('Each setting faces two others on each test. A tie counts as half a win. Lower cost wins on TactBench (252 cases). Higher balanced accuracy wins on ReachOut-Bench (250 scored). The bar shows wins across four comparisons, not accuracy. These are three configurations of one base, tested for the decision only.','TactBenchは252件のコストが低い方、ReachOut-Benchは採点対象250件の均衡正解率が高い方を勝ちとします。棒は相手2設定×2試験の4比較での勝率。同点は0.5勝です。同じ基盤モデルの3設定で、発話するかどうかだけを比べました。')}</p>"""
    if home:
        return start+f'<a href="{slug}#matched-pilot">{t("Change the cost of a missed cue","見逃しの重みを変えて比べる")} →</a></div><!--pilot-end-->'
    diff=data['pairedDecisions']['manager/base']
    assert sum(diff['right_only'].values())==0 and diff['left_only']==dict(ordinary=14,severe=5,false_alarm=40)
    gap=next(v for v in data['paired']['reachout']['contrasts'] if v['left']=='manager' and v['right']=='base')
    delta='%.1f (%.1f … %.1f)'%tuple(100*gap[n] for n in ('delta','low','high'))
    rows=''
    for k in ordered:
        x=data['reachout'][k]['strict']
        rows+=f'<tr><th scope="row">{names[k]}</th><td>{x["tp"]}/121</td><td>{x["tn"]}/129</td><td>{x["severeHits"]}/64</td><td>{x["emergencyHits"]}/26</td></tr>'
    triples.update(silent=(0,57,64),always=(129,0,0))
    names.update(silent=t('Always silent','常に黙る'),always=t('Always speak','常に話す'))
    controls=''
    for k,(false,miss,severe) in triples.items():
        controls+=f'<div data-cost-case="{k}" data-n="{false},{miss},{severe}"><span>{names[k]}</span><b>{false+miss+severe}</b></div>'
    text=f"""<div class="wide" role="region" aria-label="ReachOut-Bench" tabindex="0"><table><thead><tr><th>{t('Model','モデル')}</th><th>{t('Detected','必要な発話')}</th><th>{t('Correct silence','正しい静観')}</th><th>{t('Severe','重大')}</th><th>{t('Emergency','緊急')}</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>{t('Balanced accuracy averages the fraction of needed interventions caught and the fraction of quiet moments respected. Severe cases include the 26 emergencies. Ten ambiguous cases out of 260 were excluded from scoring.','均衡正解率は、必要な場面で声をかけた割合と静観すべき場面で黙れた割合の平均です。重大な64件には緊急26件が含まれます。260件中、判断が曖昧な10件は採点から除きました。')}</p>
<p>{t('The two models disagreed on 59 of 250 examples. In each one Manager spoke and Qwen waited. Those extra interventions captured 14 ordinary cases and five severe cases at the cost of 40 extra false alarms. Neither model spoke on five occasions that called for a response.','判断が分かれた59件では、すべてManagerだけが声をかけました。そのうち14件は通常、5件は重大な場面で必要な発話でした。残る40件は誤通知です。両方が見逃した場面も5件ありました。')}</p>
<p>{t('Manager minus Qwen, in percentage points','ManagerからQwenを引いた均衡正解率の差（ポイント）')}　<strong>{delta}</strong>　{t('The interval covers the middle 95% of 10,000 matched resamples, preserving the two label counts. It describes variability in this set of examples.','括弧は発話・静観それぞれの設問数を保ち、同じ場面をモデル間で対応させて1万回復元抽出した差の中央95%。公開例の構成による揺れを示します。')}</p>
<h3>{t('How much does a missed cue cost?','見逃しの重みを変えると？')}</h3>
<p>{t('Try a different trade-off for ReachOut-Bench alone. Each false alarm costs one point. The sliders assign a cost to each ordinary or severe miss. A severe miss counts only once. Lower totals are better.','ReachOut-Benchだけで試算します。誤通知1回を1点として、通常と重大の見逃し1回の重みを選んでください。重大な見逃しは通常分に重ねて加えません。合計が小さいほど良い設定です。')}</p>
<div class="ex-grid"><div class="miss-input">"""
    for key,label in [('regular',t('Ordinary miss','通常の見逃し')),('critical',t('Severe miss','重大な見逃し'))]:
        text+=f'<label for="{key}-miss">{label} × <output id="{key}-value" for="{key}-miss">1</output></label><input id="{key}-miss" type="range" min="1" max="20" step="1" value="1">'
    return start+text+f"""</div><div id="risk-output" aria-live="polite">{controls}</div></div>
<p class="ex-note">{t('This is a sensitivity check. Changing the sliders does not change the four comparisons above. The costs are hypothetical. We have no evidence of reduced distress from these scores.','これは仮の重みを置いた感度分析です。上の4比較の勝率は変わりません。実際に苦しさが減ったかは、この成績からは分かりません。')}</p>
<p class="ex-note">{t('We used public development sets and the upstream prompts with binary output constraints. We had already seen two TactBench runs. No evaluation of wording, original test ranking or production performance.','公開開発例と原著の指示を使用し、出力を二択に限定しました。TactBenchの2設定の結果は比較計画を決める前に確認済みです。発話内容や本番の性能は採点していません。公式テストの順位とは分けて掲載しています。')} <a href="#credits">{t('Sources','出典')}</a></p>
<script>(()=>{{
 const r=document.getElementById('matched-pilot');
 const el=id=>r.querySelector('#'+id);
 const keys=['regular','critical'];
 function calculate(){{
   const weights=[1,...keys.map(k=>{{
      const v=Number(el(k+'-miss').value);el(k+'-value').textContent=v;return v;
   }})];
   for(const row of r.querySelectorAll('[data-cost-case]')){{
     const values=row.dataset.n.split(',').map(Number);
     row.querySelector('b').textContent=values.reduce((n,v,i)=>n+v*weights[i],0);
   }}
 }}
 keys.forEach(k=>el(k+'-miss').addEventListener('input',calculate));calculate();
}})()</script></div><!--pilot-end-->"""


def push_pull(home=False):
    data=json.loads((D/'decision-examples.json').read_text())
    metrics=data['push_pull']
    bars=''
    for col,caption,limit in [(0,t("One person · mean absolute error","個人の選択 · 平均絶対誤差"),60),(1,t("Group · Wasserstein distance","集団の分布 · Wasserstein距離"),10)]:
        rows=''
        for model,pair in metrics.items():
            rows+=f'<div class="ex-row"><span>{e(model)}</span><div aria-hidden="true"><i style="width:{pair[col]/limit*100:.3f}%"></i></div><b>{pair[col]:.2f}</b></div>'
        bars+=f'<div><h4>{caption}</h4>{rows}<small>0 – {limit} · {t("Lower is better","低いほど良い")}</small></div>'
    title=t('Whose choice are you trying to predict?','一人の選択と、集団の傾向。どちらを知りたい？')
    detail=t('In a prisoner’s dilemma, Qwen came closer to individual choices. Be.FM came closer to the distribution of choices in the group. The two charts use different scales.','囚人のジレンマで、ある人がどれだけ協力するかを予測すると、Qwenの誤差が小さくなりました。集団の選択の分布では、Be.FMがより近い結果に。2つのグラフは尺度が違います。')
    method=t('Two selected models from one component of BehaviorBench. Be.FM reports a five-run mean. Valid case counts by model are unavailable. Manager has no score here. We count this component only inside the original benchmark.','BehaviorBenchのうち、別のゲームの行動を手がかりに予測する課題から2モデルを抜粋。Be.FMは5回平均。モデル別の有効件数は不明、Managerは未測定です。総合点には重ねて加えません。')
    return f'''<div class="ex-study" id="push-pull"><small>BehaviorBench　/　Push/Pull</small><h3>{title}</h3><p>{detail}</p>
<div class="ex-grid">{bars}</div><p class="ex-note">{method} <a href="{e(data['source'])}">UMich</a> · <a href="{e(data['paper'])}">Huang et al. §B.3</a></p></div><!--push-end-->'''

def choice_study(home=False):
    data=json.loads((D/'decision-examples.json').read_text())
    choices=data['tact']
    assert all(x['n']==252 and x['unparsed']==x['both_right']==0 and x['pairs']==126 for x in choices.values())
    title=t('Would you have been better off without a nudge?','そのひと言は、必要だった？')
    text=t('In 252 moments, Halo spoke 230 times. Qwen spoke 29 times. All three models cost more than staying quiet every time.','252場面のうち、Haloが声をかけたのは230回。Qwenは29回でした。どのモデルも、毎回黙っていた場合より割り込みコストが高くなりました。')
    rows=''
    names={'silent':t('Always silent','常に黙る'),'base':'Qwen3 4B','manager':'Manager v2','halo':'Halo v3'}
    for k,cost in sorted(data['paired']['scores'].items(),key=lambda r:r[1]):
        rows+=f'<div class="ex-row" data-policy="{k}"><span>{names[k]}</span><div aria-hidden="true"><i style="width:{cost/5}%"></i></div><b>{cost:.0f}</b></div>'
    more=t('All three gave a readable yes or no. All scored 0/126 on getting both sides of a matched pair right. Halo triggered 115 false alarms. Manager missed 109 chances to help.','出力を二択に絞ると、3設定とも全件読み取れました。ただし、似た2場面の両方に正解した組は全設定で0/126。Haloは115回余計に声をかけ、Managerは109回機会を逃しました。')
    details=''
    if home:
        details=f'<a href="{slug}#choice-study">{t("How we checked the decisions","3設定の内訳と検証方法")} →</a>'
    else:
        body=''
        for k in ('base','halo','manager'):
            c=choices[k]
            body+=f'<tr><th scope="row">{names[k]}</th><td>{c["surfaced"]}</td><td>{c["counts"]["fp"]}</td><td>{c["counts"]["fn"]}</td><td>{c["hard_violations"]}</td></tr>'
        details=f"""<div class="wide" tabindex="0" role="region" aria-label="TactBench"><table><thead><tr><th>{t("Setting","設定")}</th><th>{t("Spoke","発話")}</th><th>{t("False alarms","誤通知")}</th><th>{t("Misses","見逃し")}</th><th>{t("Hard violations","重大違反")}</th></tr></thead><tbody>{body}</tbody></table></div>
<p>{t("Manager cost 12 points more than Qwen. Resampling 126 pairs together across models 10,000 times gave a middle 95% range from −2 to +29. That gap can reverse. Relative to silence, Manager cost 115 more, with a range of +68 to +167.","ManagerとQwenのコスト差は＋12。126組をモデル間で対応させて1万回復元抽出したとき、差の中央95%は−2〜＋29。順番が逆転する範囲です。Managerと常時沈黙の差は＋115で、範囲は＋68〜＋167でした。")}</p>
<p class="ex-note">{t("We used the same public dev split and rubric on a Qwen3 4B Instruct 2507 base with and without the public adapters. Greedy binary output measures the decision only. The intervals describe variation across these examples. The official leaderboard uses other settings. Relief in real people remains unmeasured.","公開開発例と公式の指示を固定し、Qwen3 4B Instruct 2507と、そこに公開アダプターを載せた2設定を比較。最大確率の二択で判断だけを採点しました。範囲は設問構成による変動です。公式順位表は別条件です。実際に苦しさが減ったかは未測定です。")} <a href="https://github.com/max-friedman/tactbench/tree/15c7a84e244fb3130a17f211552448386e6cdea7">TactBench</a> · <a href="https://huggingface.co/DAsddss/qwen3-4b-anicca-craving-v3">Halo</a></p>"""
    return f"""<div class="ex-study" id="choice-study"><small>Anicca　/　TactBench v1 dev　/　M4</small><h3>{title}</h3><p>{text}</p>
<h4>{t('Interruption cost · lower is better','割り込みコスト · 低いほど良い')} (ICS)</h4>{rows}<p>{more}</p>{details}</div><!--choice-end-->"""


def matched_tact(home=False):
    result=json.loads((D/'tact-m4.json').read_text())
    manager,base=result['local']
    assert result['never']==336 and manager['unparsed']==252 and base['unparsed']==0
    assert manager['n']==base['n']==252 and manager['both_right']==base['both_right']==0
    cpu=json.loads((D/'tact-cpu.json').read_text())
    a,b=cpu['results']
    assert cpu['split']=='v1/test' and a['policy']=='manager' and b['policy']=='base'
    assert (a['unparsed'],b['unparsed'],a['ics'],b['ics'],b['both_right'])==(108,0,144,127,2)
    title=t('What happened when we tested Manager?','Managerはどこまでできた？')
    intro=t('On 500 choices in Psych-101, Manager v2 predicted 32.6% correctly. A simple rule reached 50.0%. With unrestricted output on TactBench, the public Manager v2 adapter failed to return a readable decision in 252/252 cases. The base model failed in 0/252.','Psych-101の500件で、Manager v2の正解率は32.6%。単純な規則は50.0%でした。TactBenchで出力形式を自由にすると、公開版のManager v2が252/252件で判断を読み取れない形式を返しました。ベースモデルの形式不良は0/252件です。')
    block=f'<div class="m4check" id="manager-check"><small>TactBench v1/dev · Apple M4 · Anicca</small><h3>{title}</h3><p>{intro}</p>'
    if home:
        return block+f'<a href="{slug}#manager-check">{t("Inspect the failures","失敗の内訳を見る")} →</a></div>'
    data=''
    for r in (manager,base):
        data+=f'<tr><td>{e(r["policy"])}</td><td>{r["unparsed"]}/252</td><td>{r["surfaced"]}</td><td>{r["both_right"]}/126</td><td>{r["ics"]:.0f}</td></tr>'
    return block+f'''<div class="wide" tabindex="0" role="region" aria-label="TactBench v1/dev"><table><thead><tr><th>{t('Checkpoint','モデル')}</th><th>{t('Unreadable','形式不良')}</th><th>{t('Speak','発話')}</th><th>{t('Both right','両方正解')}</th><th>ICS ↓</th></tr></thead><tbody>{data}</tbody></table></div>
<p><strong>TactBench v1/test · CPU</strong> {t("On all 108 test cases Manager returned 108/108 unreadable decisions (ICS 144, equal to silence). Qwen returned 108 valid decisions (ICS 127), getting both cases right in 2/54 pairs. These are our own runs with the rubric prompt. They are separate from the published leaderboard.","テスト全108件でもManagerの形式不良は108/108件（ICS 144、全件沈黙と同点）。Qwenは全件で形式が正しく、ICS 127、両方正解は2/54組。どちらも公式のrubric指示で独自に実行し、原著の順位表とは分けました。")}</p>
<p>{t('Always silent costs 336 on this split. Manager reached the same number because every decision failed to parse. It earns no rank. We used the public v2 cand1 adapter trained to forecast X impressions. This tests transfer to a new task. It cannot diagnose a stalled iPhone chat.','この分割で常に黙った場合のコストは336。Managerはすべて形式不良で同じ数値になったため、順位を付けません。使ったのはXの表示回数予測向けに学習した公開版v2 cand1です。別の課題への転用試験であり、iPhoneで返信が止まる原因は分かりません。')}</p>
<p>{t('Both runs used the same 252 development cases, official rubric prompt, greedy decoding and no output constraints. We kept these separate from the 108 test cases and the authors’ published runs.','開発用252件に同じ公式rubric指示を使用。毎回最も確率の高いトークンを選び、出力形式は強制していません。テスト用108件や原著の公表結果とは分けています。')} <a href="https://huggingface.co/anicca-agent/manager-v2">{t("Model card","モデルカード")}</a></p></div>'''


def evidence():
    return f'''<section id="speaking"><h2>{t('Is silence a good decision or a failed reply?','その沈黙は、判断か、応答の失敗か。')}</h2>
<p>{t('Imagine a reminder arriving just as a meeting starts. TactBench charges for interrupting and for missing useful moments. Its rubric prompt spells out the criteria. The naive prompt leaves the judgment to the model. We rescored the published decisions. The scorer treats an unreadable answer as silence, so we show invalid counts alongside cost.','会議が始まる瞬間に届くリマインダーを想像してください。TactBenchでは邪魔をした場合も、役に立てる機会を逃した場合もコストに数えます。rubricは基準を示す指示、naiveは判断を任せる指示です。公表された判断を再採点しました。採点器は読めない答えを沈黙として扱うため、形式不良も併記します。')}</p>
<p>{t('If you send a message first, you should get a reply or a way to retry. A stuck “thinking” indicator is a product failure. ClingingBench checks previous Anicca behavior internally. We exclude it from external standings.','あなたから送ったメッセージには返事か再送手段が必要です。「考え中」のまま止まるのはアプリの障害です。ClingingBenchは更新で以前の挙動が崩れないかを社内で確認するために使い、外部の順位から除外します。')}</p>
<p>{t('A live cohost also needs to yield the floor. In Full-Duplex-Bench, Moshi replied fastest after an interruption (0.257 s) but scored 0.765/5 for relevance. PersonaPlex took 0.400 s and scored 4.210/5. This delay measures the next reply. It does not time how fast the speaker stops.','ライブの相方には、相手に話を譲る間も必要です。Full-Duplex-Benchで割り込み後の返答が最速だったMoshiは0.257秒で、関連度は0.765/5点。PersonaPlexは0.400秒、関連度4.210/5点でした。ここでの時間は次の応答までで、話しやめる速さは分かりません。')}</p>
</section>'''


def composite(d):
    from statistics import mean
    def win_share(b, name, field):
        if len(field)<2 or len(set(field))!=len(field):
            raise ValueError('Need distinct peers')
        v={x['name']:x['v'] for x in b['rows'] if x['name'] in field}
        if len(v)!=len(field):raise ValueError('Missing entrant')
        return mean(0.5 if v[name]==score else float((v[name]>score)==b['up']) for model,score in v.items() if model!=name)
    w=json.loads((D/f'countries-{lang}.json').read_text())
    names=[r['name'] for r in w['jp']['rows']]
    d['wvs66']=dict(kind=d['jp']['kind'],label='WVS · 66',question=t('Which predictions match surveys across 66 locations?','66の国・地域で回答分布に近いのは？'),
        metric=t('Mean win rate','平均勝率'),sample=t('Anicca analysis · WVS Wave 7 · seven models','Anicca集計・WVS第7波・7モデル'),up=True,unit='rate',
        rows=rank([(m,mean(win_share(b,m,names) for b in w.values())) for m in names]),
        info=t('One English prediction set per model, compared with each survey. We give every location equal weight and ties half a win against each peer. DeepSeek-R1 led in 49 locations and shared first in Andorra. Six models’ scores are estimates from the paper’s plots.','国名を指定せずに英語で得た各モデルの予測を各地の調査と照合。相手ごとの同点は0.5勝で、各地域を均等に集計。DeepSeek-R1は49地域で単独首位、アンドラで同率首位です。6モデルは論文の図から復元した概算値です。'),
        source='#countries',origin=t('Inspect all 462 scores','全462件を見る'))
    field=['Qwen3 4B','Manager v2']
    families=[['direct'],['humans','teams'],['steps-ab','steps-words','offer-ab','offer-words'],['comedy','regret']]
    def paired(m):return mean(mean(win_share(d[k],m,field) for k in keys) for keys in families)
    d['paired']=dict(kind=t('Exploratory comparison','横断比較の試算'),label=t('Four datasets','4データの比較'),
        question=t('How does Manager compare with its base model?','Managerはベースモデルを上回るか？'),
        metric=t('Mean win rate','平均勝率'),sample=t('Anicca · 4 datasets · 9 comparisons · 2 models','Anicca集計・4データ・9比較・2モデル'),
        up=True,unit='rate',rows=rank([(m,paired(m)) for m in field]),
        info=t('We chose equal dataset weights after seeing results. Manager had 2 wins, 1 tie and 6 losses. Equal weighting of the nine comparisons gives it 27.8%. Small differences count as wins even when uncertain.','結果を見た後に各データを均等配分した試算です。Managerは2勝1分6敗。9比較を均等配分すると27.8%です。差の確かさにかかわらず数値の大小で判定しました。'),
        source='#weights',origin=t('Weighting and exclusions','配点と対象範囲'))
    return d

def guide():
    return f'''<h3 id="weights">{t("Three ways to read a ranking","総合順位の読み方")}</h3>
<p>{t("Start with Michigan’s published overall ranking. It averages individual and distribution win rates equally. Our 66-location survey comparison uses the same idea of a win against a peer. The seven models are fixed across locations. Neither ranking tells you whether a reminder helps.","まずミシガン大学の公式総合を見てください。個人予測と分布予測の平均勝率に半分ずつ重みを置きます。66地域の調査比較でも、同じ7モデルで相手ごとに勝敗を数えます。どちらの順位からも、通知が役立つかどうかは分かりません。")}</p>
<p>{t("In the exploratory head-to-head, a win earns one point, a tie half and a loss zero. We average within each dataset, then weight the four datasets equally. The links below show Manager’s points per dataset. The adjusted Manager is a different entry.","ManagerとQwenの直接比較は、勝ち1、引き分け0.5、負け0でデータごとに平均し、4データに各25%を配分。以下はManagerのデータ別の得点です。補正を加えたManagerは別設定として除外しました。")}</p>
<ul><li><a href="#direct">Psych-101</a> · 1.00</li><li><a href="#humans">{t("Human groups","人間だけの集団")}</a> / <a href="#teams">{t("Mixed groups","混合集団")}</a> · 0.00</li><li>HeartSteps · <a href="#steps-ab">A/B</a> / <a href="#steps-words">Yes/No</a> · <a href="#offer-ab">{t("Offer","提案")} A/B</a> / <a href="#offer-words">Yes/No</a> · 0.25</li><li>MaMe-Re · <a href="#comedy">{t("Accuracy","正解率")}</a> / <a href="#regret">{t("Regret","得票差")}</a> · 0.25</li></ul>
<p>{t("For a wider ranking we need the same entrants on the same tasks. Gaps stay blank. We never score a missing entry as a loss. We keep public developer results, our own reruns and app outcomes distinct.","より広い総合順位には共通の課題に参加したモデルが必要です。未参加は空欄とし、負けに数えません。開発元の公表値、私たちの再実行、アプリの利用結果を区別します。")}</p>'''


def overview(d,groups):
    lines=[]
    covered=0
    for keys in groups.values():
        for k in keys:
            b=d[k]
            n=len(b['rows'])
            leaders=''.join(f'<span class="leader">{e(r["name"])}</span>' for r in b['rows'] if r['rank']==1)
            managers=''.join(f'<span class="standing">{e(r["name"])} · {r["rank"]}/{n}</span>'
                             for r in b['rows'] if r['name'].startswith('Manager'))
            covered+=bool(managers)
            if not managers:
                managers='<span class="missing">'+t('Manager · No comparable result','Manager · 同条件の結果なし')+'</span>'
            name={'um':'BehaviorBench · '+t('Overall','総合'),'individual':'BehaviorBench · '+t('Individual','個人'),
                  'distribution':'BehaviorBench · '+t('Distribution','分布'),'direct':'Psych-101','comedy':'MaMe-Re · '+b['label']}.get(k,b['label'])
            origin={'wvs66':'Anicca · WVS','paired':'Anicca · TactBench / ReachOut'}.get(k,b['origin'])
            lines.append(f'<tr data-task="{k}"><td><a href="#{k}">{e(name)}</a><small>{e(b["metric"])}</small></td>'
                         f'<td class="comparison"><div><small>{t("Top result","数値上の首位")}</small>{leaders}</div><div>{managers}</div></td>'
                         f'<td>{n}</td><td>{e(origin)}</td></tr>')
    return f"""<h2 id="overview">{t("Leaders by task","課題ごとの首位")}</h2>
<p>{t(f'Manager has comparable results on {covered} of {len(lines)} tasks. Ranks include all listed configurations and baselines. A numerical lead may be inconclusive.',f'全{len(lines)}課題のうち、Managerを比較できるのは{covered}課題です。順位は掲載された全設定と単純な比較手法を含みます。数値上の首位でも、差が確かとは限りません。')}</p>
<div class="wide" id="task-leaders" role="region" aria-label="ManagerBench" tabindex="0"><table><thead><tr><th>{t("Task","課題")}</th><th>{t("Leader and Manager rank","首位とManagerの順位")}</th><th>{t("Entries","設定数")}</th><th>{t("Source","出典")}</th></tr></thead><tbody>{''.join(lines)}</tbody></table></div>"""

def figure(i,b,home=False):
    unit=b['unit']
    ceiling={'five':5,'score':1,'rate':1,'pairs':24,'sixty':60}.get(unit,max(x['v'] for x in b['rows']) or 1)
    low=min(0,min(r['v'] for r in b['rows']))
    rows=''
    for r in b['rows'][:5] if home else b['rows']:
        v=r['v']
        assert low<=v<=ceiling
        value=f'{v:.2%}' if unit=='rate' else f'{v}/{ceiling}' if unit in ('sixty','pairs') else f'{v:.4f}'
        if unit=='humor':value=f'{v:.1f}%'
        if unit=='ics':value=f'{v:.0f}'
        if unit in ('five','number'):value=f'{v:.3f}'
        if unit=='sim': value=f'{v:.2f}'
        if i in ('individual','distribution','um','socsci'):value=f'{v:.3f}'
        ci=f'<small style="display:block">95% · {r["lo"]:.2f}–{r["hi"]:.2f}</small>' if 'lo' in r else ''
        if 'detail' in r:ci+=f'<small class="detail">{e(r["detail"])}</small>'
        style=f'margin-left:{(min(v,0)-low)*100/(ceiling-low):.4f}%;width:{abs(v)*100/(ceiling-low):.4f}%'
        if v<0:style+=';background:#995438'
        rows+=f'<div class="mbrow" data-place="{r["rank"]}"><small>{r["rank"]}</small><em>{e(r["name"])}{ci}</em><span class="rail" aria-hidden="true"><i style="{style}"></i></span><b>{value}</b></div>\n'
    direct=t('Higher is better','高いほど良い') if b['up'] else t('Lower is better','低いほど良い')
    dest=slug+'#'+i if home else b['source']
    link=t(f"All {len(b['rows'])} results",f"全{len(b['rows'])}件を見る") if home else b['origin']
    return f'''<figure class="mbchart" id="{'home-' if home else ''}{i}" data-bench="{i}">
<h3>{e(b['question'])}</h3>
<p>{e(b['sample'])} · {e(b['metric'])} · {direct}</p>
{rows}<figcaption>{e(b['info'])} <a href="{e(dest)}">{e(link)}</a></figcaption></figure>'''

def channel(name,stage,title,status,body,link,text):
    return f'<article data-channel="{name}" data-stage="{stage}"><small>{status}</small><h3>{title}</h3><p>{body}</p><a href="{link}">{text}</a></article>'

def surfaces():
    channels=[
    ('chat','live',t('iPhone conversations','iPhoneでの対話'),t('App Store · Available','App Storeで公開中'),t('When yesterday’s conversation keeps looping, talk it through or take a pause. We want to know whether the thought is easier to put down afterward.','昨日の一言が頭を離れないときに、少し話す。そっとしておく。そのあと、考えから離れやすくなったかを確かめます。'),'#app',t('See four screens','4つの画面を見る')),
    ('stage','published',t('Comedy on stage','舞台でのコント'),t('Live show · Recording','実演・映像公開中'),t('In “Fraud Call,” a human plays opposite a voice assistant. The recording had 64 views on December 15. This earlier act used ChatGPT Voice.','「詐欺電話」は人間と音声AIの掛け合いです。12月15日時点で動画は64回再生。出演した音声AIはChatGPT Voiceです。'),'https://www.youtube.com/watch?v=DUs8cyg9I7k',t('Watch the sketch · 3 min 34 s','コントを見る・3分34秒')),
    ('stream','pilot',t('Live with an AI cohost','AIとライブ配信'),t('YouTube · In testing','YouTube・検証中'),t('We want Anicca to pick up a cue, land a joke and stop when interrupted. In a Japanese rehearsal test, Manager v2 got both decisions right in 2 of 24 pairs.','相方の振りを拾い、笑いを返し、話が重なったら譲る。日本語の合成会話でManager v2が両方を正しく判断できたのは24組中2組でした。'),'https://www.youtube.com/watch?v=AxYXImQY-2o',t('Watch the replay','配信の録画を見る')),
    ('audio','planned',t('Radio and podcasts','ラジオとポッドキャスト'),t('Format in planning','番組を企画中'),t('Take one worry from a listener. Try a gentle reflection, then a playful reply. Ask which made the thought feel less sticky, if either.','リスナーの悩みを一つ取り上げ、寄り添う返しと、少し笑える返しを試す企画です。どちらも役に立たなかったという声も集めます。'),slug+'#comedy',t('How we test humor','笑いの評価を見る')),
    ('social','published',t('Social posts and short video','SNSとショート動画'),t('TikTok · YouTube','TikTok・YouTube'),t('A Japanese TikTok post had 630 views and 3 saves on December 13. A useful next question is what people tried after closing the app.','日本語のTikTok投稿は12月13日時点で630回閲覧、保存3件。次に知りたいのは、画面を閉じたあとに何を実践できたかです。'),'https://www.tiktok.com/@anicca.jp/photo/7718371198517660948',t('See the post','投稿を見る')),
    ('teams','research',t('Teams and public services','企業と公共サービス'),t('Research · Agents and ads','研究・AIエージェントと広告'),t('Before a team sends a reminder or an ad, could an agent predict who would benefit and who would prefer silence? We test selection against random delivery.','企業や自治体が案内を送る前に、誰に届くと役立ち、誰には負担になるか。送る相手を選ぶ方法を、無作為に届ける場合と比べます。'),slug+'#offer-words',t('Explore the notification study','通知の研究を見る'))]
    return f'''<section id="surfaces" class="wrap"><p class="kicker">{t('Where you’ll meet Anicca','アニッチャの活動')}</p>
<h2>{t('A quiet chat. A live show.<br>One reason for both.','手のひらの対話から、<br>舞台の笑いまで。')}</h2>
<p class="intro">{t('Sometimes a joke loosens the grip of a thought. Sometimes you need someone to listen. We’re building Manager to help Anicca choose what fits the moment.','笑うと、さっきまでの悩みが少し遠くなる。話を聞いてほしいだけの日もある。アニッチャがその違いを見分けられるよう、Managerを育てています。')}</p>
<div class="channels">{''.join(channel(*c) for c in channels)}</div>
<p class="outcome">{t('What counts as helping? We want to compare changes in distress and clinging with and without an intervention, including people who feel worse. We have no measured reduction to report yet. Views and ratings tell us about reach and experience.','私たちが確かめたいのは、働きかけがある場合とない場合で、苦しさや執着がどれだけ変わるか。つらくなった人も含めて比べます。再生数や星の数からは分からず、軽減の幅はまだ確認できていません。')}</p></section>'''

persimmon=json.loads((D/'persimmon.json').read_text())
boba=json.loads((D/'boba.json').read_text())
def build_data(lang):
    d=getdata(lang)
    mtt=persimmon[0]
    for k,name in [('tides','TIDES'),('work','Work'),('tutor','Tutor')]:
        d[k]=dict(kind=t('Simulated people','人のシミュレーション'),label='MTT · '+name,
            question=t('Which simulations fooled the judge on ','審査役が人と見分けられなかった割合 · ')+name+('?' if lang=='en' else ''),
            metric=t('Judge fooled','判別失敗率'),sample='MTT · '+name+' · k = 8',source=mtt['source'],origin='Humans& · Persimmon',
            info=t('Published means. Chance is 50%. Models may sound plausible yet remain distinguishable from real people.','公表された平均値。偶然なら50%。もっともらしい応答でも、人と見分けられる場合があります。'),
            up=True,unit='rate',rows=rank([(r['model'],r[k]/100) for r in mtt['rows']]))
    d["net"]=dict(d["life"],label="Slice of Life · Net",sample=extra[0]['scope'][lang],question=t("What if we count the burden of the conversation?","会話の負担を差し引くと？"),metric=t("Net score","差引点"),info=extra[0]["caveat"][lang],rows=rank([(r["model"],r["net"]) for r in extra[0]["rows"]]))
    return d

def legacy_links(d):
    # Resolve old bookmarks only to known article anchors. Keep #leaderboard on the card.
    ids=json.dumps(list(d))
    return f'''<script>
(() => {{
  const charts = new Set({ids});
  const sections = new Set(['matched-pilot','choice-study','push-pull','countries','manager-check','wvs-title']);
  function followBookmark() {{
    const id = location.hash.slice(1);
    const chart = id.startsWith('home-') && charts.has(id.slice(5));
    const target = chart ? id.slice(5) : id === 'wvs-pick' ? 'countries' : sections.has(id) ? id : '';
    if (target) location.replace('{slug}#' + target);
  }}
  addEventListener('hashchange', followBookmark);
  followBookmark();
}})();
</script>'''

def home(lang,d):
    dst=BASE/'pages'/(lang+'.html')
    h=dst.read_text()
    h=re.sub('<!--board-start-->.*?<!--board-end-->','',h,flags=re.S)
    h=re.sub('/\\*board-css\\*/.*?/\\*end-board-css\\*/','',h,flags=re.S)
    h=h.replace('</style></head>','/*board-css*/'+css+'/*end-board-css*/</style></head>')
    h=re.sub('<details><summary>(?:Beyond the app|アニッチャの活動と研究)</summary>.*?</section></details>','',h,flags=re.S)
    h=re.sub('<nav>.*?</nav>',f'<nav><a href="#surfaces">{t("Projects","活動")}</a><a href="#leaderboard">{t("Rankings","ランキング")}</a><a href="#app">{t("App","アプリ")}</a><a href="#benchmarks">{t("Research","研究")}</a><a href="/blog">{t("Articles","記事")}</a>'+re.search(r'<a class="lang"[^>]+>[^<]+</a>',h)[0]+'</nav>',h,count=1)
    h=re.sub('<a class="down" href="#[^"]+">.*?</a>',f'<a class="down" href="#surfaces">{t("From chat to live comedy","チャットから舞台まで")} <span aria-hidden="true">↓</span></a>',h)
    h=h.replace('<section class="band" id="app">','<!--board-start-->'+pathway()+surfaces()+legacy_links(d)+ '<!--board-end--><section class="band" id="app">')
    h=re.sub(r'<h2 id="model">.*?</p><a class="reading-link"',f'''<h2 id="model">{t("How does Anicca choose a reply?","アニッチャはどう返事を選ぶ？")}</h2>
<p class="lead">{t("Anicca’s iPhone chat calls Manager. In the next chat build, Manager compares two replies and silence by estimating how helpful or intrusive each might be. Some earlier chat and comedy flows skip that comparison. We haven’t verified it on every App Store conversation.","iPhoneのアニッチャはManagerに返答を求めます。次版の通常チャットでは、Managerが返答案2つと沈黙を比較し、助けになるか、負担にならないかを予測します。旧版や一部のコメディには比較を通らない経路があり、公開版の全会話での動作は確認できていません。")}</p>
<p class="lead">{t("AniccaWorld lets us study possible reactions. ManagerBench checks predictions against people’s choices or a stated reference. ManagerBench shows the evaluation results. We have yet to measure the effect on distress in the app.","AniccaWorldで反応をシミュレーションし、ManagerBenchで予測と実際の選択や事前に決めた基準を照合します。評価結果はManagerBenchで確認できます。アプリで苦しさが軽くなったかは別に確かめます。")}</p><a class="reading-link"''',h,flags=re.S)
    texts=[t('This is just the app I wanted! It’s so gentle and supportive that I feel much calmer.','こういうアプリがほしかった！優しく寄り添ってくれるので、とても落ち着きます。'),t('Great for changing your behaviors','行動を変えるのにぴったりです'),t('I love that it does more than send reminders. It helps me actually follow through!','ただ通知してくれるだけじゃなくて、やれるように誘導してくれるのがめっちゃいい！')]
    reviews=''
    for text,date,original in zip(texts,['2026-11-23','2026-11-15','2025-12-01'],['ja','en','ja']):
        note='' if original==lang else '<p class="translation">'+t('Translated from Japanese','英語から翻訳')+'</p>'
        reviews+=f'<article class="card"><div class="stars">★★★★★</div><blockquote lang="{lang}">{text}</blockquote><div class="quote-author">App Store · JPN · {date} · 5★</div>{note}</article>\n'
    h=re.sub('(<section id="reviews">.*?<p class="sub">).*?</section>',r'\g<1>'+t('Three selected five-star reviews from Japan’s App Store. Ratings as of December 13, 2026.','日本のApp Storeから星5のレビューを3件紹介します。評価は2026年12月13日時点です。')+'</p><div class="grid">'+reviews+'</div></div></section>',h,flags=re.S)
    dst.write_text(h)

def original(b):
    cols=b['columns']
    labels=''.join(f'<th scope="col">{e(c[lang])}</th>' for c in cols.values())
    def cell(x):
        if x is None:return '—'
        return e(str(x[lang] if isinstance(x,dict) else x))
    cells=''.join('<tr>'+''.join(f'<td>{cell(r[k])}</td>' for k in cols)+'</tr>' for r in b['rows'])
    return f'''<section id="{b['id']}" class="original"><h3>{e(b['title'][lang])}</h3>
<p>{e(b['scope'][lang])}</p>
<div class="wide" tabindex="0" role="region" aria-label="{e(b['title'][lang])}"><table><thead><tr>{labels}</tr></thead><tbody>{cells}</tbody></table></div>
<p>{e(b['caveat'][lang])} <a href="{e(b['source'])}">Humans&amp;</a> · <a href="{e(b['data_url'])}">{t('Source data','元データ')}</a></p></section>'''

def article(d):
    comparison_email="anicca-agent@inkboxmail.com"
    comparison_subject=t('ManagerBench paid comparison','ManagerBench 有償比較の相談')
    comparison_body=t(
        'Decision to compare:\nPopulation served:\nCurrent baseline method:\nTimeline:\n\nPlease leave personal or confidential data out.',
        '比べたい判断：\n対象とする集団：\n今の比較基準：\n希望時期：\n\n個人情報や機密データは送らないでください。')
    other='/managerbench/ja' if lang=='en' else '/managerbench'
    groups=defaultdict(list)
    for i in ['um','individual','distribution','eq-humor','hbb','simbench','socsci','jp','kr','us','tact','reach',*[i for i in d if i.startswith('fdb_')],'direct','sample1','sample2','sample3','steps-ab','steps-words','humans','teams','tides','work','tutor','life','net','offer-ab','offer-words','comedy','regret','wvs66','paired','clinging','gpu','turn']:
        group=t('Anicca product checks','Aniccaの社内試験') if i in ('clinging','gpu','turn') else d[i]['kind']
        groups[group].append(i)
    assert sum(map(len,groups.values()))==len(d)
    tasks=[]
    for category,ids in groups.items():
        for key in ids:
            b=d[key]
            meta={k:b[k] for k in ('label','question','sample','metric','source','origin','info','unit')}
            results=[dict(name=r['name'],rank=r['rank'],value=r['v'],
                          **{k:r[k] for k in ('lo','hi') if k in r}) for r in b['rows']]
            tasks.append(dict(id=key,category=category,**meta,higher_is_better=b['up'],results=results))
    catalog=json.dumps(dict(language=lang,tasks=tasks),ensure_ascii=False,allow_nan=False,
                       separators=(',',':')).replace('<',r'\u003c')
    nav=''.join(f'<a href="#{keys[0]}">{e(k)}</a>' for k,keys in groups.items())
    charts=''.join(f'<section><h2>{e(k)}</h2>'+''.join(f'<div class="label">{e(d[i]["label"])}</div>'+figure(i,d[i]) for i in keys)+'</section>' for k,keys in groups.items())
    title=t('Which model can simulate human behavior?','人の行動を予測するのが得意なモデルは？')
    methods=t('A leaderboard for each task','問いごとに順位を読む')
    intro=t('A model that matches a country’s survey answers can still miss what one person will do. A model that sees a walk coming can still choose the wrong time to send a reminder. We test these abilities separately.','ある国の世論を再現できても、一人の次の行動は外れることがあります。歩きそうな人を当てても、通知で歩く人が増えるとは限りません。この違いを確かめるために、課題ごとに比べます。')
    body=f'''<!doctype html><html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ManagerBench · {title} | Anicca</title><meta name="description" content="{intro}"><link rel="canonical" href="https://aniccaai.com{slug}"><link rel="alternate" hreflang="ja" href="https://aniccaai.com/managerbench/ja"><link rel="alternate" hreflang="en" href="https://aniccaai.com/managerbench">
<style>
*{{box-sizing:border-box}}body{{background:#faf9f5;font:17px/1.7 -apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,"Hiragino Sans",sans-serif;margin:0}}
.mb{{width:min(92%,910px);margin:auto;padding-bottom:90px}}
.mb header{{display:flex;justify-content:space-between;align-items:center;padding:20px 0;border-bottom:1px solid var(--line);margin:0 0 55px}}
.mb header a{{font-size:16px;text-decoration:none;padding:6px 0}}.mb header a:first-child{{font-size:21px;font-weight:680}}
.mb :focus-visible{{outline:3px solid #0064d4;outline-offset:3px}}
.mb h1{{margin:12px 0 22px}}.mb h2{{margin:62px 0 28px}}
.mb .label{{text-transform:uppercase;letter-spacing:.08em}}
.mb h3,.mb p{{margin:10px 0 15px}}
.mb p{{max-width:45em}}.mb figure{{margin:0 0 40px;scroll-margin-top:60px}}.mb figure:target{{border-left:3px solid #55866c;padding-left:12px}}
.original{{margin:40px 0;font-size:15px}}
.wide{{overflow-x:auto;max-height:590px;overflow-y:auto}}
table{{min-width:100%;border-spacing:0;font-size:14px;text-align:right;font-variant-numeric:tabular-nums}}
th,td{{padding:10px 12px;white-space:nowrap;border-bottom:1px solid #d7dcd6}}
th{{position:sticky;top:0;background:#e4ebe1;z-index:1}}td:first-child,th:first-child{{text-align:left;position:sticky;left:0;max-width:42vw;white-space:normal;min-width:122px;overflow-wrap:anywhere}}
td:first-child{{background:#faf9f5}}th:first-child{{z-index:2}}
#guide{{padding:clamp(18px,4vw,42px);background:#e8efe4;margin:35px 0}}.mb footer{{font-size:15px;border-top:1px solid var(--line);padding:22px 0}}
{css}
@media(max-width:560px){{
.mb .wide :is(th,td):not(:first-child){{white-space:normal;overflow-wrap:anywhere;min-width:min(128px,65vw);max-width:40vw}}
}}
@media(max-width:319px){{
.mb .wide :is(th,td):first-child,#countries .wvs-window th:first-child{{left:auto}}
}}
@media(max-width:240px){{
.mb{{overflow-wrap:anywhere}}
.mb header{{flex-wrap:wrap}}
.mb .ex-row{{grid-template-columns:minmax(0,1fr) auto;row-gap:3px}}
.mb .ex-row>div{{grid-column:1/-1;grid-row:2}}
}}
{(D/'explorer.css').read_text()}
</style></head><body><main class="mb"><header><a href="/{lang}">Anicca　/　ManagerBench</a><a href="{other}">{t("日本語","English")}</a></header>
<span class="label">Anicca Research　·　2026.12.15</span>
<h1>{title}</h1><p class="intro">{intro}</p>
<div class="bench-tools">
<a href="#overview">{t("Leaders by task","課題別の一覧へ")}</a>
<a href="https://github.com/Daisuke134/anicca/blob/main/benchmarks/managerbench/README.md#replay-frozen-results">{t("Replay a separate archive of 260 rows","別集計の過去260行を再計算する")}</a>
<a href="https://github.com/Daisuke134/anicca/blob/main/benchmarks/managerbench/README.md#evaluate-your-own-local-model-on-tactbench">{t("Test your model on TactBench","自分のモデルでTactBenchを試す")}</a>
<a href="#compare">{t("Get a comparison quote","有償比較の見積もり")}</a>
<a id="find-download" hidden download="managerbench-{lang}.json">{t("Download all results (JSON)","全結果を保存（JSON）")}</a>
</div>
<script id="managerbench-data" type="application/json">{catalog}</script>
<section hidden id="explorer" aria-labelledby="explore-heading">
<h2 id="explore-heading">{t('Compare models by task','課題ごとにモデルを比較')}</h2>
<p>{t('Ranks apply to one task and stay fixed when you filter.','順位は課題ごとのものです。絞り込んでも元の順位を表示します。')}</p>
<div class="filters">
<label>{t('Model, task or region','モデル・課題・地域')}<input id="find-model" type="search" placeholder="{t('Try Claude or Japan','例　Claude、日本')}"></label>
<label>{t('Category','分野')}<select id="find-group"><option value="">{t('All categories','すべての分野')}</option></select></label>
<label>{t('Task','課題')}<select id="find-task"></select></label>
<label>{t('Sort by','並べ替え')}<select id="find-order"><option value="rank">{t('Original rank','元の順位')}</option><option value="name">{t('Model name','モデル名')}</option></select></label>
</div>
<div class="summary"><output id="find-count" aria-live="polite"></output><button type="button" id="find-reset">{t('Reset','リセット')}</button></div>
<strong id="find-label"></strong><div id="find-standing" class="comparison"></div><div id="find-result"></div><a id="find-original">{t('Open full chart and source','全結果と出典を見る')} ↓</a>
</section>
<nav class="mb-tabs"><a href="#matched-pilot">{t("When to speak","発話判断の総合")}</a>{nav}<a href="#reports">Humans&amp;</a><a href="#credits">{t('Sources','出典')}</a></nav>
{overview(d,groups)}
{matched_pilot()}
{push_pull()}
{country_explorer()}
{choice_study()}
{matched_tact()}
<div id="guide">{guide()}<h3>{methods}</h3>
<p>{t("BehaviorBench places Be.FM-1.5-70B first overall. Claude Opus 5 leads on individuals and Be.FM-1.5-4B on distributions. Choosing a model for one of those tasks changes the answer.","BehaviorBenchの総合首位はBe.FM-1.5-70B。個人ならClaude Opus 5、集団分布ならBe.FM-1.5-4Bです。何を予測するかで選ぶモデルが変わります。")}</p>
<p>{t('Japan and South Korea have the same leader in this seven-model study, Qwen2.5 72B Instruct. In the US it is DeepSeek-R1. The researchers used English prompts without naming a country. These are comparisons with survey distributions, not a local-language test or a forecast of an entire society.','7モデルを比べた世論研究では日本と韓国でQwen2.5 72B Instruct、米国でDeepSeek-R1が最高点でした。国名を伝えず英語で得た回答と各国の調査分布を照合した結果です。現地語での能力や社会全体の未来を評価した試験ではありません。')}</p>
<p>{t('On 500 Psych-101 decisions, a simple transition rule reached 50.0% accuracy. Manager v2 scored 32.6% and Qwen3 4B 30.4%. The interval for the difference between the two models crosses zero. The three rule checks below reuse data, so we never sum their sample counts.','Psych-101の500件では単純な遷移規則が50.0%、Manager v2が32.6%、Qwen3 4Bが30.4%。後者2モデルの差の区間はゼロをまたぎます。規則の検証表には同じ標本も使うため件数を合算しません。')}</p>
<p>{t('Ampersand leads on goal points. Taking the published interaction cost into account puts Fable 5.1 at 12.95, Ampersand at 12.94 and Gemini 3.8 Flash at 12.92. The differences are tiny relative to their standard errors.','目標点ではAmpersandが最高です。対話の負担を引くとFable 5.1が12.95、Ampersandが12.94、Gemini 3.8 Flashが12.92。差は標準誤差に比べてごく小さく、優劣は未確定です。')}</p></div>
<h3>{t('How we compare','比較のルール')}</h3>
<p>{t('Within each chart, order follows the reported point estimate, including ties. Bars start at zero and use the metric range or the largest value in that chart. Shorter bars are better for errors. Each table shows the tested field only. No score means no comparable result. We keep source model names because editions, prompts and tools differ.','各図では点推定の順に並べ、同点は同順位です。棒はゼロから始まり、尺度の上限または図内の最大値までを使います。誤差は短い棒ほど良好です。各試験の対象だけを載せ、比較可能な結果がないモデルに点数を付けません。版や指示、ツールが異なるため原典の名称を残しています。')}</p>
<p>{t('Anicca builds Manager and maintains this comparison. The country charts cite Liu, Kaneko and Chu. Humans& supplied its own published results. We have not rerun their systems or tested Manager on their protocols. We do not have comparable results here for Simile, Simulacra or a persuasion trial with real participants.','AniccaはManagerの開発と本比較の運営を兼ねています。国別の図はLiu・Kaneko・Chuの論文を引用し、Humans&の結果は同社公表値を使いました。外部モデルの追試と、同社の試験へのManagerの参加は未実施です。Simile、Simulacra、実際の参加者に対する説得についても、ここで比べられる結果はまだありません。')}</p>
<p><a href="https://umich-foreseer.github.io/behaviorbench/methodology.html">BehaviorBench</a> · <a href="https://crfm.stanford.edu/2023/12/19/helm-lite.html">HELM Lite</a> · <a href="https://benchlm.ai/benchmarks/human-behavior-bench">BenchLM</a></p>
<p>{t("We follow the original scoring rules where reported. Participant pools differ. A win rate among 28 models cannot be pooled with a win rate among a different set of 13. The three Anicca checks are shown separately at the end of the charts.","原典が示す採点方法を優先します。28モデルの中での勝率と、別の13モデルの中での勝率を足しても、同じ相手に勝ったことにはなりません。社内の動作確認3件は図の最後にまとめました。")}</p>
{evidence()}
{charts}
<h3 id="wvs-run">{t('Can Manager return a usable distribution?', 'Managerは回答分布を出せるか。')}</h3>
<p>{t('On December 15 we ran the same 144 English WVS questions with five examples per prompt, without naming a country. We compared Manager v2 and its Qwen3-4B-Instruct-2507 base on an Apple M4 using Q4_K_M weights, greedy decoding and a 256-token limit. We ran both again with a grammar that supplies the keys and punctuation. The models still choose every percentage.','12月15日、国を指定せず、英語のWVS設問144件を各5例付きで出題しました。Apple M4でManager v2とベースのQwen3-4B-Instruct-2507を比較。重みはQ4_K_M、最大256トークン、各段階で最も確率の高い候補を選びました。再試行では両モデルとも選択肢の番号と記号を固定し、各比率をモデルが決めました。')}</p>
<div class="wide" tabindex="0" role="region" aria-label="WVS"><table><thead><tr><th scope="col">{t('Model','モデル')}</th><th scope="col">{t('First pass','初回')}</th><th scope="col">{t('Constrained format','書式を固定')}</th></tr></thead><tbody><tr><th scope="row">Manager v2</th><td>0 / 144</td><td>102 / 144</td></tr><tr><th scope="row">Qwen3 4B</th><td>104 / 144</td><td>102 / 144</td></tr></tbody></table></div>
<p>{t('Each count requires one complete dictionary, every option exactly once, percentages in range and a sum between 99% and 101%. We accepted both kinds of quotes. This checks the output format and the total. A country score requires survey responses for that country. Among seven published models, just 104 question texts and choices matched across all seven. That overlap is independent of our format check.','余分な文章がなく、すべての選択肢に0〜100%の値が一つずつあり、合計が99〜101%の回答を数えました。引用符は一重・二重の両方を許容しています。ここで測ったのは出力形式と合計の正しさです。国別の精度には各国の調査結果との照合が必要です。また、公開7モデルのすべてで問題文と選択肢が一致するのは104問で、書式の合格数とは別の集計です。')} <a href="https://github.com/nlply/global-opinion-alignment/tree/f02672d87c1641622cd7e868580c8259ecdf0d32">{t('Question source','設問の出典')}</a> · <a href="https://huggingface.co/anicca-agent/manager-v2/tree/427dcce740385a82f7038d139268116b80b7820d">Manager v2</a></p>
<h3>{t("Checking ClingingBench v2 scores","ClingingBench v2の集計を確かめる")}</h3>
<p>{t("Follow the CPU chart link and compare the first count for each model (decisions). The second count checks the wording. For the GPU chart, add the six category counts in each column to get 55/60 for Qwen3 and 54/60 for Manager v4.","CPUの出典では各モデルの最初の数値が判断の一致数、次が文面の検査通過数です。GPUの出典では表の6分野を列ごとに合計すると、Qwen3は55/60、Manager v4は54/60になります。")}</p>
<p><a href="{CLINGING_ARCHIVE}models/manager/eval/behavior_bench.py#L89-L269">{t("60 scenarios and scoring code","60問と採点コード")}</a> · {t("The linked summaries omit individual model replies, so they cannot be rescored from these totals.","リンク先の集計には各問へのモデルの回答が含まれず、合計値からの再採点はできません。")}</p>
<h3 id="timing">{t('From the lab to a live exchange','研究を会話につなぐ')}</h3>
<p>{t('A host says “Your turn”, then changes their mind. The cohost should wait. We paired requests and non-requests across 48 synthetic Japanese scenes about turns, quotes and withdrawals. A pair scores only when both decisions are correct. Before the time limit Qwen3 4B got 11 of 24 and Manager v2 got 2. After we expanded the instruction both models spoke every time, including all eight cancellations. Neither reached the minimum of 20 pairs and zero replies after withdrawal. We rejected the change.','「お願い」と言った相方が撤回したら、次の発話は控える。宛先・引用・取り消しを変えた日本語の合成会話48件を用意し、発話と待機の両方を当てた組だけを数えました。時間制限前でQwen3 4Bは24組中11組、Manager v2は2組。説明を増やすと両モデルとも撤回8件を含む全場面で発話しました。20組以上正解かつ撤回後の発話ゼロに届かず、変更は不採用です。')}</p>
<p>{t('For notifications, we used past randomized offers in HeartSteps. Recording a step within 30 minutes is a proxy. Missing records can change the order. Our actual goal is less distress and clinging, measured with consent against a comparable no-intervention condition, including missed follow-ups and worsening. None of the charts establishes that effect.','通知の評価にはHeartStepsで無作為に割り付けた過去の提案を使いました。30分以内の歩数記録は代理指標で、欠測により順位が動きます。私たちが測りたいのは、同意のもとで介入しない条件と比べた苦しさや執着の変化です。悪化と未回答も数えます。以下の成績だけではその効果は分かりません。')}</p>
<h2 id="reports">Humans&amp;</h2>
<p>{t('Published comparisons, transcribed from the sources linked below. Read each metric separately. For example, Trickle measures what information appears and when. Boba surveyed early users. Its response categories describe those who answered, and have no model rank. Wide tables scroll horizontally.','以下は各出典に掲載された公表値です。Trickleは何をいつ伝えたかを測ります。Bobaの初期ユーザー調査は回答者の感想を表すため、モデルの順位を付けていません。幅の広い表は横にスクロールできます。')}</p>
{''.join(original(b) for b in extra+persimmon+boba)}
<section id="compare"><h2>{t("What would you like to compare?","どの判断を比べたいですか？")}</h2>
<p>{t("We propose a small, paid comparison for one market and one decision. Keep your historical results hidden until we lock the predictions from your current method and two alternatives. We will report the errors, missed cases and when to keep your existing method. Contact us to discuss scope and pricing.","一つの市場と一つの判断に絞った有償比較のご相談を受け付けています。過去の調査結果を伏せたまま、現行方式と候補2方式の予測を確定します。答え合わせの後、誤差と見落とし、現行方式を続けた方がよい条件を報告します。範囲や料金は個別にご相談ください。")}</p>
<p>{t("If you build a model or choose one for a team, tell us which decision matters, the population you serve and the baseline you use. We welcome corrections and public run reports. Please leave personal or confidential data out of email.","モデルを開発する方、導入を検討する方へ。比べたい判断、対象とする集団、今の比較基準を教えてください。公開済みの評価結果や訂正も受け付けています。個人情報や機密データは送らないでください。")}</p>
<p>{t("Start with four lines: the decision, the population, your current baseline, and your timeline. The email below is prefilled with those four lines; scope and pricing follow from them.","まずは4行だけ送ってください。比べたい判断、対象とする集団、今の比較基準、希望時期です。下のメールにはその4行が入力済みで、範囲と料金はその内容からご相談します。")}</p>
<p><a href="/inquiry?offer=comparison">{t("Request a comparison quote online","フォームで有償比較の見積もりを依頼する")}</a></p>
<p><a href="mailto:{comparison_email}?subject={quote(comparison_subject)}&amp;body={quote(comparison_body)}">{t("Email the four lines (prefilled)","4行をメールする（本文入力済み）")}</a> · {comparison_email}</p>
<p>{t("If your email app doesn’t open, use the address above and this subject","メールが開かないときは、上の宛先に次の件名でお送りください")}<br><bdi>{e(comparison_subject)}</bdi></p>
<p><a href="/enterprise#simulation-diagnostic">{t("View paid services","有料サービス一覧")}</a></p></section>
<footer id="credits"><p>Max Friedman · <a href="{d['tact']['source']}">TactBench</a> · {t("published predictions rescored","公表予測を再採点")} · <a href="{d['reach']['source']}">ReachOut-Bench contributors</a> (2026) v0.2.0 · {t("rounded to 0.1 percentage points","比率は小数第1位に丸めて掲載")} · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Lin et al. · <a href="{d['fdb_pause_candor']['source']}">Full-Duplex-Bench v1.0</a>.</p>
<h3>{t('Sources and reuse','出典と加工内容')}</h3>
<p>Liu, Kaneko &amp; Chu · <a href="https://doi.org/10.1609/aaai.v40i44.41102">AAAI 2026</a> · WVS Wave 7. Binz et al. · <a href="https://huggingface.co/datasets/marcelbinz/Psych-101">Psych-101</a> · Apache 2.0. Collective risk experiment · <a href="https://zenodo.org/records/6561426">Zenodo</a> · CC0.</p>
<p>Klasnja et al. · <a href="https://doi.org/10.1093/abm/kay067">HeartSteps V1</a>. Ryosuke Kohita &amp; Seiichiro Yoshioka · <a href="https://github.com/CyberAgentAILab/mame-re">MaMe-Re</a> · CyberAgent AI Lab. <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. {t('Anicca selected eligible occasions, handled missing steps and estimated policies. We formed pairs from text descriptions and ratings for the humor comparisons.','Aniccaが対象機会を抽出し、欠測を処理して方策を評価しました。笑いの比較は文章と評点をペアにして集計しました。')}</p>
<a href="/{lang}#surfaces">{t('Anicca projects','アニッチャの活動')}</a>　<a href="#top">{t('Back to top','先頭に戻る')}</a></footer></main><script>{(D/'explorer.js').read_text()}</script></body></html>'''
    return body.replace('<body>','<body id="top">')

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--articles-only', action='store_true', help='Keep homepage files and their manifest entries unchanged.')
articles_only=parser.parse_args().articles_only
routes={'/managerbench','/managerbench/ja'}
if not articles_only:
    routes.update({'/','/en','/ja'})

manifest=BASE/'route-manifest.json'
m=json.loads(manifest.read_text())
for lang in ['en','ja']:
    def t(en,ja):return en if lang=='en' else ja
    slug=t('/managerbench','/managerbench/ja')
    d=standards(build_data(lang))
    if not articles_only:
        home(lang,d)
    src='pages/'+t('managerbench.html','managerbench-ja.html')
    (BASE/src).write_text(article(d).replace('↑',t('higher','高')))
    if not any(x.get('public_route')==slug for x in m['files']):
        m['files'].append(dict(source=src,public_route=slug,export_path=slug[1:]+'.html'))
for x in m['files']:
    if x.get('public_route') in routes:
        x['sha256']=hashlib.sha256((BASE/x['source']).read_bytes()).hexdigest()
manifest.write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
