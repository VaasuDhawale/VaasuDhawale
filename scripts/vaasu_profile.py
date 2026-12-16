"""Generate an isolated preview of the VaasuDhawale profile from GitHub.
Python 3.10+, gh CLI. Run from the checkout with both V2 headers present.
Only the generated Actions workflow invokes --refresh inside a checkout.
"""
import sys, os, shutil, subprocess, json, tempfile, math, webbrowser
from pathlib import Path
from xml.etree import ElementTree as ET
from html import escape
from datetime import date, timedelta
from collections import Counter

OWNER = 'VaasuDhawale'
BASE = 'https://github.com/' + OWNER
# Hand-written project summaries, independent of actual commit messages.
PROJECTS = {
 'AgentShield': ('AgentShield','Monitor AI agents and review risky tool calls.', 'Detects prompt injection and flags risky tool calls for human review.'),
 'LifeLens': ('LifeLens','Search files and photos entirely offline.', 'Finds local documents and photos by meaning, keyword or visual similarity.'),
 'Meeting-Mind-': ('Meeting Mind','Turn meetings into evidence-backed reports.', 'Extracts decisions and action items from recordings and documents.'),
 'LinkedIn-Profile-Optimizer': ('LinkedIn Profile Optimizer','Refine LinkedIn headlines and profile text.', 'Suggests profile headlines and summaries based on skills and experience.'),
 'ContentFlow_Ai': ('ContentFlow AI','Build content workflows in JavaScript.', 'A JavaScript project for organizing AI-assisted content creation.'),
}
QUERY = """query($after:String) {
 user(login:"VaasuDhawale") {
   contributionsCollection {
     totalCommitContributions totalPullRequestContributions totalIssueContributions
     contributionCalendar { totalContributions weeks {
       contributionDays { date contributionCount }
     } }
   }
   repositories(first:100, after:$after, privacy:PUBLIC, ownerAffiliations:[OWNER]) {
     pageInfo { hasNextPage endCursor }
     nodes {
       name isFork stargazerCount primaryLanguage { name }
       languages(first:100,orderBy:{field:SIZE,direction:DESC}) {
         edges { size node { name } }
       }
       defaultBranchRef { target { ... on Commit { oid committedDate } } }
     }
   }
 }
}"""

def live():
    gh = shutil.which('gh') or str(Path(os.getenv('ProgramFiles','C:/Program Files'))/'GitHub CLI'/'gh.exe')
    repos, after = [], None
    while True:
        args = [gh,'api','graphql','--hostname','github.com','-f','query='+QUERY]
        if after:
            args += ['-f','after='+after]
        proc = subprocess.run(args, capture_output=True, encoding='utf-8', timeout=80)
        if proc.returncode:
            raise RuntimeError((proc.stderr or 'GitHub CLI request failed. Check gh auth status.').strip()[:650])
        payload = json.loads(proc.stdout)
        if payload.get('errors'):
            raise RuntimeError(payload['errors'][0]['message'])
        user = payload['data']['user']
        page = user['repositories']
        repos.extend(r for r in page['nodes'] if r and not r['isFork'])
        if not page['pageInfo']['hasNextPage']:
            break
        after = page['pageInfo']['endCursor']
    return repos, user['contributionsCollection']

THEMES = {
 'dark': ('#0d1117','#e6edf3','#9da9b7','#30363d',['#1c232c','#631d1c','#a9241c','#e73824','#ff6950']),
 'light':('#ffffff','#1f2328','#59636e','#d0d7de',['#eef0f3','#ffc3b4','#ff8466','#e64029','#aa2119'])
}
CSS = """<style>
text{font-family:Consolas,'Liberation Mono',monospace}
@keyframes build{from{opacity:0;transform:translateY(4px)}to{opacity:1;transform:translateY(0)}}
@media (prefers-reduced-motion:no-preference){.enter{animation:build .37s steps(5,end) both}}
</style>"""

# Keep prose still after its entrance. Replay only the icons and data graphics.
LOOP_CSS = """<style>
text{font-family:Consolas,'Liberation Mono',monospace}
@keyframes rebuild{
  0%,100%{opacity:.18;transform:translateY(4px)}
  6%,96%{opacity:1;transform:translateY(0)}
}
@media (prefers-reduced-motion:no-preference){
  .enter{animation:rebuild 8s steps(6,end) infinite both}
}
</style>"""

