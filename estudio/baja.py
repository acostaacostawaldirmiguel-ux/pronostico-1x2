import subprocess,os
from concurrent.futures import ThreadPoolExecutor as T
L='E0 E1 E2 E3 SC0 SP1 SP2 I1 I2 D1 D2 F1 F2 N1 B1 P1 T1 G1'.split(); S=[f'{y:02d}{y+1:02d}' for y in range(15,27)]
def g(a):
    s,l=a;f=f'datos/fd-{s}-{l}.csv'
    if os.path.exists(f): return 0
    r=subprocess.run(['curl','-fsSL','--retry','2','-m','40','-o',f+'.t',f'https://www.football-data.co.uk/mmz4281/{s}/{l}.csv'],capture_output=True)
    if r.returncode==0: os.replace(f+'.t',f)
    return r.returncode
with T(8) as p: r=list(p.map(g,[(s,l) for s in S for l in L]))
print('fallos',sum(x!=0 for x in r),'de',len(r))
