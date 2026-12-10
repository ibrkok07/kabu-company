def g(a,b): return (a/b-1)*100
def per_pt(p): return 8 if p<15 else 6 if p<20 else 4 if p<25 else 2 if p<30 else 0
def peg_pt(x,growth):
    if growth<=0: return 0
    return 8 if x<0.5 else 6 if x<1 else 3 if x<1.5 else 1
def g_pt(gs):
    if any(x<0 for x in gs): return 0
    if any(x<10 for x in gs): return 2
    n=sum(x>=25 for x in gs); return {4:8,3:7,2:5}.get(n,4)
T=0.7
print("=== 東海カーボン")
sp25=(5153-547); adj25=20078-sp25*T; sh25=213.496; e25=adj25/sh25
sp26_9m=3013-837; adj26=22000-sp26_9m*T; sh26=22000/108.73; e26=adj26/sh26
print("FY25 特別損益純額",sp25,"調整後純利益",round(adj25,1),"EPS",round(e25,2))
print("FY26 9M特別損益純額",sp26_9m,"調整後純利益予想",round(adj26,1),"株数",round(sh26,3),"EPS",round(e26,2))
gs=[g(386000,322960),g(35000,25850),g(34300,26312),g(adj26,adj25)]
print("① 伸び",[round(x,1) for x in gs],"点",g_pt(gs))
# Q3 alone
q3s=(3013-1461)-(837-621); q3p=(5244-1057)-(197-84)
n26=16259-7235; n25=16129-8415
a26=n26-q3s*T; a25=n25-q3p*T
q=[g(273674-173728,237336-158076),g(27507-15102,20832-13670),g(26148-14845,20592-13587),g(a26,a25)]
print("Q3単独 特別損益",q3s,q3p,"純利益",n26,n25,"調整後",round(a26,1),round(a25,1),"② 伸び",[round(x,1) for x in q],"点",g_pt(q))
print("③",round(26148/34300*100,1))
px=1565.5; P=px/e26; gr=g(e26,e25); print("④PER",round(P,2),per_pt(P),"⑤成長",round(gr,1),"PEG",round(P/gr,3),peg_pt(P/gr,gr))
print("税負担率 9M26",round(8673/28323*100,1),"FY25",round(7644/30918*100,1),"純/経常 9M26",round(16259/26148*100,1),"FY25",round(20078/26312*100,1),"予想",round(22000/34300*100,1))
print("非支配 9M26",3390,"9M25",2350)
print("=== シャノン")
fy=dict(s=3208.384,o=120.747,r=64.994,n=-27.673); m9=dict(s=2097.405,o=0.098,r=-58.021,n=-148.087)
c12={k:v*12/14 for k,v in fy.items()}; print("14→12",{k:round(v,1) for k,v in c12.items()})
m5={k:fy[k]-m9[k] for k in fy}; c3={k:v*3/5 for k,v in m5.items()}
print("5か月",{k:round(v,1) for k,v in m5.items()},"→3か月",{k:round(v,1) for k,v in c3.items()})
q3=dict(s=2186.596-1441.664,o=470.400-311.661,r=469.949-310.619,n=545.643-396.353)
print("26/7-9",{k:round(v,1) for k,v in q3.items()})
# adjusted net Q3: DTA benefit 11.384 in Q3; prior 5 months: 事業譲渡益15.008 (2025/8-12)
aq3=q3['n']-11.384; ap=(m5['n']-15.008*T)*3/5
gq=[g(q3['s'],c3['s']),g(q3['o'],c3['o']),g(q3['r'],c3['r']),g(aq3,ap)]
print("② 伸び(純利益は調整後)",[round(x,1) for x in gq],"点",g_pt(gq))
ga=[g(3000,c12['s']),g(500,c12['o']),g(498,c12['r'])]
print("① 伸び(売上・営業・経常)",[round(x,1) for x in ga],"点(売上が10%未満で2)")
e_now=498*T/5.925946; e_prev=64.994*T/5.339466*12/14
print("経常×0.7法 EPS今期",round(e_now,2),"前期(12か月換算)",round(e_prev,2),"成長",round(g(e_now,e_prev),1))
adj_prev=(-27.673+(61.446-15.008)*T); e_prev2=adj_prev/5.339466*12/14; adj_now=600-130.722; e_now2=adj_now/5.925946
print("調整後純利益法 前期",round(adj_prev,1),"EPS",round(e_prev2,2),"今期",round(adj_now,1),"EPS",round(e_now2,2))
for e,ep in [(e_now,e_prev),(58.9,7.40),(e_now2,e_prev2)]:
    P=491/e; gr=g(e,ep); print(" PER",round(P,2),per_pt(P),"成長",round(gr,0),"PEG",round(P/gr,4),peg_pt(P/gr,gr))
print("③",round(469.949/498*100,1))
print("=== セプテーニ")
adj25=3491.390+(958.050+135)*T; sh25=3491.390/16.83; e25=adj25/sh25
gain_q4=890+760; one9=(176+326.140)*T; adj26=6800-gain_q4-one9; sh26=6800/33.11; e26=adj26/sh26
print("FY25 調整後",round(adj25,1),"株数",round(sh25,2),"EPS",round(e25,2))
print("FY26 調整後(既知分のみ)",round(adj26,1),"株数",round(sh26,2),"EPS",round(e26,2))
px=483.0
for lab,e in [("既知分のみ",e26),("参考:Q4一時費用を差額850百万円と仮定し除外",(adj26+850)/sh26)]:
    P=px/e; gr=g(e,e25); print(lab,"EPS",round(e,2),"PER",round(P,2),per_pt(P),"成長",round(gr,1),"PEG",round(P/gr,3),peg_pt(P/gr,gr))
print("① 純利益調整後伸び",round(g(adj26,adj25),1),"売上",round(g(33300,30309),1),"NonGAAP営業",round(g(5400,4414),1))