class Panel:
    def __init__(self, theme, w, h, label, *, loop=False):
        self.bg,self.ink,self.sub,self.line,self.red = THEMES[theme]
        self.a = '#ff5943' if theme=='dark' else '#c62c1c'
        self.parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(label)}</title>', LOOP_CSS if loop else CSS]
    def add(self,s):
        self.parts.append(s)
    def begin(self,ms):
        self.add(f'<g class="enter" style="animation-delay:{ms}ms">')
    def end(self):
        self.add('</g>')
    def rect(self,x,y,w,h,c,r=1):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>')
    def text(self,x,y,s,n=15,c=None,b=False,anchor='start'):
        self.add(f'<text x="{x}" y="{y}" font-size="{n}" font-weight="{700 if b else 400}" fill="{c or self.ink}" text-anchor="{anchor}">{escape(str(s))}</text>')
    def title(self,x,y,label,cmd=''):
        self.rect(x,y-11,10,10,self.a)
        self.text(x+19,y,label,19,b=True)
        self.text(x+34+len(label)*12,y,cmd,13,self.sub)
    def finish(self):
        s=''.join(self.parts)+'</svg>'
        ET.fromstring(s)
        return s

def about(th,selected):
    p=Panel(th,900,78+len(selected)*36,'Project summaries and latest default branch revisions')
    p.title(14,32,'about','git log --graph')
    p.text(886,32,'project summaries / latest revisions',13,p.sub,anchor='end')
    p.rect(23,67,2,max(0,(len(selected)-1)*36),p.a)
    for i,r in enumerate(sorted(selected,key=lambda v:v['stamp'],reverse=True)):
        y=72+i*36
        p.begin(90*i)
        p.rect(18,y-11,12,12,p.a,2)
        if not i:p.rect(21,y-8,6,6,p.bg)
        p.text(47,y,r['short'],14,p.sub)
        title,summary,_=PROJECTS[r['name']]
        p.text(127,y,title,15,p.a,True)
        p.text(142+len(title)*9.2,y,summary,15)
        p.text(886,y,r['stamp'][:10],14,p.sub,anchor='end')
        p.end()
    return p.finish()

