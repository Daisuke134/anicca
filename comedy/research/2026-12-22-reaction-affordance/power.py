from math import comb
import json
def cutoff(n):
    return next((k for k in range(n//2+1,n+1) if 2*sum(comb(n,j) for j in range(k,n+1))/2**n <= .05), n+1)
def power(n,p):
    k=cutoff(n)
    return sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(k,n+1))+sum(comb(n,j)*p**j*(1-p)**(n-j) for j in range(n-k+1))
ps=[.6,.65,.7]
out={'assumptions':'independent decisive pairs, two-sided exact sign test alpha=.05, no ties, no clustering, hypothetical p', 'rows':[{'n':n,'min_wins':cutoff(n),'power':{str(p):round(power(n,p),6) for p in ps}} for n in [8,20,40,60,80,100]],'min_n_80pct':{str(p):next(n for n in range(1,401) if power(n,p)>=.8) for p in ps}}
print(json.dumps(out,ensure_ascii=False,indent=2))
