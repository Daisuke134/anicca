from pathlib import Path
import json, hashlib, time
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent
# 4 fictional UI fixtures, not independent preference data. 22 items/panel to exercise full path.
examples=[('adlib', [['人間','荷物がまだ届いていません。']], '荷物の到着予定をお伝えします。','到着予定だけ先に配達しました。'),('reaction',[['人間','机が狭いんです。']], '机の面積を確認します。','机の端を別室として登録しました。'),('episode',[['人間','音声ガイドが止まったよ。']], [['AI','音声を確認します。'],['人間','頼むよ！']], [['AI','無音の解説を再生します。'],['人間','何も聞こえねえよ！']]),('set',[['人間','会議に遅れました。']], ['予定を確認します。','次回の会議に登録します。','遅刻を記録しました。'], ['会議の方を遅刻にしました。','椅子だけ先に出席しました。','時計に謝罪させます。'])]
panels=[dict(panel=p,items=[dict(qid=f'P{p}-{i+1:02d}',track=examples[i%4][0],context=examples[i%4][1],A=examples[i%4][2],B=examples[i%4][3],primary='面白い方',secondary='文脈に合う方') for i in range(22)]) for p in range(1,5)]
base='<!doctype html><html lang="ja"><meta charset="utf-8"><label><input type="checkbox" id="consent">同意</label><select id="panel"><option>1</option><option>2</option><option>3</option><option>4</option></select><button id="start">開始</button><main id="main"></main><script>const panels='+json.dumps(panels,ensure_ascii=False,separators=(',',':'))+';\n'
for name in ('old','new'):(ROOT/f'{name}.html').write_text(base+(ROOT/f'{name}.js').read_text()+'</script></html>',encoding='utf-8')
results={}
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']); version=b.version
 for name in ('old','new'):
  errors=[]; requests=[]; metrics={}; page=b.new_page(accept_downloads=True)
  page.on('pageerror',lambda e: errors.append(str(e)));page.on('request',lambda r: requests.append(r.url))
  def load():page.goto('about:blank');page.set_content((ROOT/f'{name}.html').read_text())
  def begin(n=1):page.locator('#consent').check();page.locator('#panel').select_option(str(n));page.locator('#start').click()
  def nextrow():page.get_by_role('button',name='次へ',exact=True).click()
  def save():
   with page.expect_download(timeout=3000) as d:page.get_by_role('button',name='途中・終了時の結果をJSONで保存').click()
   return json.loads(Path(d.value.path()).read_text())
  load();page.locator('#start').evaluate('(b)=>b.click()');metrics['no_consent_no_questions']=page.locator('fieldset').count()==0
  begin(1);metrics['panel_locked']=page.locator('#panel').is_disabled();page.locator('input[name=primary][value=A]').check();page.locator('input[name=secondary][value=tie]').check();nextrow();page.locator('#consent').uncheck();metrics['withdraw_clears_ratings_and_questions']=page.evaluate('ratings.length')==0 and page.locator('fieldset').count()==0
  # A withdrawn reviewer must not resume or export old labels on re-consent.
  page.locator('#consent').check();metrics['reconsent_does_not_restore_old_ratings']=page.evaluate('ratings.length')==0
  metrics['export_disabled_after_withdrawal']=page.get_by_role('button',name='途中・終了時の結果をJSONで保存').is_disabled()
  for panel in range(1,5):
   load();begin(panel); page.locator('input[name=primary][value=B]').check();page.locator('input[name=secondary][value=skip]').check();nextrow();first=save();metrics[f'panel_{panel}_partial_export']=first=={'schema':'comedy-blind-review-v1','panel':panel,'consent':True,'ratings':[{'qid':f'P{panel}-01','primary':'B','secondary':'skip'}]}
   page.locator('input[name=secondary][value=tie]').check();nextrow()
   for _ in range(20):nextrow()
   final=save();metrics[f'panel_{panel}_full_export']=len(final['ratings'])==22 and final['ratings'][1]=={'qid':f'P{panel}-02','primary':'missing','secondary':'tie'} and len({x['qid'] for x in final['ratings']})==22 and final['ratings'][-1]['qid']==f'P{panel}-22'
  metrics['no_browser_errors']=not errors;metrics['no_network_requests']=not any(u.startswith(('http:','https:')) for u in requests);results[name]=metrics;page.close()
 b.close()
receipt={'status':'BROWSER_FIXTURE_TEST_ONLY_NO_HUMOR_PROMOTION','chromium':version,'source_commit':'d721cc80b545b163d8e36d947c69a12034390d99','source_html_blob':'6aeee6483f1677bc10fe63903e4a88790ac7bd20','main_skill_blob':'2241937f20c334db8f95f79a0e1c80dc5817742f','fixture_panels':4,'fixture_items_per_panel':22,'actual_human_labels':0,'actual_judge_labels':0,'new_native_model_outputs':0,'additional_paid_compute':0,'results':results,'counts':{k:{'pass':sum(v.values()),'total':len(v)} for k,v in results.items()},'sha256':{k:hashlib.sha256((ROOT/k).read_bytes()).hexdigest() for k in ['old.js','new.js','test.py']},'limitations':['Browser ran copied original script and candidate with synthetic UI fixtures, not exact full archived HTML.','All clicks are automated and never human ratings.','Withdrawal removes in-memory data only, not downloaded or submitted files.','No privacy/security guarantee or actual stage/model evaluation.']}
(ROOT/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');print(json.dumps(receipt,ensure_ascii=False,indent=2))
