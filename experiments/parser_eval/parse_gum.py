"""Parse GUM test documents over their gold EDUs with isanlp-rst and save the trees.

    python parse_gum.py GUM_DIR OUT_DIR SHARD SHARDS      (needs isanlp-rst 3.2.2; about 2 GB a process)
"""
import sys,re,json,time,os
import torch; torch.set_num_threads(1)
G,OUT,sh,n=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
docs=[];on=False
for l in open(f'{G}/splits.md'):
    if l.startswith('## '): on=l.strip()=='## test'
    m=re.search(r'(GUM_\w+)',l)
    if on and m: docs.append(m.group(1))
docs=[d for d in docs if os.path.exists(f'{G}/rst/lisp_binary/{d}.dis')][sh::n]
from isanlp_rst.parser import Parser
p=Parser(hf_model_name='tchewik/isanlp_rst_v3',hf_model_version='gumrrg',cuda_device=-1)
def tree(u,leaves):
    if u.left is None:
        leaves.append(u.text); return len(leaves)
    a=tree(u.left,leaves); b=tree(u.right,leaves)
    return {'rel':u.relation,'nuc':u.nuclearity,'ch':[a,b]}
os.makedirs(OUT,exist_ok=True)
for d in docs:
    f=f'{OUT}/{d}.json'
    if os.path.exists(f): continue
    s=open(f'{G}/rst/lisp_binary/{d}.dis').read()
    ed=[x.strip() for x in re.findall(r'\(text _!(.*?)_!\)',s,re.S)]
    t=time.time(); r={}
    try:
        L=[]; r['gold_seg']={'tree':tree(p.from_edus(ed)['rst'][0],L),'n':len(L),'gold_n':len(ed)}
    except Exception as e: r['gold_seg_error']=repr(e)[:200]
    r['sec']=time.time()-t; json.dump(r,open(f,'w')); print(d,len(ed),round(r['sec'],1),r.get('gold_seg_error',''),flush=True)
