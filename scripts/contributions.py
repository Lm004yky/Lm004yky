"""Redraws assets/contributions-{light,dark}.svg from the GitHub contribution calendar."""
import datetime as dt
import json
import os
import re
import sys
import urllib.request

LOGIN = os.environ.get("LOGIN", "Lm004yky")
QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionLevel}}}}}}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": "contribution-graph"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def draw(cal, th):
    wk = cal["weeks"]
    LV=dict(NONE=0,FIRST_QUARTILE=1,SECOND_QUARTILE=2,THIRD_QUARTILE=3,FOURTH_QUARTILE=4)
    g,t,h,bd=dict(light=(['#ebedf0','#9be9a8','#40c463','#30a14e','#216e39'],'#59636e','#1f2328','#d1d9e0'),dark=(['#151b23','#033a16','#196c2e','#2ea043','#56d364'],'#9198a1','#f0f6fc','#3d444d'))[th]
    P=20;X0=66;Y0=88;W=X0+len(wk)*P+20;H=292;o=[];lab=[];last=None;lx=-99
    for i,w in enumerate(wk):
        m=w['contributionDays'][0]['date'][:7]
        if m!=last:
            if last is None and wk[2]['contributionDays'][0]['date'][:7]!=m: pass
            elif i-lx>=2: lab.append(f'<text x="{X0+i*P}" y="{Y0-10}">{dt.date.fromisoformat(m+"-01"):%b}</text>'); lx=i
            last=m
        for d in w['contributionDays']:
            y=(dt.date.fromisoformat(d['date']).weekday()+1)%7; l=LV[d['contributionLevel']]; a=i*.035+y*.05
            o.append(f'<rect class="l{l}" x="{X0+i*P}" y="{Y0+y*P}" width="16" height="16" rx="3.5" style="animation-delay:{a:.2f}s,{a*1.3+3.5:.2f}s"/>')
    lab+= [f'<text x="20" y="{Y0+k*P+13}">{n}</text>' for k,n in ((1,'Mon'),(3,'Wed'),(5,'Fri'))]
    leg=''.join(f'<rect class="k l{i}" x="{W-172+i*P}" y="246" width="16" height="16" rx="3.5"/>' for i in range(5))
    return cal['totalContributions'], (f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{cal['totalContributions']:,} contributions in the last year">
<style>text{{font:14px -apple-system,"Segoe UI",Helvetica,Arial,sans-serif;fill:{t}}}.h{{font-size:20px;fill:{h}}}
rect{{transform-box:fill-box;transform-origin:center}}{''.join(f'.l{i}{{fill:{c}}}' for i,c in enumerate(g))}
rect:not(.k):not(.f){{animation:p .5s cubic-bezier(.3,1.5,.5,1) backwards,w 7s ease-in-out infinite}}rect.l0:not(.k){{animation-name:p,none}}
@keyframes p{{from{{transform:scale(0)}}}}@keyframes w{{0%,16%,100%{{transform:none;filter:none}}7%{{transform:translateY(-4px) scale(1.22);filter:brightness({1.12 if th=='light' else 1.45})}}}}
@media(prefers-reduced-motion:reduce){{rect:not(.k):not(.f){{animation:none}}}}</style>
<text class="h" x="4" y="22">{cal['totalContributions']:,} contributions in the last year</text>
<rect class="f" x="4.5" y="40.5" width="{W-9}" height="240" rx="8" fill="none" stroke="{bd}"/>
{''.join(lab)}
{chr(10).join(o)}
<text x="{W-210}" y="259">Less</text>{leg}<text x="{W-66}" y="259">More</text>
</svg>
''')


def main():
    cal = fetch()
    path = "assets/contributions-{}.svg"
    old = 0
    if os.path.exists(path.format("light")):
        with open(path.format("light"), encoding="utf-8") as f:
            m = re.search(r'aria-label="([\d,]+) contributions', f.read())
        old = int(m[1].replace(",", "")) if m else 0
    # Private contributions hidden again or a partial answer: keep the current picture.
    if cal["totalContributions"] < old * 0.5:
        sys.exit(f"Only {cal['totalContributions']} contributions, was {old}: not updating")
    for th in ("light", "dark"):
        with open(path.format(th), "w", encoding="utf-8") as f:
            f.write(draw(cal, th)[1])
    print(cal["totalContributions"], "contributions")


if __name__ == "__main__":
    main()
