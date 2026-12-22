import numpy as np, itertools, json
X=np.load('X.npy');N=len(X)
def power(I): # quita el margen (método de potencia: corrige el sesgo favorito-sorpresa)
    lo,hi=np.ones(len(I)),np.full(len(I),3.)
    for _ in range(45):
        k=(lo+hi)/2;s=(I**k[:,None]).sum(1);lo=np.where(s>1,k,lo);hi=np.where(s>1,hi,k)
    P=I**((lo+hi)/2)[:,None];return P/P.sum(1,keepdims=True)
av=X[:,7:12];ok=(av>1).all(1);av=np.where(av>1,av,2.)
q=np.c_[power(1/av[:,:3]),power(1/av[:,3:])]
hg,ag=X[:,25],X[:,26];W=np.c_[hg>ag,hg==ag,hg<ag,hg+ag>2,hg+ag<3].astype(float)
sea=np.repeat(X[:,0][:,None],5,1);lig=np.repeat(X[:,1][:,None],5,1);mer=np.tile(np.arange(5),(N,1))
pm=X[:,2:7];okk=np.repeat(ok[:,None],5,1)
F={k:v.ravel() for k,v in dict(sea=sea,lig=lig,mer=mer,pm=pm,q=q,W=W,ok=okk,avg=X[:,7:12],max=X[:,12:17],b365=X[:,17:22]).items()}
sane=(F['max']<F['avg']*1.35) # descarta cuotas máximas que parecen errores
tr=F['sea']<=7;te=F['sea']>=8
def ev(m,O):
    g=np.where(F['W'][m]>0,O[m]-1,-1.);n=len(g);return n,F['W'][m].mean(),O[m].mean(),g.mean(),g.std()/max(n,1)**.5
R=[]
for casa in ('avg','b365','max'):
    O=np.nan_to_num(F[casa])
    for al in (0,.15,.3,.5,1):
        P=al*F['pm']+(1-al)*F['q'];E=P*O-1
        for e in (-1,-.03,0,.02,.04,.07,.1):
            for lo,hi in ((1.6,2.05),(1.7,2.1),(1.8,2.3),(1.9,2.5)):
                for pmin in (0,.5,.53,.56):
                    for me in ('todo','1x2','goles','local','visita'):
                        b=F['ok']&sane&(O>=lo)&(O<=hi)&(E>e)&(P>pmin)
                        if me=='1x2': b&=F['mer']<3
                        elif me=='goles': b&=F['mer']>2
                        elif me=='local': b&=F['mer']==0
                        elif me=='visita': b&=F['mer']==2
                        t=b&tr
                        if t.sum()<400: continue
                        R.append(((casa,al,e,lo,hi,pmin,me),ev(t,O),b))
print('reglas probadas',len(R))
f=lambda z:'n=%d acierto=%.1f%% cuota=%.2f balance=%+.1f±%.1f'%(z[0],z[1]*100,z[2],z[3]*100,z[4]*100)
for casa in ('avg','b365','max'):
    O=np.nan_to_num(F[casa]);C=[r for r in R if r[0][0]==casa and r[1][1]>.5]
    print('\n==',casa,'reglas con >50% en entrenamiento:',len(C),'| con ganancia:',sum(r[1][3]>0 for r in C))
    for nom,k in (('mejor balance',lambda r:r[1][3]),('más fiable',lambda r:r[1][3]/r[1][4])):
        print(' ',nom)
        for r in sorted(C,key=k,reverse=True)[:3]: print('   ',r[0],'\n      antes ',f(r[1]),'\n      después',f(ev(r[2]&te,O)))
# hándicap asiático
print('\n== hándicap asiático')
h=X[:,27];g=~np.isnan(X[:,27:32]).any(1)&(X[:,28]>1.6)&(X[:,29]>1.6);H=np.r_[X[g][:,36],1-X[g][:,36]-X[g][:,37]];PU=np.r_[X[g][:,37],X[g][:,37]];S=np.r_[X[g][:,0],X[g][:,0]]
IA=1/X[g][:,28:30];qa=IA/IA.sum(1,keepdims=True);Q=np.r_[qa[:,0],qa[:,1]];PW=np.r_[X[g][:,32],X[g][:,34]];PP=np.r_[X[g][:,33],X[g][:,35]]
for nom,c in (('avg',28),('max',30)):
    O=np.r_[X[g][:,c],X[g][:,c+1]];san=O<np.r_[X[g][:,28],X[g][:,29]]*1.25;G=H*(O-1)-(1-H-PU)
    for al in (0,.3,1):
        pw=al*PW/(1-PP).clip(.05)+(1-al)*Q;E=pw*O-1
        for e in (0,.02,.05):
            for t,z in (('antes',S<=7),('después',S>=8)):
                b=san&(E>e)&z
                if b.sum()>200: print(nom,al,e,t,'n=%d acierto=%.1f%% cuota=%.2f balance=%+.1f±%.1f'%(b.sum(),100*H[b].sum()/(1-PU[b]).sum(),O[b].mean(),100*G[b].mean(),100*G[b].std()/b.sum()**.5))
