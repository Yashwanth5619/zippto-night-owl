import json, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.units import cm
from xml.sax.saxutils import escape
A=json.load(open('outputs/answers.json')); E=json.load(open('outputs/experiment.json')); S=json.load(open('outputs/scenarios.json'))
ss=getSampleStyleSheet(); B=ss['BodyText']; B.fontSize=9; B.leading=11.5
small=ss['Code']; small.fontSize=6.5; small.leading=8
H=lambda t:Paragraph(t,ss['Heading2']); P=lambda t:Paragraph(t,B); L=lambda xs:[Paragraph(x,B,bulletText='•') for x in xs]
def T(rows,w=None,head=True):
    t=Table([[Paragraph(str(c),B) for c in r] for r in rows],colWidths=w,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.lightgrey if head else colors.white),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
def doc(name,story): SimpleDocTemplate(name,leftMargin=1.6*cm,rightMargin=1.6*cm,topMargin=1.2*cm,bottomMargin=1.2*cm).build(story)

memo=[Paragraph('CFO memo: Zippto Night Owl',ss['Title']),
P('<b>Decision:</b> Do not continue night delivery as it runs today. (1) End the free-delivery waiver now and charge Rs 25 at night. (2) Keep nights in Bengaluru and Mumbai. (3) In Gurugram and Hyderabad, run 2 night stores instead of 4 for 4 weeks; close nights there if margin per night order is not positive.'),
H('Evidence'),
T([['1. Nights lose money today','Night margin is <b>Rs -21.52</b> per order against Rs +97.17 by day, about Rs 6.3 lakh lost in 8 weeks. Negative in all 4 cities: Hyderabad -52.14, Gurugram -50.65, Mumbai -9.41, Bengaluru -1.77. Before store cost nights earn Rs +48.71, so the problem is too few orders per store-night.'],
['2. Free delivery does not pay','Night orders per user rose 14.9% (95% CI about 10% to 19%), but the weekly lift fell from +37% in week 1 to 0% in week 8. Total variable margin per user fell Rs 7.47 (CI -13.77 to -1.16).'],
['3. No sign of a wider habit','Night conversion did not move (21.5% vs 21.2%, p=0.38), nor did day orders per user (p=0.28). Customers who ordered at night placed 3.44 day orders, the same as those who did not. 85.7% of night customers did order at night twice or more, so a core of repeat night users exists.']],[4*cm,13.6*cm],head=False),
H('What the plan is worth (estimate, per 8 weeks)'),
T([['Option','Night margin'],['As run today','Rs -6.3 lakh'],['Charge Rs 25 to all, same stores','Rs -3.7 lakh'],['Recommended plan','about Rs +1.5 lakh']],[10*cm,7.6*cm]),
H('Risks'),*L(['The 2-store figure <b>assumes no orders are lost</b>. Longer distances may cut demand, slow delivery and raise rider cost. The 4-week test must measure this.',
'Paid-delivery demand is taken from the control group, who may behave differently once nobody gets free delivery.',
'Mumbai is only at break-even (Rs -0.74) with 4 stores; review it monthly. About 37 orders per store-night are needed.',
'Night refund rate is higher (2.72% vs 1.81%) and is not deducted above; deducting full refunds makes night margin Rs -34.44.',
'8 weeks of data cannot show long-run retention or seasonality.'])]
import copy; doc('docs/CFO_memo.pdf',copy.deepcopy(memo))

w=E['weekly']; x=[r['week'] for r in w]
plt.figure(figsize=(7,2.6)); plt.errorbar(x,[r['lift'] for r in w],yerr=[[r['lift']-r['lift_lo'] for r in w],[r['lift_hi']-r['lift'] for r in w]],marker='o',capsize=3); plt.axhline(0,c='grey'); plt.title('Free-delivery lift in night orders per user, by week (%, 95% CI)'); plt.tight_layout(); plt.savefig('outputs/novelty.png',dpi=180)

def fmt(v): return (f'{v:,.4f}' if abs(v)<1 else f'{v:,.2f}') if isinstance(v,float) else (f'{v:,}' if isinstance(v,int) and not isinstance(v,bool) else v)
def res(n):
    out=[]
    for r in A[n]['result']:
        out.append(', '.join(f"{'night' if v else 'day'}" if k=='night' else f'{k}={fmt(v)}' for k,v in r.items()))
    return '<br/>'.join(out)