# Small vector marks. Each icon is completely embedded in the SVG.
def icons(fg):
    return [
    ('Python','<path fill="#418bc1" d="M6 10V4Q6 1 13 1T20 5V12Q20 15 16 15H9Q4 15 4 21Q0 21 0 14V12Q0 8 5 8H14V7H6Z"/><path fill="#ffce46" d="M22 18V24Q22 27 15 27T8 23V19Q8 16 12 16H17Q22 16 22 9Q28 8 28 15V16Q28 21 23 21H14V22H22Z"/><circle cx="10" cy="4" r="1.4" fill="white"/><circle cx="18" cy="24" r="1.4" fill="white"/>'),
    ('C++','<path fill="#367fc3" d="M14 0L27 7V21L14 28 1 21V7Z"/><path fill="#185494" d="M1 21L27 7V21L14 28Z"/><path d="M16 9A7 7 0 1 0 16 19M16 14H20M18 12V16M21 14H25M23 12V16" stroke="white" stroke-width="2" fill="none"/>'),
    ('JavaScript','<rect width="28" height="28" rx="2" fill="#f7df1e"/><text x="5" y="24" fill="#191919" font-size="18" font-weight="700">JS</text>'),
    ('Kotlin','<path fill="#a557fb" d="M0 0H28L14 14 28 28H0Z"/><path fill="#f44d75" d="M0 0H28L0 18Z"/>'),
    ('React','<g fill="none" stroke="#27badf" stroke-width="1.5">'+''.join(f'<ellipse cx="14" cy="14" rx="13" ry="5" transform="rotate({n} 14 14)"/>' for n in (0,60,120))+'</g><circle cx="14" cy="14" r="2.6" fill="#27badf"/>'),
    ('FastAPI','<circle cx="14" cy="14" r="13.5" fill="#009b89"/><path fill="white" d="M16 3L6 16H13L11 25 22 11H15Z"/>'),
    ('PyTorch','<path d="M14 1L5 10A11 11 0 1 0 23 10" stroke="#f05432" fill="none" stroke-width="3"/><circle cx="20" cy="6" r="2" fill="#f05432"/>'),
    ('Docker','<g fill="#2096ed">'+''.join(f'<rect x="{1+x*4.3}" y="{14-y*4.4}" width="3.8" height="3.7"/>' for y,n in enumerate([5,4,1]) for x in (range(n) if y<2 else [2]))+'<path d="M0 18H21Q25 16 22 12Q26 12 26 16H28Q26 20 23 20Q19 27 11 27Q2 27 0 18Z"/></g>'),
    ('HTML','<path fill="#e55a27" d="M2 1H26L24 25 14 28 4 25Z"/><path stroke="white" stroke-width="2.8" d="M21 7H8L9 14H20L19 21 14 22 9 21 9 18" fill="none"/>'),
    ('CSS','<rect width="27" height="27" rx="5" fill="#7147c5"/><text x="1" y="19" font-size="14" fill="white" font-weight="700">CSS</text>'),
    ('Tailwind','<path fill="#19b7d6" d="M0 17Q5 8 14 15Q20 20 24 15Q20 25 10 19Q4 14 0 17M4 10Q9 0 18 7Q24 12 28 7Q23 17 14 11Q9 6 4 10"/>'),
    ('SQL','<g fill="#438ac7"><ellipse cx="14" cy="5" rx="11" ry="4"/>'+''.join(f'<path d="M3 {i}q11 7 22 0v5q-11 8-22 0Z"/>' for i in (7,13,19))+'</g>'),
    ('Redis',''.join(f'<path d="M0 {v}l14 -6 14 6 -14 6Z" fill="{col}"/>' for v,col in [(21,'#ac171e'),(15,'#df262b'),(9,'#fa4036')])+'<path fill="white" d="M8 9l5-3 7 3-6 3Z"/>'),
    ('Git','<path fill="#f05033" d="M14 0L28 14 14 28 0 14Z"/><path stroke="white" stroke-width="2" fill="none" d="M8 6L20 18M13 11V21"/>'+''.join(f'<circle cx="{x}" cy="{y}" r="2.1" fill="white"/>' for x,y in [(13,11),(13,21),(20,18)])),
    ('Linux',f'<path d="M7 10Q6 1 14 1T21 10L26 23H2Z" fill="{fg}"/><ellipse cx="14" cy="19" rx="7" ry="8" fill="#abb3bc"/><path d="M9 10L14 7 19 10 14 13ZM1 26L5 20 12 27ZM27 26L22 20 16 27Z" fill="#eaae19"/>'),
    ('Actions','<g stroke="#408ce7" fill="none" stroke-width="2"><circle cx="8" cy="8" r="7"/><path d="M5 8L7 10 11 6M8 15V21H16"/><circle cx="21" cy="21" r="5"/></g>')]


class MotionPanel(Panel):
    """Stagger entrances within one clock so everything clears together."""
    period = 8000
    def __init__(self, *args):
        super().__init__(*args)
        self.rules = []

    def cue(self, start, duration, initial, easing='linear'):
        # CSS percentages keep every animation on the same eight-second cycle.
        # Use fill-box only for centered transforms, never the placement group.
        name = 'cue' + str(len(self.rules))
        a = 100 * start / self.period
        b = 100 * (start + duration) / self.period
        if not 0 <= a < b < 98:
            raise ValueError('Entrance must finish before the panel clears')
        self.rules.append(
            f'@keyframes {name}{{0%,{a:g}%{{opacity:0;transform:{initial}}}'
            f'{b:g}%,98%{{opacity:1;transform:none}}99%,100%{{opacity:0}}}}'
        )
        self.add(f'<g class="motion" style="--cue:{name};--ease:{easing}">')

    def finish(self):
        # All artwork is visible by default, including in reduced-motion mode.
        self.parts[1] = ('<style>\n'
            "text{font-family:Consolas,'Liberation Mono',monospace}\n"
            + '\n'.join(self.rules)
            + '\n@media (prefers-reduced-motion:no-preference){\n'
            '  .motion{transform-box:fill-box;transform-origin:center;'
            f'animation:var(--cue) {self.period}ms var(--ease) infinite both}}\n'
            '}</style>')
        return super().finish()


