from rollout import run,p,f
for arm,adapter in [('base',None),('reference',f['corrective']),('teacher',str(p/'teacher')),('mixed',str(p/'mixed'))]:
 for skill in (False,True):run(arm,adapter,'dev',skill)
print('DEV DONE',flush=True)
