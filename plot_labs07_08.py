import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pathlib import Path
p=Path('lab_07');data=pd.read_csv(p/'benchmark.csv')
for col, label in [('comparisons','Сравнения символов'),('seconds','Время, с')]:
    fig,ax=plt.subplots(1,2,figsize=(10,4))
    for a,(name,group) in zip(ax,data.groupby('text')):
        for alg,g in group.groupby('algorithm'):
            a.plot(g.pattern_length,g[col],marker='o',label=alg)
        a.set(title=name,xlabel='Длина шаблона',ylabel=label,yscale='log',xticks=[4,16,64])
        a.legend(fontsize=8);a.grid(alpha=.25)
    fig.tight_layout();fig.savefig(p/(col+'.svg'));plt.close(fig)
p=Path('lab_08');data=pd.read_csv(p/'chains.csv')
fig,ax=plt.subplots(1,2,figsize=(10,4))
for a,(name,g) in zip(ax,data.groupby('hash')):
    a.bar(g.chain_length,g.buckets);a.set(title=name,xlabel='Длина цепочки',ylabel='Число бакетов')
fig.tight_layout();fig.savefig(p/'chains.svg');plt.close(fig)
data=pd.read_csv(p/'benchmark.csv')
fig,axs=plt.subplots(1,3,figsize=(12,4))
for a,op in zip(axs,['get','update','insert']):
    for name in ['table','dict']:
        a.plot(data.alpha,data[f'{name}_{op}_us'],marker='o',label=name)
    a.set(title=op,xlabel='α',ylabel='мкс / операция',yscale='log')
    a.legend();a.grid(alpha=.25)
fig.tight_layout();fig.savefig(p/'time.svg')
