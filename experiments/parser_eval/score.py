"""Score saved trees against GUM: original Parseval over gold EDUs, by relation and genre.
Reddit documents are left out: GUM's public release replaces their words with underscores, so a parser sees nothing.

    python score.py GUM_DIR OUT_DIR score.json
"""
import json,re,glob,sys,collections
G,OUT,DEST=sys.argv[1:4]
def gold(path):
    s=open(path).read()
    toks=re.findall(r'\(text _!.*?_!\)|\(|\)|[^\s()]+',s,re.S); pos=0
    def node():
        nonlocal pos
        pos+=1; typ=toks[pos]; pos+=1; n={'typ':typ,'ch':[]}
        while toks[pos]!=')':
            if toks[pos].startswith('(text'): pos+=1; continue
            if toks[pos]=='(':
                if toks[pos+1] in('span','leaf','rel2par'):
                    k=toks[pos+1]; v=[]; pos+=2
                    while toks[pos]!=')': v.append(toks[pos]); pos+=1
                    pos+=1; n[k]=v
                else: n['ch'].append(node())
            else: pos+=1
        pos+=1; return n
    r=node(); out={}
    def walk(n):
        sp=(int(n['leaf'][0]),)*2 if isinstance(n.get('leaf'),list) else tuple(map(int,n['span']))
        if n['ch']:
            a,b=n['ch']; A,B=walk(a),walk(b)
            nuc=a['typ'][0]+b['typ'][0]
            rel=(b if nuc=='NS' else a)['rel2par'][0] if nuc!='NN' else a['rel2par'][0]
            out[(A[0],B[1])]=(A[1],nuc,rel)
        return sp
    walk(r); return out
def pred(t):
    out={}
    def w(x):
        if isinstance(x,int): return (x,x)
        a,b=w(x['ch'][0]),w(x['ch'][1]); out[(a[0],b[1])]=(a[1],x['nuc'],x['rel']); return (a[0],b[1])
    w(t); return out
T=collections.Counter(); per={}; rels=collections.defaultdict(collections.Counter); conf=collections.Counter()
for f in sorted(glob.glob(OUT+'/*.json')):
    d=json.load(open(f)); n=f.split('/')[-1][:-5]
    if 'gold_seg' not in d or '_reddit_' in n: continue
    g=gold(f'{G}/rst/lisp_binary/{n}.dis'); p=pred(d['gold_seg']['tree'])
    c=collections.Counter(); c['g']=len(g); c['p']=len(p)
    for k,(s,nu,r) in g.items():
        co='same-unit' if r.startswith('same') else r.split('-')[0]; rels[co]['g']+=1
        if k in p:
            c['S']+=1; ps,pn,pr=p[k]; okN=pn==nu; okR=pr==co
            c['N']+=okN; c['R']+=okR; c['F']+=okN and okR; rels[co]['hit']+=okR; conf[(co,pr)]+=1
    for k,v in p.items(): rels[v[2]]['p']+=1
    m=max(b for a,b in g); c['RB']=sum((i,m) in g for i in range(1,m))
    per[n]=c; T+=c
print('docs',len(per),'nodes',T['g']); print({k:round(T[k]/T['g'],3) for k in 'SNRF'},'right-branching S',round(T['RB']/T['g'],3))
gen=collections.defaultdict(collections.Counter)
for n,c in per.items(): gen[n.split('_')[1]]+=c
for k,c in gen.items(): print(k,{x:round(c[x]/c['g'],2) for x in 'SNRF'})
print('rel P/R/F1 (span must match)')
rows={}
for r,c in sorted(rels.items(),key=lambda x:-x[1]['g']):
    P=c['hit']/max(c['p'],1);R=c['hit']/max(c['g'],1); rows[r]=(c['g'],round(P,2),round(R,2),round(2*P*R/max(P+R,1e-9),2)); print(r,rows[r])
json.dump({'docs':len(per),'nodes':T['g'],'scores':{k:T[k]/T['g'] for k in 'SNRF'},'right_branching_S':T['RB']/T['g'],'genre':{k:{x:c[x]/c['g'] for x in 'SNRF'} for k,c in gen.items()},'relations':rows,'confusions_given_span':[[*k,v] for k,v in conf.most_common() if k[0]!=k[1]][:25],'failed':[f.split('/')[-1][:-5] for f in glob.glob(OUT+'/*.json') if 'gold_seg' not in json.load(open(f))]},open(DEST,'w'),indent=1)
