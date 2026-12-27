import sys, os, json, gzip, numpy as np, time
D=sys.argv[1]; t0=time.time()
sel=json.load(open(os.path.join(D,"_selected_markets.json")))
E=[];PY=[];C=[];TY=[];Y=[];H=[];trunc=0;nm=0
evmap={}
for m in sel:
    fn=os.path.join(D,m["ticker"]+".json.gz")
    if not os.path.exists(fn): continue
    d=json.load(gzip.open(fn,"rt")); nm+=1; trunc+=d["truncated"]
    tr=d["trades"]
    if not tr: continue
    e=evmap.setdefault(m["event_ticker"],len(evmap)); y=1.0 if m["result"]=="yes" else 0.0
    close=np.datetime64(m["close_time"][:19])
    ts=np.array([t["created_time"][:19] for t in tr],dtype="datetime64[s]")
    H.append((close-ts).astype(float)/3600)
    PY.append(np.array([float(t["yes_price_dollars"]) for t in tr])); C.append(np.array([float(t["count_fp"]) for t in tr]))
    TY.append(np.array([1.0 if t["taker_side"]=="yes" else 0.0 for t in tr])); Y.append(np.full(len(tr),y)); E.append(np.full(len(tr),e))
py=np.concatenate(PY);c=np.concatenate(C);ty=np.concatenate(TY);y=np.concatenate(Y);ev=np.concatenate(E).astype(int);h=np.concatenate(H)
ok=(c>0)&(py>0)&(py<1); py,c,ty,y,ev,h=py[ok],c[ok],ty[ok],y[ok],ev[ok],h[ok]
nE=len(evmap); print("markets",nm,"truncated",trunc,"trades",len(py),"events",nE,"load s",round(time.time()-t0))
pt=np.where(ty==1,py,1-py); pm=1-pt; win_t=np.where(ty==1,y,1-y)
fee=0.07*pt*(1-pt); gross_t=win_t-pt; net_t=gross_t-fee; net_m=-gross_t
print("contracts",round(c.sum()),"taker-side notional $",round((c*pt).sum()),"fees $",round((c*fee).sum()))
rng=np.random.default_rng(1); B=2000
W=np.array([np.bincount(rng.integers(0,nE,nE),minlength=nE) for _ in range(B)]).astype(float)
def ratio(num,den,mask):
    n=np.bincount(ev,weights=num*c*mask,minlength=nE); d=np.bincount(ev,weights=den*c*mask,minlength=nE)
    est=n.sum()/max(d.sum(),1e-9); bs=(W@n)/np.maximum(W@d,1e-9)
    return est,np.percentile(bs,2.5),np.percentile(bs,97.5),d.sum()
def fmt(r): return f"{r[0]*100:+.1f}% [{r[1]*100:+.1f},{r[2]*100:+.1f}]"
edges=[0,0.0101,0.05,0.10,0.20,0.35,0.50,0.65,0.80,0.90,0.95,0.9899,1.0]
print("\n| price paid | taker contracts | taker net ret (dollar-wtd) [95% CI] | maker contracts | maker ret [95% CI] |\n|---|---|---|---|---|")
for a,b in zip(edges,edges[1:]):
    mt=((pt>a)&(pt<=b))*1.0; mm=((pm>a)&(pm<=b))*1.0
    print(f"| ({a:.2f},{b:.2f}] | {(c*mt).sum():,.0f} | {fmt(ratio(net_t,pt,mt))} | {(c*mm).sum():,.0f} | {fmt(ratio(net_m,pm,mm))} |")
one=np.ones(len(c)); mid=((pt>0.0101)&(pt<0.9899))*1.0
for lab,mask in [("all",one),("excl 1c/99c prints",mid),(">6h before close",(h>6)*1.0),("1-6h",((h>1)&(h<=6))*1.0),("<=1h",(h<=1)*1.0)]:
    rt=ratio(net_t,pt,mask); rm=ratio(net_m,pm,mask); g=ratio(gross_t,one,mask)
    print(f"{lab}: contracts {(c*mask).sum():,.0f}; taker net {fmt(rt)}; maker {fmt(rm)}; taker gross cents/contract {g[0]*100:+.3f} [{g[1]*100:+.3f},{g[2]*100:+.3f}]")
print("maker buying >=50c:",fmt(ratio(net_m,pm,(pm>=0.5)*1.0)),"| maker buying 50-98c excl 99c:",fmt(ratio(net_m,pm,((pm>=0.5)&(pm<0.9899))*1.0)))
print("maker buying <=10c:",fmt(ratio(net_m,pm,(pm<=0.10)*1.0)))
# YES vs NO taker
for s,lab in [(1,"taker bought YES"),(0,"taker bought NO")]:
    print(lab, fmt(ratio(net_t,pt,(ty==s)*1.0)), "contracts", f"{(c*(ty==s)).sum():,.0f}")
# concentration of maker P&L
pe=np.bincount(ev,weights=net_m*c,minlength=nE); inv=list(evmap)
order=np.argsort(-np.abs(pe)); tot=pe.sum()
print("\nmaker $ P&L total",round(tot),"; by event (largest |.|):",[(inv[i],round(pe[i])) for i in order[:6]])
print("events with maker P&L>0:",int((pe>0).sum()),"of",nE,"; total excluding top-3 positive events:",round(tot-np.sort(pe)[-3:].sum()))
# logistic recalibration on aggregated cells (yes-price cent x event)
cent=np.clip(np.round(py*100).astype(int),1,99)
for lab,mask in [("all",one),("3-97c only",((cent>=3)&(cent<=97))*1.0),(">6h",(h>6)*1.0),("<=6h",(h<=6)*1.0)]:
    key=ev*100+cent; wy=np.bincount(key,weights=c*y*mask,minlength=nE*100); wn=np.bincount(key,weights=c*mask,minlength=nE*100)
    kk=np.nonzero(wn)[0]; x=np.log((kk%100/100)/(1-kk%100/100)); evk=kk//100
    def fit(wt):
        X=np.c_[np.ones_like(x),x]; b=np.array([0.,1.]); n=wn[kk]*wt[evk]; s=wy[kk]*wt[evk]
        for _ in range(30):
            p=1/(1+np.exp(-X@b)); g=X.T@(s-n*p); Hm=(X*(n*p*(1-p))[:,None]).T@X; b+=np.linalg.solve(Hm+1e-9*np.eye(2),g)
        return b
    b0=fit(np.ones(nE)); bs=np.array([fit(W[i]) for i in range(400)])
    print(f"recal {lab}: intercept {b0[0]:+.3f} [{np.percentile(bs[:,0],2.5):+.3f},{np.percentile(bs[:,0],97.5):+.3f}] slope {b0[1]:.3f} [{np.percentile(bs[:,1],2.5):.3f},{np.percentile(bs[:,1],97.5):.3f}]")
outs={inv[i]:float(pe[i]) for i in range(nE)}
print("event outcomes sample:", sorted(set(m['event_ticker'] for m in sel))[:3], "...", round(time.time()-t0),"s")
