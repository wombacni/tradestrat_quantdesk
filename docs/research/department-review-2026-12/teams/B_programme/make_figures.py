import csv,json,os
h=os.path.dirname(os.path.abspath(__file__)); F=[]
def add(label,value,unit,source,note=''): F.append(dict(label=label,value=value,unit=unit,source=source,note=note))
for r in csv.DictReader(open(h+'/chart_programme.csv')):
    src=f"record:docs/research/next-level/results/{r['id']}/RESULT.md"
    for k,l in [('dev_sharpe','development Sharpe'),('locked_sharpe','locked Sharpe'),('lo','locked CI low'),('hi','locked CI high'),('double_cost','locked Sharpe at double cost'),('double_cost_dev','development Sharpe at double cost'),('dsr','deflated Sharpe, own trials')]:
        if r[k]=='': continue
        s=src
        if k=='double_cost' and 'computed' in r['note']: s='computed:double_cost.py'
        add(f"{r['id']}: {l}",r[k],'ratio',s,r['note'])
for x in json.load(open(h+'/power_sim.json')):
    for k in ['TierA','TierA_or_B','paper_gate']:
        add(f"P({k}) | S={x['S']}, {x['label']}, dev {x['dev']}y",x[k],'%','computed:power_sim.py','exploratory synthetic, upper bound')
v='record:docs/research/next-level/bench/VALIDATION.md'
add('Project calibration: Tier A at true Sharpe 0.5, 15y',16.0,'%',v); add('Project calibration: Tier A at true Sharpe 0.8, 15y',58.8,'%',v)
add('Benjamini-Hochberg rejections',7,'of 13','record:docs/research/next-level/results/programme_bh.json')
add('Ideas with positive dev Sharpe that were lower in locked period',10,'of 10','computed:programme_table.py')
add('Median locked/development Sharpe (positive-dev ideas)',0.73,'ratio','computed:programme_table.py')
for g,n,a,m,t in [('stock level',15,3,-0.4,0),('ETF/index/futures',14,7,0.4,2),('combined books',2,2,2.1,1)]:
    s='computed:patterns.py'
    add(f'Older strategies, {g}: count',n,'n',s); add(f'Older strategies, {g}: alpha>0',a,'n',s); add(f'Older strategies, {g}: median alpha',m,'%/y',s); add(f'Older strategies, {g}: alpha t>=1.5',t,'n',s)
add('tsy_eom non-US pooled t (needed 1.5)',1.15,'t','record:docs/research/next-level/results/tsy_eom/RESULT.md','3.6 without Swiss contract, information only')
add('multi_premium alpha t vs 60/40 (needed 2.0)',1.75,'t','record:docs/research/next-level/results/multi_premium/RESULT.md')
json.dump(F,open(h+'/figures.json','w'),indent=1); print(len(F))