s=[Paragraph('Zippto Night Owl: analysis report',ss['Title']),
P('<b>Answer:</b> late-night orders lose money (Rs -21.52 per order since launch) although they are positive before the night store cost. Free delivery adds night orders at first, but the lift disappears by week 8.'),
H('M1. Data quality'),
T([['Issue','Rows affected','Fix'],['UTC and IST timestamps mixed (legacy_pos ends in Z)','102,224 raw rows','Add 5h30 to convert to IST, before any night or date logic'],
['City spelling variants (Bombay, BLR, Gurgaon, Hyd, case, trailing spaces)','102,359 raw rows','Mapped to 4 cities'],
['Duplicate rows (1,133 exact; 2,569 differing only in city or timezone format)','3,702','One row per order_id + status'],
['Test orders (is_test, customer C_TEST_QA, GMV Rs 1)','900 after de-duplication (917 raw)','Removed'],
['Refunds are negative rows with id &lt;order_id&gt;-R','10,128 raw; 10,005 after de-duplication','Joined to the original order, dated by the original order'],
['Cancelled orders (not an error)','8,661 after cleaning','Excluded from delivered metrics']],[7.6*cm,4*cm,6*cm]),
Spacer(1,6),T([['Stage','Rows'],['Raw','340,249'],['After standardising and de-duplication','336,547'],['After removing test orders','335,647'],['Delivered orders (analysis table)','316,981']],[9*cm,4*cm]),
P('Checks passed: no store/city mismatch; every refund matches a delivered order; duplicates agree on amounts and times.'),
H('M2. Unit economics'),
P('CM = 22% x (GMV - discount) + delivery fee - rider cost by IST hour - Rs 7 packaging - night store cost. Store cost = 16 night stores x 56 nights x Rs 2,300 = Rs 20.6 lakh, spread over night orders within each city. All 896 store-nights had at least one order. Refunds are not deducted (sensitivity: night -24.36 if 22% of refunds is lost, -34.44 if all).')]
import pandas as pd
o=pd.read_parquet('data/orders_clean.parquet'); o=o[o.since_launch]
pv=o.pivot_table(index='hour_band',columns='city',values='cm'); tot=o.groupby('hour_band').cm.mean()
s+=[T([['CM per order (Rs)',*pv.columns,'All']]+[[i,*[f'{v:.1f}' for v in pv.loc[i]],f'{tot[i]:.1f}'] for i in pv.index],[4*cm]+[2.7*cm]*5),
P('<b>Night orders are not margin-positive</b> in any city. Break-even is about 37 orders per store-night at full delivery fee; Bengaluru averages 45, Mumbai 40, Gurugram 23, Hyderabad 23.'),
H('M3. The 12 questions')]
for n in A: s+=[KeepTogether([P(f"<b>Q{n}. {escape(A[n]['title'])}</b><br/><font color='darkblue'>{res(n)}</font>"),Preformatted(__import__('textwrap').fill(A[n]['sql'],115,replace_whitespace=False,drop_whitespace=False),small)])]
b=E['balance']
s+=[H('M4. Experiment: free delivery vs control'),
P(f"Groups: {E['n_free']:,} free, {E['n_ctrl']:,} control. Sample-ratio test p={E['srm_p']:.2f}; city mix p={E['city_p']:.2f}; pre-launch orders per user p={b['pre_orders']['p']:.2f} and pre-launch spend p={b['pre_gmv']['p']:.2f}."),
P(f"<b>Two small imbalances:</b> pre-launch active share {100*b['pre_active']['free']:.1f}% vs {100*b['pre_active']['control']:.1f}% (p={b['pre_active']['p']:.4f}) and signup tenure differs by 3 days (p={b['tenure_days']['p']:.3f}). Adjusting for both plus prior orders and city barely changes the results: night orders per user +{S['adj_night_orders']['diff']:.3f}, total variable margin per user Rs {S['adj_margin']['diff']:.2f} (CI {S['adj_margin']['lo']:.2f} to {S['adj_margin']['hi']:.2f})."),
T([['Metric (since launch)','Free','Control','Difference (95% CI)','p']]+[[k,f"{v['free']:.3f}",f"{v['control']:.3f}",f"{v['diff']:.3f} ({v['lo']:.3f} to {v['hi']:.3f})",f"{v['p']:.4f}"] for k,v in E['effects'].items()],[6*cm,2.1*cm,2.1*cm,5.6*cm,1.8*cm]),
P('Per-order metrics use user-clustered (delta method) errors. Variable margin excludes the fixed store cost. p-values are not corrected for multiple tests.'),
Spacer(1,6),Image('outputs/novelty.png',17*cm,6.3*cm),
P(f"<b>Novelty effect:</b> yes. Lift falls about {abs(E['slope']):.1f} points per week (p={E['slope_p']:.3f}), so the 8-week average of 14.9% overstates the lasting effect."),
H('Bonus 1. Do night users order more by day?'),
P('No. Night adopters placed 3.44 day orders each since launch, non-adopters 3.44 (before launch 3.45 vs 3.40). This comparison is observational; the randomised comparison of day orders also shows no significant effect (p=0.28).'),
H('Bonus 2. 4-week night demand forecast'),
P(f"Linear trend on the last 4 weeks. On a 2-week holdout its error was {E['backtest']['trend4']:.1f}% against {E['backtest']['mean4']:.1f}% for a 4-week average. It assumes the current offer and store set; holidays are not modelled, so treat it as rough."),
T([['Week starting','Bengaluru','Gurugram','Hyderabad','Mumbai','Total']]+[[k,*[f'{int(v[c]):,}' for c in ['Bengaluru','Gurugram','Hyderabad','Mumbai','Total']]] for k,v in E['forecast'].items()]),
H('M5. Dashboard'),P('Streamlit app (app.py): orders, GMV, AOV, margin per order, repeat rate, on-time %; filters for week, city, hour band and experiment group; drill-down city to store to order. The live link is in the repository README.'),
H('M7. AI judgment'),
P('<b>Where AI helped:</b> an AI assistant (Claude) profiled the data, wrote the SQL, statistics, dashboard and this report.'),
P('<b>How it was checked:</b> row counts reconciled at each cleaning step; refund-to-order match tested; store and city consistency tested; dashboard night filter reproduces Q4, Q5, Q6 and Q8; experiment effect re-estimated with covariate adjustment.'),
P('<b>Where it was wrong:</b> its first profiling script matched refunds to orders on order_id directly. All 10,005 refunds came out unmatched and the refund-to-order comparison was empty, because refund ids carry a -R suffix. Left unfixed, refunds would have been dropped from net GMV (Q2) and refund rate (Q9). The join now strips the suffix, and the unmatched count is 0.')]
s+=[PageBreak(),*memo]
doc('docs/Zippto_Night_Owl_report.pdf',s)
