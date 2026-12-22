import numpy as np, itertools, json
X=np.load('X2.npy');N=len(X)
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
O=np.nan_to_num(F['max']);P=.15*F['pm']+.85*F['q'];C=X[:,38:43].ravel();MM=np.repeat(np.arange(N)[:,None],5,1).ravel()
f=lambda b,o:(lambda g:'n=%5d acierto=%.1f%% cuota=%.2f balance=%+.1f ±%.1f'%(len(g),100*F['W'][b].mean(),o[b].mean(),100*g.mean(),100*g.std()/max(1,len(g))**.5))(np.where(F['W'][b]>0,o[b]-1,-1.))
base=F['ok']&(P*O-1>0)&(O>=1.6)&(O<=2.05)&(P>.5)
r=base&sane
print('REGLA',f(r,O));A=np.nan_to_num(F['avg']);print('mismas apuestas a cuota media',f(r,A))
B=np.nan_to_num(F['b365']);k=r&(B>1);print('mismas apuestas en Bet365   ',f(k,B))
for s in range(1,12): print(' temp',2015+s,f(r&(F['sea']==s),O),'| cuota media',f(r&(F['sea']==s),A)[-14:])
print('por límite max/media')
for z in (1.05,1.08,1.12,1.2): 
    for t,l in ((F['sea']<=7,'antes'),(F['sea']>=8,'después')): print('  <',z,l,f(base&(O<A*z)&t,O))
c=r&(C>1);fc=np.zeros(len(O))
Q=X[:,38:43];g=(Q>1).all(1);Q=np.where(Q>1,Q,2.);qc=np.c_[power(1/Q[:,:3]),power(1/Q[:,3:])].ravel();g=np.repeat(g,5)
for t,l in ((F['sea']<=7,'antes'),(F['sea']>=8,'después')):
    b=r&g&t;v=qc[b]*O[b]-1;print('valor frente al cierre',l,len(v),'%+.2f%% ±%.2f'%(100*v.mean(),100*v.std()/len(v)**.5))
print('por tipo, después');[print('  ',n,f(r&(F['sea']>=8)&(F['mer']==i),O)) for i,n in enumerate(('local','empate','visita','+2,5','-2,5')) if (r&(F['sea']>=8)&(F['mer']==i)).sum()>5]
# una sola casa: Bet365 con la misma idea
for e in (-.03,-.02,-.01,0,.01):
    for t,l in ((F['sea']<=7,'antes'),(F['sea']>=8,'después')):
        b=F['ok']&(B>=1.6)&(B<=2.05)&(P>.5)&(P*B-1>e)&(B<A*1.2)&t;print('solo Bet365 ventaja>',e,l,f(b,B))
h=X[:,27:32];q=~np.isnan(h).any(1);print('hándicap cuotas medias >2.6:',[(2015+s,int((q&(X[:,0]==s)&(h[:,1:3].max(1)>2.6)).sum())) for s in range(1,12)])
