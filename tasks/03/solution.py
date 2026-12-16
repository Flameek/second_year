"""ДЗ 3: частоты, окна и поиск сигнатур в синтетическом журнале."""
from pathlib import Path
import sys,csv,json,random,statistics,time
from datetime import datetime
from collections import Counter
from bisect import bisect_left
import importlib.util
HERE=Path(__file__).resolve().parent
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
gen=module('gen',HERE.parent/'teacher/generate_data.py')
ht=module('ht',HERE.parents[1]/'lab_08/lab08-hash-table-completed.py')
search=module('search',HERE.parents[1]/'lab_07/lab07-substring-search-completed.py')
# Параметры выбраны до чтения файла-ответа; преподавательские значения не предоставлены.
THRESHOLD=30
TYPES=('login','net_conn','exec')
PATTERNS=tuple(details for sig in gen.SIGNATURES for _,details in sig['steps'])

def read_log(path):
    with path.open() as f:
        return [(datetime.fromisoformat(r['timestamp']).timestamp(),r['process'],r['event_type'],r['details']) for r in csv.DictReader(f,delimiter=';')]

def frequencies(rows):
    t=ht.HashTable()
    for _,p,e,_ in rows:
        key=p+'\x1f'+e;t.put(key,t.get(key,0)+1)
    return t

def windows(rows,etype,threshold=THRESHOLD):
    selected=[(t,i) for i,(t,p,e,d) in enumerate(rows) if e==etype]
    j=left=0;out=[]
    for i,(t,_) in enumerate(selected):
        while left<i and selected[left][0]<t: left+=1
        j=max(j,i)
        while j<len(selected) and selected[j][0]<t+10: j+=1
        if j-left>threshold: out.append((t,t+10,j-left,left,j))
    return out,selected

def signatures(rows):
    return [(i,p,j) for i,(_,_,_,d) in enumerate(rows) for p in PATTERNS for j in search.kmp_search(d,p)[0]]

def burst_lines(rows):
    result=set(); info=[]
    for typ in TYPES:
        wins,sel=windows(rows,typ)
        # объединяем перекрывающиеся интервалы индексов, избегая повторного обхода
        end=0
        for t,stop,n,a,b in wins:
            info.append((typ,t,stop,n))
            result.update(i for _,i in sel[max(a,end):b]);end=max(end,b)
    return result,info

def bench(fn, rows):
    fn(rows);times=[]
    for _ in range(5):
        t=time.perf_counter();fn(rows);times.append(time.perf_counter()-t)
    return statistics.median(times)
def main():
    data=HERE/'data';data.mkdir(exist_ok=True)
    gen.generate_logs(data,69)
    rows=read_log(data/'logs_events.csv')
    assert all(a[0]<=b[0] for a,b in zip(rows,rows[1:]))
    f=frequencies(rows);ht.check_invariants(f)
    assert {k:v for bucket in f._buckets for k,v in bucket}==Counter(p+'\x1f'+e for _,p,e,_ in rows)
    small=rows[:500]
    for typ in TYPES:
        actual,_=windows(small,typ,2)
        ts=[t for t,_,e,_ in small if e==typ]
        expected=[(t,t+10,sum(t<=s<t+10 for s in ts)) for t in ts]
        assert [x[:3] for x in actual]==[x for x in expected if x[2]>2]
    assert search.kmp_search('aaaa','aa')[0]==[0,1,2]
    sigs=signatures(rows)
    assert sigs==[(i,p,j) for i,(_,_,_,d) in enumerate(rows) for p in PATTERNS for j in search.reference_occurrences(d,p)]
    burst,info=burst_lines(rows);found=burst|{i for i,_,_ in sigs}
    # Ответ открываем только после завершения работы детектора и сверки с эталонами.
    answer=json.loads((data/'logs_answers.json').read_text())
    truth={i for b in answer['bursts'] for i in range(b['start_index'],b['end_index']+1)}|{i for s in answer['signatures'] for i in s['indices']}
    tp=len(truth&found);fp=len(found-truth);fn=len(truth-found)
    result={'rows':len(rows),'tp':tp,'fp':fp,'fn':fn,'precision':tp/max(1,len(found)),'recall':tp/max(1,len(truth)),'windows':len(info),'signature_hits':len(sigs),'false_positive_indices':sorted(found-truth),'false_negative_indices':sorted(truth-found)}
    (HERE/'metrics.json').write_text(json.dumps(result,indent=2))
    with (HERE/'detections.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['row','burst','signature']);w.writerows((i,i in burst,i in {x[0] for x in sigs}) for i in sorted(found))
    with (HERE/'windows.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['type','start','end','count']);w.writerows(info)
    with (HERE/'benchmark.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['n','frequencies_s','windows_s','signatures_s'])
        for n in (1000,10000,len(rows)):
            subset=rows[:n];w.writerow([len(subset),bench(frequencies,subset),bench(burst_lines,subset),bench(signatures,subset)])
    print('Counter, инварианты, наивные окна, str.find: OK');print(result)
if __name__=='__main__': main()
