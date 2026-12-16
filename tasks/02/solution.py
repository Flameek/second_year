"""ДЗ 2: высота и глубина BST из ЛР 5, итеративные измерения."""
from pathlib import Path
import sys, random, csv, math, statistics, time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'lab_05'))
from bst import BST

def metrics(root):
    if root is None: return -1,0.,0
    stack=[(root,0)]; h=total=n=0
    while stack:
        node,d=stack.pop(); h=max(h,d); total+=d; n+=1
        if node.left: stack.append((node.left,d+1))
        if node.right: stack.append((node.right,d+1))
    return h,total/n,n

def inorder(root):
    stack=[]; out=[]
    while root or stack:
        while root: stack.append(root); root=root.left
        root=stack.pop();out.append(root.key);root=root.right
    return out

def build(keys):
    t=BST()
    for x in keys: t.insert(x)
    assert inorder(t.root)==sorted(set(keys))
    return t

def main():
    assert metrics(None)==(-1,0.,0)
    assert metrics(build([5]).root)==(0,0.,1)
    rng=random.Random(69)
    with (HERE/'benchmark.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['n','order','height','mean_depth','log2_n','search_us'])
        for n in (100,300,1000,3000,10000):
            keys=list(range(1,n+1))
            mixed=keys[:];rng.shuffle(mixed)
            for name,seq in [('random',mixed),('ordered',keys)]:
                t=build(seq); h,d,count=metrics(t.root)
                assert count==n
                if name=='ordered': assert h==n-1 and d==(n-1)/2
                probes=[rng.choice(keys) for _ in range(100)]
                def run(): 
                    for x in probes: assert t.search(x)
                run();times=[]
                for _ in range(5):
                    start=time.perf_counter();run();times.append((time.perf_counter()-start)*1e6/len(probes))
                w.writerow([n,name,h,d,math.log2(n),statistics.median(times)])
    print('Проверки пустого, единичного, цепочки и in-order: OK')
if __name__=='__main__': main()
