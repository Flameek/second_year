"""ДЗ 4: точный косинусный поиск и LSH с цепочечной таблицей."""
from pathlib import Path
import importlib.util, numpy as np, csv, json, statistics, time, sys
HERE=Path(__file__).resolve().parent
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
gen=module('gen',HERE.parent/'teacher/generate_data.py')
ht=module('ht',HERE.parents[1]/'lab_08/lab08-hash-table-completed.py')

def normalize(a):
    norms=np.linalg.norm(a,axis=-1,keepdims=True)
    if np.any(norms==0): raise ValueError('zero vector')
    return a/norms

def top(q,base,k,candidates=None):
    ids=np.arange(len(base)) if candidates is None else np.asarray(candidates,dtype=int)
    if not len(ids) or k<=0:return []
    scores=base[ids]@q
    order=np.lexsort((ids,-scores))[:k]
    return ids[order].tolist()

def sign(v,planes):
    bits=(planes@v>=0)
    return sum(int(bit)<<i for i,bit in enumerate(bits))

def index(base,planes):
    table=ht.HashTable(capacity=1024)
    for i,v in enumerate(base):
        key=str(sign(v,planes));bucket=table.get(key)
        if bucket is None: table.put(key,[i])
        else: bucket.append(i)
    ht.check_invariants(table)
    return table

def recall(a,b):return len(set(a)&set(b))/len(a) if a else 0.

def load(path):
    with path.open() as f:
        rd=csv.reader(f);next(rd);rows=list(rd)
    return [r[0] for r in rows],normalize(np.asarray([r[1:] for r in rows],dtype=float))

def bench(fn,queries):
    fn(queries[0]);ts=[]
    for _ in range(5):
        t=time.perf_counter()
        for q in queries:fn(q)
        ts.append((time.perf_counter()-t)/len(queries)*1e3)
    return statistics.median(ts)
def main():
    rng=np.random.default_rng(69)
    assert top(np.array([1.,0.]),np.array([[1.,0.]]),10)==[0]
    assert top(np.array([1.,0.]),np.empty((0,2)),10)==[]
    for _ in range(200):
        b=normalize(rng.normal(size=(25,5)));q=normalize(rng.normal(size=5))
        assert top(q,b,10)==sorted(range(len(b)),key=lambda i:(-float(np.dot(q,b[i])),i))[:10]
    data=HERE/'data';data.mkdir(exist_ok=True);gen.generate_embeddings(data,69)
    rid,queries=load(data/'embeddings_resumes.csv');vid,base=load(data/'embeddings_vacancies.csv')
    exact=[top(q,base,10) for q in queries]
    gt=json.loads((data/'embeddings_ground_truth.json').read_text())['matches']
    relevance=statistics.mean(sum(vid[j] in set(gt[r]) for j in ans)/len(ans) for r,ans in zip(rid,exact))
    planes=rng.normal(size=(16,base.shape[1]))
    with (HERE/'benchmark.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['method','m','build_ms','query_ms','recall_at_10','mean_candidates','cluster_precision'])
        w.writerow(['exact',0,0,bench(lambda q:top(q,base,10),queries),1,len(base),relevance])
        for m in (4,8,12,16):
            p=planes[:m];t=time.perf_counter();table=index(base,p);build=(time.perf_counter()-t)*1e3
            def candidates(q):return table.get(str(sign(q,p)),[])
            def run(q):return top(q,base,10,candidates(q))
            ans=[run(q) for q in queries]
            assert all(set(a)<=set(candidates(q)) for a,q in zip(ans,queries))
            assert all(sign(2*q,p)==sign(q,p) for q in queries[:50])
            w.writerow(['LSH',m,build,bench(run,queries),statistics.mean(recall(a,b) for a,b in zip(exact,ans)),statistics.mean(len(candidates(q)) for q in queries),statistics.mean(sum(vid[j] in set(gt[r]) for j in a)/len(a) if a else 0 for r,a in zip(rid,ans))])
    print('200 случайных сверок, границы, инварианты, масштаб: OK; запросов:',len(queries))
if __name__=='__main__': main()
