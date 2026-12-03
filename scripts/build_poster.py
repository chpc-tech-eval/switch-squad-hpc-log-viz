"""Build the A0 poster and figures from saved SQL evidence; run from any directory."""
from pathlib import Path
import hashlib
import html
import json
import subprocess

import fitz
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd
from PIL import Image
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, toColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader


def main():
    from tempfile import TemporaryDirectory

    ROOT = Path(__file__).resolve().parents[1]
    OUT = ROOT / 'submission'
    ASSETS = ROOT / 'docs/assets'
    ASSETS.mkdir(parents=True, exist_ok=True)
    _temporary = TemporaryDirectory(prefix='switch-squad-poster-')
    WORK = Path(_temporary.name)
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT/'docs/evidence/analysis.json').read_text())
    days = pd.DataFrame(data['daily'])
    days['day'] = pd.to_datetime(days['day'])
    days['year'] = days['day'].dt.year
    for key in ['mean_reported_cpu_percent', 'mean_reported_running_node_percent', 'mean_running_jobs', 'mean_queued_jobs']:
        days[key] = pd.to_numeric(days[key])

    annual = []
    for year, g in days.groupby('year'):
        annual.append(dict(year=int(year), snapshots=int(g.samples.sum()), cpu_samples=int(g.cpu_samples.sum()),
            cpu=float((g.mean_reported_cpu_percent*g.cpu_samples).sum()/g.cpu_samples.sum()),
            running=float((g.mean_running_jobs*g.samples).sum()/g.samples.sum()),
            queued=float((g.mean_queued_jobs*g.samples).sum()/g.samples.sum()),
            nodes=float(g.mean_reported_running_node_percent.mean())))
    annual = pd.DataFrame(annual)
    patterns = pd.DataFrame(data['patterns'])
    weekday = {int(k):float((g.mean_reported_cpu_percent*g.cpu_samples).sum()/g.cpu_samples.sum())
               for k,g in patterns.groupby('iso_weekday')}
    hours = {int(k):float((g.mean_reported_cpu_percent*g.cpu_samples).sum()/g.cpu_samples.sum())
             for k,g in patterns.groupby('hour')}
    assert round(annual.set_index('year').loc[2023,'cpu'],2)==49.73
    assert round(annual.set_index('year').loc[2024,'cpu'],2)==87.11
    assert round(annual.set_index('year').loc[2025,'cpu'],2)==88.72
    assert round(weekday[4],2)==73.88 and round(weekday[7],2)==64.87
    assert round(hours[16],2)==73.32 and round(hours[7],2)==67.43
    qualifying = days[days.cpu_samples >= 200]
    peak = qualifying.loc[qualifying.mean_reported_cpu_percent.idxmax()]
    assert str(peak.day.date())=='2025-06-26' and int(peak.cpu_samples)==288
    week = [r for r in data['peak_windows'] if r['resolution']=='week' and r['rank']==1][0]
    assert week['start']=='2025-07-21 00:00:00' and week['cpu_samples']==2016
    assert round(week['mean_reported_cpu_percent'],2)==97.02
    assert data['summary'][0]['inconsistent_node_samples']==71157

    INK='#113c42'; GREEN='#147d6f'; GOLD='#d99a36'; MUTED='#4c666a'; LIGHT='#edf4f0'; RULE='#bacdc5'
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':17,'axes.labelcolor':INK,
                         'text.color':INK,'xtick.color':MUTED,'ytick.color':MUTED,
                         'axes.edgecolor':RULE,'axes.spines.top':False,'axes.spines.right':False,
                         'axes.spines.left':False,'axes.spines.bottom':False,
                         'pdf.fonttype':42,'savefig.facecolor':'white'})

    def finish_plot(fig, ax, name):
        ax.grid(axis='y',color=RULE,alpha=.5,linewidth=.7)
        ax.set_axisbelow(True)
        fig.savefig(WORK/(name+'.pdf'))
        fig.savefig(WORK/(name+'.png'),dpi=150)
        plt.close(fig)

    fig,ax=plt.subplots(figsize=(10.5,3.8))
    fig.subplots_adjust(left=.095,right=.97,bottom=.18,top=.80)
    x=annual.year.to_numpy()
    ax.plot(x,annual.cpu,color=GREEN,lw=3.2,marker='o',ms=6,label='Reported CPU: snapshot mean')
    ax.plot(x,annual.nodes,color=GOLD,lw=2.7,marker='s',ms=5,label='Running nodes: mean daily %')
    ax.set_ylim(0,104);ax.set_yticks([0,25,50,75,100]);ax.yaxis.set_major_formatter(PercentFormatter(100,decimals=0))
    ax.set_xticks(x);ax.set_xticklabels([str(v)+('*' if v in [2017,2025] else '') for v in x],fontsize=16)
    ax.tick_params(axis='both',length=0,pad=8)
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.025),ncol=1,frameon=False,fontsize=15.4,labelspacing=.35)
    for year in [2023,2024,2025]:
        v=float(annual.loc[annual.year==year,'cpu'].iloc[0])
        ax.annotate(f'{v:.2f}%',(year,v),xytext=(0,-24 if year==2023 else -26),textcoords='offset points',
                    ha='center',color=GREEN,fontsize=16,fontweight='bold')
    finish_plot(fig,ax,'cpu-node-trends')

    fig,ax=plt.subplots(figsize=(10.5,3.8))
    fig.subplots_adjust(left=.095,right=.98,bottom=.18,top=.84)
    ix=np.arange(len(x));width=.35
    ax.bar(ix-width/2,annual.running,width,color=GREEN,label='Running jobs')
    ax.bar(ix+width/2,annual.queued,width,color=GOLD,label='Queued jobs')
    ax.set_xticks(ix);ax.set_xticklabels([str(v)+('*' if v in [2017,2025] else '') for v in x],fontsize=16)
    ax.set_ylim(0,750);ax.set_yticks([0,250,500,750]);ax.tick_params(axis='both',length=0,pad=8)
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False,fontsize=16)
    ax.set_ylabel('Mean concurrent jobs',fontsize=17,labelpad=8)
    for year in [2023,2025]:
        i=list(x).index(year);v=float(annual.queued.iloc[i])
        ax.text(i+width/2,v+15,f'{v:.0f}',ha='center',fontsize=16,color=INK,fontweight='bold')
    finish_plot(fig,ax,'job-trends')

    fig,ax=plt.subplots(figsize=(10.5,3.35))
    fig.subplots_adjust(left=.09,right=.86,bottom=.26,top=.98)
    matrix=patterns.pivot(index='iso_weekday',columns='hour',values='mean_reported_cpu_percent').to_numpy()
    im=ax.imshow(matrix,aspect='auto',cmap='YlGnBu',vmin=50,vmax=85,interpolation='nearest')
    ax.set_yticks(range(7));ax.set_yticklabels(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],fontsize=17)
    ax.set_xticks(range(0,24,3));ax.set_xticklabels([f'{v:02d}:00' for v in range(0,24,3)],fontsize=16)
    ax.tick_params(length=0,pad=8)
    ax.set_xlabel('Source-clock hour (timezone unconfirmed)',fontsize=16,labelpad=9)
    cax=fig.add_axes([.885,.26,.023,.72]);cb=fig.colorbar(im,cax=cax,ticks=[50,60,70,80])
    cb.ax.set_ylabel('Mean reported CPU (%)',fontsize=15,labelpad=10);cb.outline.set_visible(False)
    fig.savefig(WORK/'weekly-patterns.pdf');fig.savefig(WORK/'weekly-patterns.png',dpi=150);plt.close(fig)

    MM=72/25.4;W=594*MM;H=841*MM;M=64;CW=W-2*M;GAP=38;COL=(CW-GAP)/2
    c=canvas.Canvas(str(WORK/'poster-layout.pdf'),pagesize=(W,H))
    c.setTitle('Switch Squad - HPC Cluster Log Pipeline with Time-Series Data and Visualization')
    c.setAuthor('Edwin Ngobeni; Jurry Tsoka; Tsholofelo Mokapu; Katleho Tsotetsi')
    c.setSubject('Tshwane University of Technology - revised SCC project poster')
    boxes=[]

    def p(text,x,y,w,size=22,leading=None,bold=False,color=INK,align=0,maxh=None):
        style=ParagraphStyle('p',fontName='Helvetica-Bold' if bold else 'Helvetica',fontSize=size,
                             leading=leading or size*1.27,textColor=toColor(color),alignment=align)
        para=Paragraph(text,style)
        _,h=para.wrap(w,H)
        if maxh is not None: assert h<=maxh+.01,(text[:70],h,maxh)
        assert x>=0 and x+w<=W+.01 and y>=0 and y+h<=H-18,(text[:50],x,y,w,h)
        para.drawOn(c,x,H-y-h);boxes.append((text,x,y,w,h))
        return h

    def rect(x,y,w,h,fill='white',stroke=None,r=10):
        c.setFillColor(toColor(fill));c.setStrokeColor(toColor(stroke or fill));c.setLineWidth(1)
        c.roundRect(x,H-y-h,w,h,r,fill=1,stroke=int(stroke is not None))

    def line(x1,y1,x2,y2,color=RULE,lw=1):
        c.setStrokeColor(HexColor(color));c.setLineWidth(lw);c.line(x1,H-y1,x2,H-y2)

    def heading(text,x,y,w,size=29):
        return p(text,x,y,w,size=size,bold=True,maxh=42)

    c.setFillColor(HexColor('#fafcf9'));c.rect(0,0,W,H,fill=1,stroke=0)
    p('SWITCH SQUAD  |  CHPC SCC 2026',M,60,850,size=21,bold=True,color=GREEN)
    p('Tshwane University of Technology',W-M-580,60,580,size=21,align=2,color=GREEN,bold=True)
    p('From historical HPC logs<br/>to evidence for capacity planning',M,105,CW,size=63,leading=70,bold=True,maxh=142)
    p('HPC Cluster Log Pipeline with Time-Series Data and Visualization',M,264,CW,size=27,leading=34,maxh=35)

    rect(M,319,CW,103,fill=LIGHT)
    for i,(number,label) in enumerate([('903,522','accepted cluster snapshots'),('70.97%','mean reported CPU'),('98.63%','peak daily mean, 288 values'),('2017-25','historical observation range')]):
        sx=M+i*CW/4+24
        p(number,sx,331,CW/4-40,size=42,bold=True,color=GREEN)
        p(label,sx,389,CW/4-40,size=20,maxh=27)

    LX=M;RX=552;RW=W-M-RX
    heading('01  Problem and objectives',LX,450,460)
    p('Raw PBS logs need consistent cleaning and storage before cluster activity can be compared.',LX,496,454,size=22,leading=28,maxh=84)
    yy=594
    for n,text in enumerate(['Clean and validate real PBS snapshots.','Store a time series for efficient SQL queries.','Analyse CPU trends and peaks; explore CPU, node use and job backlog interactively.'],1):
        p(str(n),LX,yy,26,size=22,bold=True,color=GREEN)
        hh=p(text,LX+35,yy,420,size=21,leading=27,maxh=82)
        yy+=hh+7
    assert yy<744,yy
    heading('02  Implementation and technology roles',RX,450,RW)
    steps=[('PBS archive','3,169 log files<br/>917,919 nonblank<br/>source rows'),
           ('Python / Pandas','Parse and validate<br/>Profile the data<br/>Write quality reports'),
           ('TimescaleDB','PostgreSQL storage<br/>Time-indexed rows<br/>Validated batch loads'),
           ('SQL analysis','CPU and node means<br/>Peak time windows<br/>Job-count trends'),
           ('Grafana','Date-range filter<br/>Hour/day/week view<br/>Explore results')]
    bgap=14;bw=(RW-4*bgap)/5
    for i,(title,body) in enumerate(steps):
        xx=RX+i*(bw+bgap)
        rect(xx,501,bw,155,fill=INK,r=9)
        p(title,xx+9,516,bw-18,size=21,bold=True,color='white',align=1,maxh=56)
        p(body,xx+8,560,bw-16,size=18.5,leading=24,color='#d3e7df',align=1,maxh=75)
        if i<4:
            line(xx+bw+2,579,xx+bw+bgap-2,579,GREEN,2)
            c.setFillColor(HexColor(GREEN));path=c.beginPath();path.moveTo(xx+bw+bgap-2,H-579);path.lineTo(xx+bw+bgap-8,H-575);path.lineTo(xx+bw+bgap-8,H-583);path.close();c.drawPath(path,fill=1,stroke=0)
    p('Linux containers and Docker Compose run the database and dashboard. Git records changes; pytest checks cleaning and ingestion.',RX,678,RW,size=22,leading=28,maxh=84)

    line(M,757,W-M,757,INK,2)
    heading('03  Findings from the historical data',M,784,CW,size=32)
    heading('CPU and node-use trends',M,850,COL,size=29)
    heading('Running jobs and queue backlog',M+COL+GAP,850,COL,size=29)
    charts=[('cpu-node-trends.pdf',(M,895,COL,275)),('job-trends.pdf',(M+COL+GAP,895,COL,275)),
            ('weekly-patterns.pdf',(M,1335,COL,245))]
    p('<b>CPU rose from 49.73% in 2023 to 87.11% in 2024 and 88.72% in 2025*.</b>',M,1183,COL,size=22,leading=28,maxh=58)
    p('CPU: available-snapshot means (894,438 values overall). Nodes: mean of observed daily percentages. *2017 starts 22 Jan; 2025 ends 3 Oct.',M,1245,COL,size=18,leading=23,maxh=69)
    p('<b>2025*: 648 queued and 477 running jobs on average.</b> The queue also grew in 2023, when reported CPU was lower.',M+COL+GAP,1183,COL,size=22,leading=28,maxh=84)
    p('Counts are snapshot-weighted occupancy/backlog measures, not completed-job throughput or individual waiting time.',M+COL+GAP,1270,COL,size=18,leading=23,maxh=47)

    heading('Weekday and source-clock patterns',M,1320,COL,size=28)
    # Move the heatmap below its heading while preserving room for the interpretation.
    charts[-1]=('weekly-patterns.pdf',(M,1365,COL,215))
    p('<b>Thursday: 73.88%; Sunday: 64.87%.</b> By clock hour, 16:00 averages 73.32%, versus 67.43% at 07:00. Cross-year means are descriptive, not forecasts.',M,1590,COL,size=21,leading=26,maxh=78)

    px=M+COL+GAP
    rect(px,1330,COL,332,fill=LIGHT)
    heading('Coverage-aware peak periods',px+22,1348,COL-44,size=28)
    half=(COL-64)/2
    p('98.63%',px+22,1402,half,size=43,bold=True,color=GREEN,maxh=58)
    p('26 June 2025<br/><b>Highest daily mean*</b><br/>288 CPU observations',px+22,1461,half,size=21,leading=27,maxh=82)
    p('97.02%',px+42+half,1402,half,size=43,bold=True,color=GREEN,maxh=58)
    p('Week of 21 July 2025<br/><b>Highest weekly mean</b><br/>2,016 CPU observations',px+42+half,1461,half,size=21,leading=27,maxh=82)
    p('*Daily ranking requires at least 200 CPU values. The hourly maximum, 129.27%, is anomalous and is not treated as hardware busy time.',px+22,1557,COL-44,size=18,leading=23,maxh=94)

    rect(M,1685,CW,126,fill=INK)
    p('What this means for capacity planning',M+23,1700,CW-46,size=28,bold=True,color='#bcdfcf',maxh=37)
    p('High reported CPU and queues in 2024-25 warrant review. In 2023, mean CPU was 49.73% with 599 jobs queued on average. Backlog alone cannot establish a CPU shortage: compare stable-capacity periods and check resource requests, node availability and scheduling before expansion.',M+23,1743,CW-46,size=21,leading=26,maxh=52,color='white')

    bottom=1837;bh=359;cgap=27;bcw=(CW-2*cgap)/3
    for i in range(3):rect(M+i*(bcw+cgap),bottom,bcw,bh,fill='white',stroke=RULE)
    bx=M+20;by=bottom+19;pw=bcw-40
    heading('Challenges and responses',bx,by,pw,size=27)
    yy=by+48
    for text in [
        '<b>Messy sources.</b> Standardise two formats, remove 12,489 duplicate rows and quarantine 937 conflicting timestamps.',
        '<b>Uncertain measurements.</b> Preserve 9,084 missing CPU values; flag 212 values above 100% and 71,157 inconsistent node-count snapshots.',
        '<b>Repeat imports.</b> Validate values and compare existing rows; a full repeat load inserted zero rows.'
    ]:
        yy+=p(text,bx,yy,pw,size=20,leading=25,maxh=110)+10
    assert yy<=bottom+bh-8,('challenges',yy,bottom+bh)
    bx=M+bcw+cgap+20;yy=by
    heading('Future work',bx,yy,pw,size=27);yy+=48
    for text in [
        '<b>Validate semantics.</b> Confirm CPU definitions, source timezone and capacity changes with operators.',
        '<b>Extend allocation data.</b> Collect node/job IDs, core and memory requests, and arrival/start/completion events.',
        '<b>Improve decisions.</b> Diagnose queue/CPU mismatches; test alerts and forecasts on comparable, well-covered periods.'
    ]:
        yy+=p(text,bx,yy,pw,size=20,leading=25,maxh=110)+10
    assert yy<=bottom+bh-8,('future',yy,bottom+bh)
    bx=M+2*(bcw+cgap)+20
    heading('Delivered and verified',bx,by,pw,size=27)
    img=ROOT/'submission/assets/dashboard-overview.png'
    iw,ih=Image.open(img).size
    imagew=pw;imageh=imagew*ih/iw
    if imageh>220:imageh=220;imagew=imageh*iw/ih
    c.drawImage(ImageReader(str(img)),bx+(pw-imagew)/2, H-(by+47)-imageh,width=imagew,height=imageh)
    p('Actual Grafana dashboard. <b>903,522 rows / 12 fields match CSV.</b> Recorded: 43 tests + 13 subtests; 36 query checks passed.',bx,by+47+imageh+13,pw,size=17,leading=21,maxh=63)

    line(M,2218,W-M,2218,INK,1.5)
    p('<b>Edwin Ngobeni</b>  |  <b>Jurry Tsoka</b>  |  <b>Tsholofelo Mokapu</b>  |  <b>Katleho Tsotetsi</b>',M,2235,CW,size=22,leading=27,maxh=28)
    url='https://github.com/chpc-tech-eval/switch-squad-hpc-log-viz'
    p('Source and implementation: '+url,M,2274,CW,size=18,leading=23,maxh=24)
    c.linkURL(url,(M,H-2300,W-M,H-2271),relative=0,thickness=0)
    p('Evidence: docs/evidence/analysis.json and validation records; docs/analysis.md. Repository revision: 60b15c6.',M,2306,CW,size=16,leading=20,maxh=21)
    for i,(at,ax,ay,aw,ah) in enumerate(boxes):
        for bt,bx,by,bw,bh in boxes[i+1:]:
            overlap_x=min(ax+aw,bx+bw)-max(ax,bx)
            overlap_y=min(ay+ah,by+bh)-max(ay,by)
            assert overlap_x<=.1 or overlap_y<=.1,('overlapping text',at[:45],bt[:45])
    c.save()

    poster=fitz.open(WORK/'poster-layout.pdf')
    for name,(x,y,w,h) in charts:
        plot=fitz.open(WORK/name)
        poster[0].show_pdf_page(fitz.Rect(x,y,x+w,y+h),plot,0,keep_proportion=True)
        plot.close()
    # The layout coordinates are scaled onto an explicit A0 portrait page.
    a0=fitz.open()
    page=a0.new_page(width=841*MM,height=1189*MM)
    page.show_pdf_page(page.rect,poster,0,keep_proportion=True)
    page.insert_link({'kind':fitz.LINK_URI,'from':fitz.Rect(90,3200,2250,3280),'uri':url})
    poster.close()
    poster=a0
    poster.set_metadata({'title':'Switch Squad — HPC Log Pipeline — A0 Poster',
                         'author':'Edwin Ngobeni; Jurry Tsoka; Tsholofelo Mokapu; Katleho Tsotetsi',
                         'subject':'Tshwane University of Technology — SCC 2026'})
    W,H=841*MM,1189*MM
    target=OUT/'poster.pdf'
    poster.save(target,garbage=4,deflate=True);poster.close()
    reader=PdfReader(target)
    assert len(reader.pages)==1
    text=reader.pages[0].extract_text()
    for phrase in ['Problem and objectives','Implementation and technology roles','Future work','Challenges and responses',
                   'capacity planning','49.73%','87.11%','88.72%','73.88%','64.87%','98.63%','97.02%',
                   'Edwin Ngobeni','Jurry Tsoka','Tsholofelo Mokapu','Katleho Tsotetsi']:
        assert phrase in text,phrase
    assert abs(float(reader.pages[0].mediabox.width)-W)<.02
    assert abs(float(reader.pages[0].mediabox.height)-H)<.02
    audit={'repo_revision':'60b15c6c22cf073108a84289a90db3c82d1c37a4','annual':annual.to_dict(orient='records'),
           'weekday_cpu':weekday,'hour_cpu':hours,'peak_day':str(peak.day.date()),'peak_week':week,
           'pages':1,'size_points':[W,H],'bytes':target.stat().st_size,'text_word_count':len(text.split())}
    (ROOT/'docs/evidence/poster-analysis.json').write_text(json.dumps(audit,indent=2)+'\n')
    print(json.dumps({k:v for k,v in audit.items() if k in ['pages','size_points','bytes','text_word_count']},indent=2))
    print(str(target))

    for name in ['cpu-node-trends','job-trends','weekly-patterns']:
        for suffix in ['png','pdf']:
            import shutil
            shutil.copy2(WORK/(name+'.'+suffix),ASSETS/(name+'.'+suffix))
    _temporary.cleanup()


if __name__ == "__main__":
    main()