def stack(th):
    p=MotionPanel(th,900,212,'Development stack')
    marks=icons(p.ink)
    p.title(14,32,'stack',f'ls ~/stack | wc -l  {len(marks)}')
    for i,(label,mark) in enumerate(marks):
        x,y=65+110*(i%8),61+79*(i//8)
        # Turn the complete icon and its caption from edge-on to face-on.
        p.cue(20+i*117, 180, 'scaleX(0)', 'cubic-bezier(.3,.1,.35,1)')
        p.add(f'<g transform="translate({x-14} {y})">{mark}</g>')
        p.text(x,y+49,label,14,anchor='middle')
        p.end()
    return p.finish()

def stats(th,repos,c):
    p=MotionPanel(th,900,244,'Public repository statistics and language breakdown')
    p.title(14,33,'stats','activity / past year')
    p.title(493,33,'languages','by code bytes')
    series=[('commits',c['totalCommitContributions']),('PRs',c['totalPullRequestContributions']),('issues',c['totalIssueContributions']),('stars',sum(r['stargazerCount'] for r in repos)),('repos',len(repos))]
    scale=max(1,max(v for _,v in series))
    for i,(label,n) in enumerate(series):
        x=51+90*i
        blocks=math.ceil(11*n/scale)
        # Drop individual segments from a common height, left column first.
        start=1300+i*170
        for k in range(blocks):
            fall=175-k*10-50
            p.cue(start+k*55, 275, f'translateY(-{fall}px)', 'ease-in')
            p.rect(x-22,175-k*10,44,8,p.red[2+int(2*k/max(1,blocks-1))],1)
            p.end()
        landed=start+(blocks-1)*55+275 if blocks else start+275
        p.cue(landed, 110, 'none')
        p.text(x,173-10*blocks,f'{n:,}',15,b=True,anchor='middle')
        p.end()
        p.text(x,206,label,14,p.sub,anchor='middle')
    langs=Counter()
    for repo in repos:
        for edge in repo['languages']['edges']:
            langs[edge['node']['name']]+=edge['size']
    items=langs.most_common(3)
    total=sum(langs.values())
    if total>sum(v for _,v in items):items.append(('Other',total-sum(v for _,v in items)))
    if total:
        colors=[p.red[3],p.ink,p.red[1],p.sub]
        last=0
        for j,(lang,n) in enumerate(items):
            upto=round(100*sum(v for _,v in items[:j+1])/total)
            for k in range(last,upto):
                # Grow one square at a time in row-major order.
                p.cue(1300+k*17, 85, 'scale(0)', 'ease-out')
                p.rect(494+k%10*13,60+k//10*13,11,11,colors[j])
                p.end()
            p.cue(1590+j*185, 140, 'none')
            p.rect(649,70+31*j,10,10,colors[j])
            p.text(669,80+31*j,lang[:14],14)
            p.text(885,80+31*j,f'{n/total:.1%}',14,p.sub,anchor='end')
            p.end()
            last=upto
    else:p.text(494,92,'No code bytes reported',14,p.sub)
    p.text(14,230,'Stars and repos are current totals.',12,p.sub)
    p.text(494,213,'Public repositories excluding forks',12,p.sub)
    return p.finish()

def activity(th,c):
    data = c['contributionCalendar']
    days=sorted((date.fromisoformat(d['date']),d['contributionCount']) for week in data['weeks'] for d in week['contributionDays'])
    if not days:raise ValueError('GitHub returned an empty calendar.')
    bydate=dict(days)
    last=days[-1][0]
    start=days[0][0]
    now=last if days[-1][1] else last-timedelta(days=1)
    best=cur=run=0
    for i in range((last-start).days+1):
        day=start+timedelta(days=i)
        run=run+1 if bydate.get(day,0)>0 else 0
        best=max(best,run)
        if day==now:cur=run
    p=Panel(th,900,217,'Contribution calendar and streaks over the past year',loop=True)
    p.title(14,32,'streak',f"{data['totalContributions']:,} contributions / past year")
    start-=timedelta(days=(start.weekday()+1)%7)
    maxima=max(1,max(bydate.values()))
    for j,tag in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:p.text(14,80+12*j,tag,12,p.sub)
    prev=None
    for dt,n in days:
        i,j=divmod((dt-start).days,7)
        x=50+i*12
        if dt.month!=prev:
            if i<=50 and (i or dt.day<=10):p.text(x,59,'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[dt.month-1],12,p.sub)
            prev=dt.month
        p.begin(i*23)
        p.rect(x,70+j*12,10,10,p.red[math.ceil(4*math.sqrt(n/maxima))],1.5)
        p.end()
    for label,n,y in [('Current streak',cur,62),('Best in period',best,127)]:
        p.text(724,y,label,14,p.sub)
        p.text(724,y+27,f"{n} day"+('' if n==1 else 's'),21,p.a,True)
    p.text(50,181,'Less',12,p.sub)
    for i,shade in enumerate(p.red):p.rect(89+14*i,171,10,10,shade)
    p.text(163,181,'More',12,p.sub)
    p.text(684,181,f'{days[0][0].isoformat()} to {last.isoformat()}',12,p.sub,anchor='end')
    return p.finish()

def project(th,repo):
    from textwrap import wrap
    is_all=repo is None
    title,_,desc=PROJECTS[repo['name']] if repo else ('All repositories','','Explore more of my public work on GitHub.')
    p=Panel(th,436,145,title)
    p.add(f'<rect x="1" y="1" width="434" height="143" rx="7" stroke="{p.line}" fill="none"/>')
    p.begin(120)
    p.add(f'<path d="M19 19h13v16H19q-4 0-4-3V21q0-2 4-2v12h13M15 32q0-2 4-2" stroke="{p.sub}" stroke-width="1.6" fill="none"/>')
    p.text(43,33,title,16,p.a,True)
    if repo:p.text(415,33,'★ '+str(repo['stargazerCount']),14,p.sub,anchor='end')
    for j,s in enumerate(wrap(desc,43)):p.text(17,62+19*j,s,15)
    if is_all:p.text(17,125,'github.com/'+OWNER+'  ↗',14,p.a)
    else:
        lang=(repo['primaryLanguage'] or {}).get('name','Code')
        p.rect(17,115,10,10,p.a)
        p.text(35,125,lang,14)
        p.text(415,125,repo['stamp'][:10],13,p.sub,anchor='end')
    p.end()
    return p.finish()

WORKFLOW="""name: Refresh VAASU profile
on:
  schedule:
    - cron: '27 3 * * *'
  workflow_dispatch:
permissions:
  contents: write
concurrency:
  group: profile-assets
  cancel-in-progress: false
jobs:
  refresh:
    runs-on: ubuntu-latest
    timeout-minutes: 6
    steps:
      - uses: actions/checkout@v6
      - name: Render public data
        env:
          GH_TOKEN: ${{ github.token }}
        run: python3 scripts/vaasu_profile.py --refresh
      - name: Commit updated panels only
        run: |
          git add -- profile-assets/
          if git diff --cached --quiet; then exit 0; fi
          git config user.name 'github-actions[bot]'
          git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
          git commit -m "Refresh profile panels"
          git push
"""

def make(out,headers,repos,c,refresh=False):
    selected=[]
    for r in repos:
        if r['name'] not in PROJECTS:continue
        target=(r.get('defaultBranchRef') or {}).get('target') or {}
        if 'oid' not in target:continue
        r['short']=target['oid'][:7]
        r['stamp']=target['committedDate']
        selected.append(r)
    selected.sort(key=lambda s:list(PROJECTS).index(s['name']))
    if len(selected)!=len(PROJECTS):
        raise ValueError('Missing public project or branch: '+', '.join(sorted(set(PROJECTS)-{r['name'] for r in selected})))
    assets=out/'profile-assets'
    files={}
    for th in THEMES:
        head=(headers/('header-v2-'+th+'.svg')).read_text(encoding='utf-8')
        ET.fromstring(head)
        sections={'header-v2':head,'about':about(th,selected),'stack':stack(th),'stats':stats(th,repos,c),'streak':activity(th,c)}
        p=Panel(th,900,57,'Featured repositories')
        p.title(14,32,'projects','gh repo list '+OWNER)
        sections['projects']=p.finish()
        for i,r in enumerate(selected+[None]):
            sections[f'card-{i}']=project(th,r)
        for name,svg in sections.items():
            files[name+'-'+th+'.svg']=svg
    assets.mkdir(exist_ok=True,parents=True)
    for fname,svg in files.items():
        if refresh and fname.startswith('header-v2'):continue
        (assets/fname).write_text(svg,encoding='utf-8')
    if refresh:return
    def pic(name,alt,width='100%'):
        path='profile-assets/'+name
        return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="{path}-dark.svg">'
                f'<img width="{width}" src="{path}-light.svg" alt="{escape(alt,quote=True)}"></picture>')
    labels={
        'header-v2':'Pranav | AI and Analytics | Pune, India',
        'about':'Project summaries and latest public revisions',
        'stack':' / '.join(name for name,_ in icons('#888')),
        'stats':'Past-year activity, public repo totals and code languages',
        'streak':'GitHub contribution calendar and streaks',
        'projects':'Selected projects'
    }
    blocks=['<p>'+pic(k,v)+'</p>' for k,v in labels.items()]
    cards=[]
    for i,r in enumerate(selected+[None]):
        url=BASE+'/'+r['name'] if r else BASE+'?tab=repositories'
        alt=PROJECTS[r['name']][0]+' — '+PROJECTS[r['name']][2] if r else 'All repositories'
        cards.append(f'<a href="{url}">'+pic('card-'+str(i),alt,'49%')+'</a>')
    blocks.extend('<p>'+cards[i]+' '+cards[i+1]+'</p>' for i in range(0,len(cards),2))
    md='\n\n'.join(blocks)+'\n'
    (out/'README.md').write_text(md,encoding='utf-8')
    (out/'scripts').mkdir(exist_ok=True)
    shutil.copyfile(Path(__file__),out/'scripts'/'vaasu_profile.py')
    jobs=out/'.github'/'workflows'
    jobs.mkdir(parents=True,exist_ok=True)
    (jobs/'refresh-profile.yml').write_text(WORKFLOW,encoding='utf-8')
    html="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pranav · Profile preview</title><style>
body{background:#0d1117;color:#e6edf3;margin:0;font:14px system-ui}
main,nav{max-width:900px;margin:0 auto;padding:0 16px}nav{display:flex;align-items:center;gap:12px;justify-content:flex-end;padding-block:12px}
button{font:inherit;border:1px solid #8888;color:inherit;background:transparent;border-radius:6px;padding:6px 14px;cursor:pointer}
body.light{background:white;color:#1f2328}img{vertical-align:middle}p{margin:0 0 14px}p:has(a){display:flex;justify-content:space-between;gap:2%}a{width:49%}a img{width:100%}a:hover{filter:brightness(1.12)}
@media(max-width:580px){p:has(a){display:block}a{display:block;width:100%;margin-bottom:10px}}
</style><nav><button onclick="location.reload()">Replay</button><button id="flip">Light mode</button></nav><main>"""
    html+=md+"""</main><script>
function theme(light){
document.body.classList.toggle('light',light);
document.querySelectorAll('source').forEach(s=>s.media=light?'not all':'all');
document.getElementById('flip').textContent=light?'Dark mode':'Light mode';
}
theme(false);
document.getElementById('flip').onclick=()=>theme(!document.body.classList.contains('light'));
</script></html>"""
    (out.parent/'preview.html').write_text(html.replace('profile-assets/','draft/profile-assets/'),encoding='utf-8')

def main():
    root=Path.cwd()
    refresh=sys.argv[1:]==['--refresh']
    if refresh and os.getenv('GITHUB_REPOSITORY','').lower()!='vaasudhawale/vaasudhawale':
        raise SystemExit('Refresh is reserved for the profile workflow.')
    headers=root/('profile-assets' if refresh else 'assets')
    for theme in THEMES:
        if not (headers/f'header-v2-{theme}.svg').is_file():
            raise SystemExit('V2 header missing. Run from your GitHub-Profile checkout.')
    print('Reading GitHub contributions and public projects ...',flush=True)
    repos,c=live()
    if refresh:
        make(root,headers,repos,c,True)
        return
    parent=Path(os.getenv('LOCALAPPDATA') or tempfile.gettempdir())/'GitHubProfileTools'
    parent.mkdir(exist_ok=True,parents=True)
    out=Path(tempfile.mkdtemp(prefix='review-',dir=parent))/'draft'
    make(out,headers,repos,c)
    print('Validated 24 SVGs. Local preview only. No git changes.')
    print('Draft:',out)
    preview=out.parent/'preview.html'
    print('Preview:',preview)
    webbrowser.open(preview.as_uri())

if __name__=='__main__':
    try:main()
    except (OSError,RuntimeError,ValueError,subprocess.TimeoutExpired,ET.ParseError) as err:
        sys.exit('Stopped: '+str(err))
