import csv,glob,numpy as np
from datetime import datetime
from concurrent.futures import ProcessPoolExecutor
from modelo import *
L='E0 E1 E2 E3 SC0 SP1 SP2 I1 I2 D1 D2 F1 F2 N1 B1 P1 T1 G1'.split();SS=[f'{y:02d}{y+1:02d}' for y in range(15,27)]
def f(x,*ks):
    for k in ks:
        try:
            v=float(x.get(k) or '')
            if v==v: return v
        except ValueError: pass
    return np.nan
def liga(l):
    ms=[]
    for s in SS:
        for x in csv.DictReader(open(f'datos/fd-{s}-{l}.csv',encoding='utf-8-sig',errors='replace')):
            if not x.get('HomeTeam') or not x.get('FTHG'): continue
            d=x['Date'];d=datetime.strptime(d,'%d/%m/%Y' if len(d)==10 else '%d/%m/%y').date()
            av=[f(x,'Avg'+k,'BbAv'+k) for k in 'HDA'];ou=[f(x,'Avg'+k,'BbAv'+k) for k in ('>2.5','<2.5')]
            cq=[f(x,'AvgC'+k,'PSC'+k) for k in 'HDA']+[f(x,'AvgC'+k,'Avg'+k,'BbAv'+k) for k in ('>2.5','<2.5')]
            ms.append(dict(s=s,d=d,h=x['HomeTeam'],a=x['AwayTeam'],hg=int(float(x['FTHG'])),ag=int(float(x['FTAG'])),hx=np.nan,ax=np.nan,hst=f(x,'HST'),ast=f(x,'AST'),o=av,ou=ou,cq=cq,
             mx=[f(x,'Max'+k,'BbMx'+k) for k in ('H','D','A','>2.5','<2.5')],b3=[f(x,'B365'+k) for k in ('H','D','A','>2.5','<2.5')],ps=[f(x,'PS'+k) for k in 'HDA'],
             ah=[f(x,'AHh','BbAHh'),f(x,'AvgAHH','BbAvAHH'),f(x,'AvgAHA','BbAvAHA'),f(x,'MaxAHH','BbMxAHH'),f(x,'MaxAHA','BbMxAHA')]))
    ms.sort(key=lambda m:m['d']);goles_mercado(ms);out=[];ult=None;D=np.array([m['d'].toordinal() for m in ms])
    for i,m in enumerate(ms):
        if m['s']=='1516': continue
        if ult is None or (m['d']-ult).days>=5:
            j=np.searchsorted(D,m['d'].toordinal());j0=np.searchsorted(D,m['d'].toordinal()-420);fi=ajustar(ms[j0:j],m['d'],**CFG);ult=m['d']
        a,b=lambdas(fi,m['h'],m['a']);r=(a/b)**.55;g=(a*b)**.5;M=matriz(g*r,g/r);p=p1x2(M);o=M[S>2].sum()
        h=m['ah'][0];K=np.arange(11);df=K[:,None]-K+(h if h==h else 0);lin=[df-.25,df+.25] if (h==h and abs(h*4)%2==1) else [df,df]
        ev=lambda sg:[sum(M[(sg*x)>1e-9].sum() for x in lin)/2,sum(M[abs(x)<1e-9].sum() for x in lin)/2]
        rd=m['hg']-m['ag']+(h if h==h else 0);rl=[rd-.25,rd+.25] if (h==h and abs(h*4)%2==1) else [rd,rd]
        out.append([SS.index(m['s']),L.index(l),*p,o,1-o,*m['o'],*m['ou'],*m['mx'],*m['b3'],*m['ps'],m['hg'],m['ag'],*m['ah'],*ev(1),*ev(-1),sum(x>1e-9 for x in rl)/2,sum(abs(x)<1e-9 for x in rl)/2,*m['cq']])
    return out
if __name__=='__main__':
    with ProcessPoolExecutor() as p: X=np.array(sum(p.map(liga,L),[]),float)
    np.save('X2.npy',X);print(X.shape,np.isnan(X).mean(0).round(2))
