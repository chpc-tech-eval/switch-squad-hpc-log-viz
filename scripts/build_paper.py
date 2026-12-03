"""Build the four-page technical paper and editable Markdown from saved evidence."""
from pathlib import Path
import hashlib
import html
import json
import re
import subprocess

import fitz
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd
from pypdf import PdfReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.colors import HexColor
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Table, TableStyle, PageBreak, Spacer, Flowable


def main():
    from tempfile import TemporaryDirectory

    ROOT=Path(__file__).resolve().parents[1]
    OUT=ROOT/'submission'
    ASSETS=ROOT/'docs/assets'
    ASSETS.mkdir(parents=True,exist_ok=True)
    _temporary=TemporaryDirectory(prefix='switch-squad-paper-')
    WORK=Path(_temporary.name)
    EVIDENCE=ROOT/'docs/evidence/analysis.json'
    data=json.loads(EVIDENCE.read_text(encoding='utf-8'))
    REV='60b15c6c22cf073108a84289a90db3c82d1c37a4'
    NAMES=['Edwin Ngobeni','Jurry Tsoka','Tsholofelo Mokapu','Katleho Tsotetsi']
    URL='https://github.com/chpc-tech-eval/switch-squad-hpc-log-viz'
    INK='#113c42';GREEN='#147d6f';GOLD='#d99a36';MUTED='#50646a';RULE='#b6c9c1'
    mm=72/25.4

    days=pd.DataFrame(data['daily']);days['day']=pd.to_datetime(days.day);days['year']=days.day.dt.year
    for k in ['mean_reported_cpu_percent','mean_reported_running_node_percent','mean_running_jobs','mean_queued_jobs']:
        days[k]=pd.to_numeric(days[k])
    annual=[]
    for year,g in days.groupby('year'):
        annual.append({'year':int(year),'cpu':float((g.mean_reported_cpu_percent*g.cpu_samples).sum()/g.cpu_samples.sum()),
                       'nodes':float(g.mean_reported_running_node_percent.mean()),
                       'running':float((g.mean_running_jobs*g.samples).sum()/g.samples.sum()),
                       'queued':float((g.mean_queued_jobs*g.samples).sum()/g.samples.sum()),
                       'cpu_samples':int(g.cpu_samples.sum())})
    annual=pd.DataFrame(annual)
    assert annual.cpu_samples.sum()==894438
    assert round(annual.set_index('year').loc[2023,'cpu'],2)==49.73
    assert round(annual.set_index('year').loc[2024,'cpu'],2)==87.11
    assert round(annual.set_index('year').loc[2025,'cpu'],2)==88.72
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8.5,'text.color':INK,'axes.labelcolor':INK,
                         'xtick.color':MUTED,'ytick.color':MUTED,'axes.edgecolor':RULE,
                         'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
                         'axes.spines.bottom':False,'pdf.fonttype':42})
    fig,axes=plt.subplots(1,2,figsize=(7.02,2.42))
    fig.subplots_adjust(left=.065,right=.985,bottom=.23,top=.76,wspace=.31)
    years=annual.year.to_numpy();ax=axes[0]
    ax.plot(years,annual.cpu,color=GREEN,lw=1.7,marker='o',ms=3,label='CPU: snapshot mean')
    ax.plot(years,annual.nodes,color=GOLD,lw=1.5,marker='s',ms=2.7,label='Running nodes: daily mean')
    ax.set_ylim(0,105);ax.set_yticks([0,25,50,75,100]);ax.yaxis.set_major_formatter(PercentFormatter(100,decimals=0))
    ax.set_xticks(years[::2]);ax.set_xticklabels(['2017*','2019','2021','2023','2025*'],fontsize=8)
    ax.set_title('(a) Reported CPU and node use',fontsize=9,pad=25)
    ax.legend(loc='lower left',bbox_to_anchor=(-.02,1.005),frameon=False,fontsize=7.2,ncol=1,labelspacing=.15)
    ax=axes[1];ix=np.arange(9)
    ax.bar(ix-.18,annual.running,.36,color=GREEN,label='Running')
    ax.bar(ix+.18,annual.queued,.36,color=GOLD,label='Queued')
    ax.set_ylim(0,750);ax.set_yticks([0,250,500,750]);ax.set_ylabel('Mean concurrent jobs',fontsize=8.2)
    ax.set_xticks(ix[::2]);ax.set_xticklabels(['2017*','2019','2021','2023','2025*'],fontsize=8)
    ax.set_title('(b) Job occupancy and backlog',fontsize=9,pad=25)
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=2,frameon=False,fontsize=7.5)
    for ax in axes:
        ax.grid(axis='y',color=RULE,alpha=.6,lw=.5);ax.set_axisbelow(True);ax.tick_params(length=0,pad=3)
    fig.savefig(WORK/'annual-trends.pdf');plt.close(fig)

    pat=pd.DataFrame(data['patterns']);matrix=pat.pivot(index='iso_weekday',columns='hour',values='mean_reported_cpu_percent').to_numpy()
    fig,ax=plt.subplots(figsize=(7.02,1.48))
    fig.subplots_adjust(left=.07,right=.86,bottom=.25,top=.98)
    im=ax.imshow(matrix,aspect='auto',cmap='YlGnBu',vmin=50,vmax=85,interpolation='nearest')
    ax.set_yticks(range(7));ax.set_yticklabels(['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],fontsize=8)
    ax.set_xticks(range(0,24,3));ax.set_xticklabels([f'{h:02d}:00' for h in range(0,24,3)],fontsize=8)
    ax.tick_params(length=0,pad=3);ax.set_xlabel('Source-clock hour (timezone unconfirmed)',fontsize=8,labelpad=4)
    cbax=fig.add_axes([.887,.25,.016,.73]);cb=fig.colorbar(im,cax=cbax,ticks=[50,60,70,80])
    cb.ax.tick_params(labelsize=7.5,length=0);cb.ax.set_ylabel('CPU (%)',fontsize=7.3,labelpad=5);cb.outline.set_visible(False)
    fig.savefig(WORK/'weekday-hour.pdf');plt.close(fig)

    styles={
     'body':ParagraphStyle('body',fontName='Times-Roman',fontSize=10.8,leading=14,spaceAfter=6,textColor=HexColor('#172c31')),
     'title':ParagraphStyle('title',fontName='Helvetica-Bold',fontSize=19,leading=23,spaceAfter=9,textColor=HexColor(INK)),
     'authors':ParagraphStyle('authors',fontName='Helvetica',fontSize=10,leading=13,spaceAfter=4,textColor=HexColor(INK)),
     'affiliation':ParagraphStyle('affiliation',fontName='Helvetica',fontSize=10,leading=13,spaceAfter=11,textColor=HexColor(MUTED)),
     'h1':ParagraphStyle('h1',fontName='Helvetica-Bold',fontSize=12.4,leading=16,spaceBefore=8,spaceAfter=5,keepWithNext=True,textColor=HexColor(INK)),
     'h2':ParagraphStyle('h2',fontName='Helvetica-Bold',fontSize=10.8,leading=14,spaceBefore=6,spaceAfter=4,keepWithNext=True,textColor=HexColor(INK)),
     'abstract':ParagraphStyle('abstract',fontName='Times-Roman',fontSize=10.6,leading=13.7,spaceAfter=8,textColor=HexColor('#172c31')),
     'caption':ParagraphStyle('caption',fontName='Helvetica',fontSize=8.6,leading=11.3,spaceAfter=6,textColor=HexColor(MUTED)),
     'table':ParagraphStyle('table',fontName='Helvetica',fontSize=9.1,leading=11.6,textColor=HexColor(INK)),
     'th':ParagraphStyle('th',fontName='Helvetica-Bold',fontSize=9.1,leading=11.6,textColor=HexColor(INK)),
     'ref':ParagraphStyle('ref',fontName='Times-Roman',fontSize=9,leading=11.5,spaceAfter=4,textColor=HexColor('#172c31')),
     'equation':ParagraphStyle('eq',fontName='Helvetica',fontSize=10,leading=14,spaceBefore=1,spaceAfter=7,textColor=HexColor(INK)),
    }
    PAGE_W,PAGE_H=A4;LM=46;RM=46;TOP=42;BOT=44;WIDTH=PAGE_W-LM-RM
    figures=[];blocks=[]
    def block(kind,text='',**kwargs):
        d=dict(kind=kind,text=text,**kwargs);blocks.append(d);return d
    def para(text,kind='body'):return block(kind,text)
    def table(rows,ratios):return block('table',rows=rows,ratios=ratios)
    def figure(name,h):return block('figure',name=name,height=h)
    def newpage():return block('pagebreak')

    para('HPC Cluster Log Pipeline<br/>with Time-Series Data and Visualization','title')
    para('Edwin Ngobeni  |  Jurry Tsoka  |  Tsholofelo Mokapu  |  Katleho Tsotetsi','authors')
    para('Switch Squad - Tshwane University of Technology - CHPC SCC 2026','affiliation')
    para('<b>Abstract.</b> Historical PBS monitoring snapshots can reveal cluster activity, but inconsistent formats, missing measurements and conflicting timestamps complicate interpretation. We implemented a reproducible pipeline that cleans the supplied logs, stores accepted snapshots in TimescaleDB and exposes SQL analyses through Grafana. From 3,169 files and 917,919 nonblank source rows, the cleaner produced 903,522 accepted snapshots spanning January 2017 to October 2025. Recorded verification matched every database row and all 12 fields to the cleaned CSV. Mean reported CPU was 70.97%; annual means increased from 49.73% in 2023 to 87.11% in 2024. The dashboard supports date filtering and hourly, daily and weekly exploration. Results support investigation of capacity and scheduling, while unconfirmed CPU semantics, changing capacity and absent job-level records limit causal interpretation.','abstract')
    para('<b>Keywords:</b> HPC monitoring; PBS snapshots; data quality; time-series analysis; TimescaleDB; Grafana.','caption')
    para('1. Problem, objectives and dataset','h1')
    para('The approved project brief asks for preparation of real HPC monitoring data, efficient storage and querying, CPU trend and peak analysis, and interactive visualisation [1]. Our contribution is a traceable raw-to-dashboard workflow that presents supported measurements together with their quality limitations. It is a historical analysis system; continuous collection and forecasting are extensions.')
    para('The archive contains two log formats and aggregate cluster observations, usually about five minutes apart. Accepted records run from 22 January 2017 at 08:25 to 3 October 2025 at 15:10. The 12-field schema covers timestamps, job-state counts, node counts and reported CPU measurements [2]. The archive does not provide individual job or node identifiers, memory measurements, or job arrival, start and completion events.')
    para('2. Implementation','h1')
    table([['Component','Implemented role'],
           ['Python and Pandas','Python parses and validates logs and loads rows; Pandas supports exploratory analysis. Companion CSVs retain source references and quality reasons.'],
           ['PostgreSQL / TimescaleDB','A timestamp-keyed hypertable stores canonical snapshots. A psycopg2 loader validates rows and handles repeat imports.'],
           ['SQL','Time buckets, counts and averages produce CPU trends, peak rankings, running/queued-job series and coverage measures.'],
           ['Grafana','A provisioned dashboard offers absolute date ranges, hour/day/week buckets and CPU, job, node and coverage panels.'],
           ['Docker Compose and Git','Linux containers run database, dashboard and optional Python tooling. Git tracks implementation and documentation; pytest and CI exercise the pipeline.']], [.25,.75])
    para('The recorded host was Windows with Linux containers. Grafana queries the database service using a SELECT-only role; the browser connects to Grafana. A named volume persists database storage. The Python tools also ran in a Linux tooling container [5].')

    newpage()
    para('3. Data preparation and analysis methods','h1')
    para('3.1 Parsing, quality and conflicting timestamps','h2')
    para('The cleaner requires a valid timestamp and mandatory running/queued-job and node counts. Optional missing values remain empty in CSV and become SQL NULL. Integer counts must be nonnegative and percentages finite and nonnegative. Reported CPU values above 100% are preserved with warnings. A time-only record uses an established explicit date in the same file only when time does not move backwards; ambiguous rollovers are rejected rather than guessed [2].')
    para('Equal timestamps with identical normalised values produce one representative and separately counted extra duplicates. Every distinct variant at a conflicting timestamp is quarantined. The accepted dataset therefore has at most one snapshot per timestamp. Exclusive row categories account for the entire nonblank input [2,3].')
    table([['Source-row category','Rows'],['Accepted snapshots','903,522'],['Extra identical duplicates','12,489'],['Quarantined distinct variants at 937 timestamps','1,907'],['Rejected row','1'],['Total nonblank input','917,919']],[.78,.22])
    para('Table 1. Row accounting: 903,522 + 12,489 + 1,907 + 1 = 917,919. Warning events are separate and can overlap these row categories.','caption')
    para('3.2 Storage and reliable ingestion','h2')
    para('The loader checks the canonical header, row width, mandatory fields, integer range and numeric validity. On reimport it compares all measurements: identical rows are skipped, while differing rows are reported without overwriting stored measurements. Batches commit independently. A data/conflict error rolls back its batch and rows are retried individually to identify failures; earlier successful batches remain committed after a later failure. Repeat imports can therefore resume progress, but the complete input is not one atomic transaction [3].')
    para('3.3 Aggregation, coverage and time','h2')
    para('CPU means use available reported cpu_percent values, including flagged values above 100%; missing values and missing periods are not replaced with zero. Annual CPU means weight daily means by their CPU sample counts. Annual job-count means weight daily means by snapshot counts. The displayed annual running-node series instead averages observed daily percentage means, giving each observed day equal weight. These are descriptive measurements with different weighting conventions [4].')
    para('Mean CPU in a period = sum of reported CPU values / CPU-present snapshot count.','equation')
    para('Daily peak reporting requires at least 200 CPU samples; a usual five-minute day has 288 observations. Weekday/hour means combine available CPU samples across years. Source timezone is unknown: recorded wall-clock timestamps are preserved, and the dashboard UTC axis is only a plotting convention [2,4,5].')
    para('4. Recorded verification','h1')
    para('Validation records dated 16 November 2026 report the following results [3,5]. They demonstrate data preservation and implemented behaviour, rather than establishing the physical meaning of the source counters.')
    table([['Check','Recorded result'],['Initial import and complete repeat','903,522 inserted; then 0 inserted and 903,522 skipped'],['CSV/database comparison','All 903,522 rows and all 12 fields match'],['Disposable TimescaleDB test suite','43 tests and 13 subtests passed'],['Grafana queries and interaction','36 panel/bucket checks; Chrome rendering and bucket selection checked']],[.42,.58])

    newpage()
    para('5. Historical findings','h1')
    para('5.1 Long-term CPU, node use and backlog','h2')
    para('Across 894,438 CPU-present snapshots, mean reported CPU was 70.97%. Annual CPU means were 49.73% in 2023, 87.11% in 2024 and 88.72% in the available 2025 period. Mean reported running-node share, averaged over observed daily means, was 82.29%, 88.01% and 89.62% respectively. The difference between CPU and node measures in 2023 motivates closer investigation; node occupancy does not establish CPU busy time [4].')
    figure('annual-trends.pdf',174)
    para('Figure 1. Annual descriptive measures derived from the saved daily results [4]. CPU and job means are snapshot-weighted; node percentages average daily means. *2017 begins 22 January; 2025 ends 3 October. Capacity and coverage vary.','caption')
    para('In 2023, the mean queued-job count was 598.57 despite the lower CPU mean. For 2025 to 3 October, mean queued and running counts were 647.83 and 476.53. Archive-wide means were 334.81 queued and 399.98 running, with a maximum observed queue of 2,536. These counters describe simultaneous backlog and occupancy, not completed-job throughput or individual waiting time.')
    para('5.2 Peak periods and data coverage','h2')
    table([['Window','Mean reported CPU','CPU samples','Interpretation'],
           ['26 June 2025','98.63%','288','Highest qualifying daily mean'],
           ['Week starting 21 July 2025','97.02%','2,016','Highest reported weekly mean'],
           ['29 October 2018, 15:00','129.27%','8','Flagged hourly anomaly; not a physical utilisation peak']],[.30,.21,.14,.35])
    para('Table 2. Daily and weekly peaks are reported with their observed sample counts. The daily threshold is a coverage rule, not proof of complete recording. Hourly anomalies remain visible rather than being presented as validated hardware saturation [4].','caption')
    para('5.3 Weekday and source-clock patterns','h2')
    figure('weekday-hour.pdf',105)
    para('Figure 2. Mean reported CPU for all 168 weekday/hour combinations. Colour represents the observed percentage; source timezone remains unconfirmed [4].','caption')
    para('Thursday averaged 73.88% and Sunday 64.87%. By source-clock hour, the highest mean was at 16:00 (73.32%) and the lowest at 07:00 (67.43%). These cross-year aggregates describe the recorded archive; they do not establish recurring causal workload patterns or a forecast.')

    newpage()
    para('6. Discussion, limitations and future work','h1')
    para('6.1 Implications for capacity planning','h2')
    para('High reported CPU and persistent queues in 2024-25 identify periods worth examining at finer resolution. The 2023 combination of a 49.73% CPU mean and approximately 599 queued jobs shows why backlog alone cannot establish a CPU shortage. Annual summaries do not establish that these conditions co-occurred at each instant. A planning study should compare aligned CPU, node and queue series within stable-capacity periods, then obtain resource requests and scheduling information to test explanations. The present evidence supports investigation, not a quantified recommendation to buy a particular number of nodes.')
    para('6.2 Challenges and limits of the evidence','h2')
    para('Two formats, duplicates and conflicting timestamps were handled through a canonical schema, companion quality reports and quarantine. Missing measurements remain distinct from zero, and idempotent imports support recovery without silent overwrites. The source nevertheless contains 9,084 missing CPU values, 212 CPU values above 100% and 71,157 snapshots whose running plus offline nodes exceed total nodes. The largest accepted-snapshot gap is four days and five minutes. These limits are retained in the evidence [2-4].')
    para('CPU collection semantics and counting units are unconfirmed; reported percentages are not verified hardware busy time. Node totals and system capacity change over the archive. Missing per-node CPU, job histories and memory data prevent per-node utilisation, completed-job throughput, individual queue waits and detailed job-to-node allocation analysis. Cluster-wide CPU and running/queued counts were accepted as alternatives in the project requirements discussion [6]. Verification covers row equality and selected behaviours; ingestion/query latency and large-scale performance were not benchmarked.')
    para('6.3 Proposed improvements','h2')
    para('First confirm CPU definitions, source timezone and capacity changes with the data provider. Then collect node/job identifiers, core and memory requests, and job arrival/start/completion events to explain allocation and queue behaviour. Future work can add a scheduled collector, operational authentication and backup, alerts, and forecasting evaluated on comparable, well-covered periods. Any forecast should use held-out observations and include uncertainty; no forecasting or automatic capacity recommendation is claimed here.')
    para('7. Conclusion','h1')
    para('The project delivers a reproducible cleaning, time-series storage and interactive visualisation pipeline for 903,522 historical cluster snapshots. Recorded tests, repeat imports and complete CSV/database comparison support the integrity of the implementation. Annual changes, peak periods and clock patterns provide evidence for further capacity investigation, while explicit data-quality and metric limitations constrain interpretation.')
    para('References','h1')
    refs=[
    ('[1] CHPC. SCC National Round HPC Student Project Proposal: HPC Cluster Log Pipeline with Time-Series Data and Visualization. 5 June 2026. Project brief supplied to the team.',None),
    ('[2] Switch Squad. Canonical snapshot schema and HPC log cleaning report. docs/schema.md; docs/cleaning.md.',URL+'/tree/'+REV+'/docs'),
    ('[3] Switch Squad. Reliable snapshot ingestion and validation records. docs/ingestion.md; docs/evidence/ingestion-validation.md; database-verification.json.',URL+'/tree/'+REV+'/docs/evidence'),
    ('[4] Switch Squad. Observed utilization trends, complete SQL results and query definitions. docs/analysis.md; docs/evidence/analysis.json; db/queries/.',URL+'/blob/'+REV+'/docs/evidence/analysis.json'),
    ('[5] Switch Squad. Deployment and service communication; dashboard and Linux validation. docs/deployment.md; docs/evidence/dashboard-validation.md.',URL+'/blob/'+REV+'/docs/evidence/dashboard-validation.md'),
    ('[6] Switch Squad. Requirements and evidence map; accepted cluster-wide metric alternatives, issue #9.',URL+'/issues/9'),
    ]
    for label,url in refs:
        para(html.escape(label)+(f' <a href="{url}" color="{GREEN}">Source</a>.' if url else ''),'ref')
    para('Repository: '+f'<a href="{URL}" color="{GREEN}">{URL}</a>'+'<br/>All repository evidence is pinned to revision '+REV+'.','caption')

    class Figure(Flowable):
        def __init__(self,name,height):Flowable.__init__(self);self.name=name;self.width=WIDTH;self.height=height
        def draw(self):
            x,y=self.canv.absolutePosition(0,0)
            figures.append({'page':self.canv.getPageNumber()-1,'name':self.name,'rect':[x,PAGE_H-y-self.height,x+self.width,PAGE_H-y]})

    def make_table(b):
        result=Table([[Paragraph(html.escape(str(cell)),styles['th' if i==0 else 'table']) for cell in row]
                      for i,row in enumerate(b['rows'])],colWidths=[r*WIDTH for r in b['ratios']],repeatRows=1,hAlign='LEFT')
        result.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('BACKGROUND',(0,0),(-1,0),HexColor('#edf4f0')),
            ('LINEBELOW',(0,0),(-1,-1),.35,HexColor(RULE)),('LEFTPADDING',(0,0),(-1,-1),4),('RIGHTPADDING',(0,0),(-1,-1),4),
            ('TOPPADDING',(0,0),(-1,-1),3),('BOTTOMPADDING',(0,0),(-1,-1),3)]))
        return result

    def footer(c,doc):
        c.saveState();c.setStrokeColor(HexColor(RULE));c.setLineWidth(.4);c.line(LM,34,PAGE_W-RM,34)
        c.setFillColor(HexColor(MUTED));c.setFont('Helvetica',8)
        c.drawString(LM,22,'Switch Squad | CHPC SCC 2026 | Technical paper')
        c.drawRightString(PAGE_W-RM,22,f'{doc.page} / 4');c.restoreState()

    doc=BaseDocTemplate(str(WORK/'paper-layout.pdf'),pagesize=A4,leftMargin=LM,rightMargin=RM,topMargin=TOP,bottomMargin=BOT,
        title='HPC Cluster Log Pipeline with Time-Series Data and Visualization',author='; '.join(NAMES),
        subject='Switch Squad - Tshwane University of Technology - SCC technical paper')
    frame=Frame(LM,BOT,WIDTH,PAGE_H-TOP-BOT,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0,id='paper')
    doc.addPageTemplates([PageTemplate(id='paper',frames=frame,onPage=footer)])
    story=[]
    for b in blocks:
        if b['kind']=='table':story.extend([make_table(b),Spacer(1,6)])
        elif b['kind']=='figure':story.append(Figure(b['name'],b['height']))
        elif b['kind']=='pagebreak':story.append(PageBreak())
        else:story.append(Paragraph(b['text'],styles[b['kind']]))
    doc.build(story)
    paper=fitz.open(WORK/'paper-layout.pdf')
    for b in figures:
        plot=fitz.open(WORK/b['name']);paper[b['page']].show_pdf_page(fitz.Rect(b['rect']),plot,0,keep_proportion=True);plot.close()
    paper_target=OUT/'technical-paper.pdf'
    paper.save(paper_target,garbage=4,deflate=True);paper.close()

    md=[]
    def plain(s):
        s=re.sub(r'<a href="([^"]+)"[^>]*>(.*?)</a>',r'[\2](\1)',s);s=s.replace('<br/>','\n')
        s=s.replace('<b>','**').replace('</b>','**')
        return html.unescape(re.sub(r'<[^>]+>','',s))
    for b in blocks:
        k=b['kind']
        if k=='table':
            md.append('| '+' | '.join(str(x) for x in b['rows'][0])+' |')
            md.append('|'+'|'.join(['---']*len(b['rows'][0]))+'|')
            md.extend('| '+' | '.join(str(x) for x in row)+' |' for row in b['rows'][1:])
        elif k=='figure':md.append('![Historical analysis figure](assets/'+b['name'].replace('.pdf','.png')+')')
        elif k=='pagebreak':md.append('<!-- page break -->')
        else:md.append(('# ' if k=='title' else '## ' if k=='h1' else '### ' if k=='h2' else '')+plain(b['text']))
        md.append('')
    (ROOT/'docs/technical-paper.md').write_text('\n'.join(md),encoding='utf-8')

    qa={}
    for path,expected in [(paper_target,4),(OUT/'poster.pdf',1)]:
        reader=PdfReader(path);texts=[p.extract_text() or '' for p in reader.pages];text='\n'.join(texts)
        assert len(reader.pages)==expected,(path.name,len(reader.pages),[(i+1,len(t.split())) for i,t in enumerate(texts)])
        for name in NAMES:assert name in text,(path.name,name)
        for number in ['903,522','70.97%','49.73%','87.11%','88.72%','98.63%','97.02%']:
            assert number in text,(path.name,number)
        width=float(reader.pages[0].mediabox.width);height=float(reader.pages[0].mediabox.height)
        if path.name == 'poster.pdf':
            assert abs(width/mm-841)<.02 and abs(height/mm-1189)<.02
        else:
            for i,t in enumerate(texts,1):assert f'{i} / 4' in t
        qa[path.name]={'pages':len(reader.pages),'width_mm':width/mm,'height_mm':height/mm,'bytes':path.stat().st_size,
                       'words':len(text.split()),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
    (ROOT/'docs/evidence/paper-poster-exports.json').write_text(json.dumps(qa,indent=2)+'\n')
    print(json.dumps(qa,indent=2))

    for name in ['annual-trends','weekday-hour']:
        document=fitz.open(WORK/(name+'.pdf'))
        document[0].get_pixmap(matrix=fitz.Matrix(2,2)).save(ASSETS/(name+'.png'))
        document.save(ASSETS/(name+'.pdf'))
        document.close()
    _temporary.cleanup()


if __name__ == "__main__":
    main()
