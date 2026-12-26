"""Builds report.pdf from the files in outputs/. Run after build.py, experiment.py, extras.py."""
import re
from pathlib import Path
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt, pandas as pd
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
here=Path(__file__).parent; out=here/'outputs'; sqldir=here/'sql' if (here/'sql').exists() else here; R=lambda f: pd.read_csv(out/f)
d='/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('D',d+'DejaVuSans.ttf')); pdfmetrics.registerFont(TTFont('DB',d+'DejaVuSans-Bold.ttf'))
pdfmetrics.registerFontFamily('D',normal='D',bold='DB',italic='D',boldItalic='DB')
S=getSampleStyleSheet()
for n in ['Normal','Title','Heading1','Heading2','Heading3','Bullet']: S[n].fontName='DB' if n[0] in 'TH' else 'D'
S['Normal'].fontSize=10; S['Normal'].leading=14; S['Bullet'].fontSize=10; S['Bullet'].leading=14
S['Heading1'].fontSize=15; S['Heading2'].fontSize=12; S['Title'].fontSize=15
P=lambda t,s='Normal':Paragraph(t,S[s]); H=lambda t:P(t,'Heading2'); B=lambda t:Paragraph(t,S['Bullet'],bulletText='•')
small=S['Normal'].clone('small',fontSize=8,leading=10)
def T(rows,widths=None):
    t=Table([[Paragraph(str(c),small) for c in r] for r in rows],colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8e8e8')),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
def frame(df,dec=2,widths=None):
    return T([list(df.columns)]+[[f'{v:,.{dec}f}' if isinstance(v,float) else v for v in r] for r in df.astype(object).values.tolist()],widths)
story=[P('CFO memo: Zippto midnight delivery','Title'),P('Data: 28 Sep to 22 Nov 2026 (8 weeks), cleaned delivered orders.'),
H('Decision'),P('<b>Do not continue night delivery in its current form.</b> (1) End free delivery now and charge ₹25. (2) Cut night stores from 16 to 10: Bengaluru 3, Mumbai 3, Gurugram 2, Hyderabad 2. (3) Review after 6 weeks and close night delivery in any city whose contribution after refunds is below zero. If you will not accept the demand risk below, close night delivery: that removes the loss with certainty.'),
H('Evidence'),
B('<b>Nights lose money today.</b> Night contribution is −₹21.52 per order against +₹97.17 by day, about −₹6.3 lakh over 8 weeks. Before store cost a night order earns ₹48.71; 16 stores at ₹2,300 a night cost ₹70 per order. All four cities are negative: Hyderabad −₹52, Gurugram −₹51, Mumbai −₹9, Bengaluru −₹2.'),
B('<b>Free delivery does not buy a lasting habit.</b> Its lift in night orders was +37% in launch week 1 and 0% (95% CI −7% to +7%) in week 8. The 8-week average, +15%, overstates what lasts. It cut contribution per night order from ₹62 to ₹37, and contribution per assigned user by ₹7.5 (95% CI ₹1.2 to ₹13.8).'),
B('<b>No sign that nights build daytime habit.</b> Free delivery did not measurably change day orders (+1.0%, p = 0.28). Night users placed 3.45 day orders each in the 8 weeks before launch and 3.44 after. Only about 30% of week-1 night users order at night in any later week.'),
H('What the 10-store plan is worth'),P('At the last 4 weeks\' demand and a ₹25 fee, 4-week night profit would be about +₹2.1 lakh before refunds and +₹0.3 lakh after deducting refunds in full. This <b>assumes every order moves to a remaining store</b>. It breaks even if up to 25% of orders are lost before refunds, but only about 4% after refunds.'),
H('Risks'),
B('Demand may not transfer: the data has no delivery distances, so this is untested.'),
B('Busier stores may deliver late or need more riders.'),
B('The ₹25 price effect rests on the late weeks of one experiment; the fee was never tested on everyone at once.'),
B('Day-order evidence covers 8 weeks. A slower loyalty effect would not show yet.'),PageBreak()]
# answers
sql=(sqldir/'02_questions.sql').read_text(); parts=re.split(r'(?m)^-- (Q\d+)\n',sql)[1:]
ans=['316,981','Bengaluru ₹32,123,772; Mumbai ₹29,164,027; Gurugram ₹17,017,373; Hyderabad ₹16,815,853','16.89%','Night ₹475.08; day ₹575.30','Night 80.31%; day 66.58%','Night −₹21.52; day ₹97.17 (refunds not deducted)','Hyderabad (−₹52.14)','85.72% (of 8,968 night customers)','Night 2.719%; day 1.810%','3,702','102,224','Free 0.7467; control 0.6501; lift +14.85%']
story+=[P('1. The 12 questions','Heading1'),P('SQLite syntax. The queries run on the tables built by sql/01_clean.sql.'),Spacer(1,6)]
for (q,s),a in zip(zip(parts[::2],parts[1::2]),ans):
    story+=[KeepTogether([P(f'<b>{q}. {a}</b>'),Preformatted(s.strip(),S['Code'].clone('c',fontName='Courier',fontSize=7,leading=8.5,leftIndent=6),maxLineLength=108,splitChars=' ,',newLineChars='    '),Spacer(1,8)])]
dq=R('data_quality.csv')
story+=[PageBreak(),P('2. Data quality','Heading1'),frame(dq,0,[350,90]),Spacer(1,8),
T([['Issue','Fix'],['Duplicate rows','Identical after standardising time and city; keep one (3,702 removed)'],['City spellings (Bombay, BLR, Gurgaon, Hyd, lower case, trailing space)','Mapped to four names; checked against each store\'s city'],['UTC and IST mixed','legacy_pos is UTC: add 5h30. app is already IST. Done before any night or launch filter'],['Refunds as negative rows (order_id-R)','Summed onto the original order and dated to it; never counted as orders'],['Test orders (is_test, ₹1)','Removed after de-duplication'],['Cancelled orders','Excluded']],[200,260]),
H('Choices that affect the numbers'),
B('Net revenue = 22% × (GMV − discount) + delivery fee, as in cost_sheet.json. Refunds are not deducted in Q6. Deducting the full refunded GMV (conservative) gives night −₹34.4 and day ₹86.8.'),
B('Night store cost: 16 stores × 56 nights × ₹2,300 = ₹20.6 lakh, built from a store-by-night calendar. No store-night was empty. It is spread evenly over each store-night\'s orders.'),
PageBreak(),P('3. Unit economics by city and hour band (since launch, ₹ per order)','Heading1')]
u=R('unit_economics_city_band.csv')[['city','band','orders','net_revenue','rider','packaging','store','cm_per_order','cm_after_full_refund']]
u.columns=['City','Band','Orders','Net rev.','Rider','Pack','Store','Margin','After refunds']
story+=[frame(u),Spacer(1,8),P('<b>Night orders are not margin-positive.</b> They are positive before the store cost and negative after it. Day bands are all strongly positive.'),
PageBreak(),P('4. Experiment: free delivery vs control','Heading1'),
P('42,000 users assigned on 28 Sep: 21,098 free, 20,902 control. No sample ratio mismatch (p = 0.34). Night fee: ₹0 free, ₹25 control; day fee ₹15 for both.'),
H('Randomisation balance')]
bal=R('exp_balance.csv')[['metric','control','free','diff','p']]
story+=[frame(bal,3,[180,70,70,70,60]),P('Two small but significant gaps: share who ordered before launch (+1.1 points) and tenure (3 days). Pre-launch orders, GMV and margin are balanced, and adjusting for pre-launch values (CUPED) barely moves the results.'),H('Effects per assigned user, 8 weeks (₹ where money)')]
ef=R('exp_effects.csv')[['metric','control','free','diff','lo','hi','p']]; ef['p']=ef.p.map(lambda p:'<0.001' if p<.001 else f'{p:.3f}'); ef.columns=['Metric','Control','Free','Diff','CI low','CI high','p']
story+=[frame(ef,3,[145,55,55,55,55,55,45]),P('Welch intervals for per-user metrics; user-level bootstrap (2,000 resamples) for AOV and margin per order. p-values are not corrected for multiple tests. Night store cost is fixed, so it is left out of the arm comparison. "cm" excludes store cost.')]
w=R('exp_weekly.csv')
fig,ax=plt.subplots(figsize=(7,2.8)); ax.errorbar(w.launch_week,w.lift_pct,yerr=[w.lift_pct-w.lift_lo,w.lift_hi-w.lift_pct],marker='o',capsize=3); ax.axhline(0,color='grey',lw=1); ax.set_xlabel('Week since launch'); ax.set_ylabel('Lift in night orders (%)'); fig.tight_layout(); fig.savefig(out/'novelty.png',dpi=200)
story+=[PageBreak(),H('Novelty effect'),Image(str(out/'novelty.png'),width=460,height=184),P('The lift decays strongly (difference in per-user weekly slopes, p < 0.001). Weeks 5–8 range from 0% to 12%.'),H('By city (per user; exploratory)')]
story+=[frame(R('exp_city.csv'),3),PageBreak(),P('5. Break-even and run-rate','Heading1'),P('Last 4 weeks, control-group behaviour (₹25 fee) scaled to all users. Break-even is night orders per store-night.')]
rr=R('runrate.csv')[['city','orders_per_store_night','breakeven','profit_4wk','profit_4wk_after_refunds']]; rr.columns=['City','Orders / store-night','Break-even','4-week profit, 16 stores','After refunds']
story+=[frame(rr,0),H('Bonus: 4-week night demand forecast (orders per week)'),frame(R('forecast_weekly.csv'),0),Spacer(1,4),
P('Last 4 weeks\' average by city × weekday factor, so weekly totals are flat. It assumes the current policy (half of users free) and 16 stores. Holdout error on the last 2 weeks (MAPE, daily): '+', '.join(f'{r.city} {r.mape_pct:.1f}%' for r in R('forecast_backtest_mape.csv').itertuples())+'.'),
H('Bonus: do night users order more in the day?')]
a=R('adopters.csv'); a['adopter']=a.adopter.map({True:'Night users',False:'Others'}); a.columns=['Group','Day orders per user, 8 wks before','8 wks after']
story+=[frame(a),P('No. Night users self-selected, so this is descriptive; the randomised comparison in section 4 agrees.'),
H('6. AI judgment'),
B('<b>Where AI helped:</b> Claude (AI) profiled the data, wrote the SQL, analysis, dashboard and this report draft.'),
B('<b>How it was checked:</b> all 12 answers were recomputed separately in pandas from the raw files, taking city from the store ID; they matched. Dashboard margin figures match the SQL. The second calculation was also AI-written, so it does not test the definitions.'),
B('<b>Where it was wrong:</b> its first refund check reported all 10,128 refund rows as orphans, because it did not strip the "-R" suffix from order_id. It also loaded rider cost as text; SQL silently converted it, and the error only surfaced when pandas failed. Both were fixed.')]
SimpleDocTemplate(str(here/'report.pdf'),pagesize=A4,topMargin=40,bottomMargin=40,leftMargin=50,rightMargin=50).build(story)
