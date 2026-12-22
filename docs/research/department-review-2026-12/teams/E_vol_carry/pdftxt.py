import fitz,sys
t='\n'.join(p.get_text() for p in fitz.open(sys.argv[1]));import re
t=re.sub(r'\s+',' ',t);print(len(t));print(t[1500:7500])
for k in ['nformation ratio','2010','VIX futures','CBOE|Cboe']:
    for m in list(re.finditer(k,t))[:7]: print('##',k,':',t[max(0,m.start()-170):m.end()+200])
