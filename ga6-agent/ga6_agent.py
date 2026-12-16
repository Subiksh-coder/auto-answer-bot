from __future__ import annotations
import asyncio, json, logging, os, re, sys, time
from pathlib import Path
from typing import Any
import requests
from dotenv import load_dotenv
from playwright.async_api import async_playwright

load_dotenv()
GA6_URL=os.getenv("GA6_URL","https://exam.sanand.workers.dev/tds-2026-09-ga6")
PROFILE=Path(os.getenv("GA6_PROFILE_DIR",".ga6-browser-profile")).resolve()
TOKEN=os.getenv("GITHUB_TOKEN","").strip()
REPO=os.getenv("GITHUB_REPOSITORY","Subiksh-coder/auto-answer-bot")
BRANCH=os.getenv("GITHUB_BRANCH","ga6-chart-agent-results")
logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
 handlers=[logging.StreamHandler(sys.stdout),logging.FileHandler("ga6-agent.log",encoding="utf-8")])
log=logging.getLogger("ga6")

SNAPSHOT_JS=r"""() => {
 const out={text:document.body?.innerText||'',assignment:[],series:[],points:[]};
 const add=v=>{if(v!=null)out.assignment.push(String(v).trim())};
 for(const e of document.querySelectorAll('[data-assignment],[data-assignment-id],#assignment,.assignment,[id*=assignment i]')){
  add(e.getAttribute('data-assignment'));add(e.getAttribute('data-assignment-id'));add(e.textContent)}
 for(const k of ['assignment','assignmentId','assignment_id'])add(window[k]);
 if(window.Highcharts?.charts)for(const c of window.Highcharts.charts.filter(Boolean)){
  for(const s of (c.series||[]).filter(x=>x&&x.visible!==false))
   out.series.push({name:s.name||'',x:(s.points||[]).map(p=>p.category??p.x),y:(s.points||[]).map(p=>p.y)})}
 for(const e of document.querySelectorAll('.js-plotly-plot'))for(const t of(e.data||[]))
  if(t?.x&&t?.y)out.series.push({name:t.name||'',x:t.x,y:t.y});
 if(window.echarts)for(const e of document.querySelectorAll('*'))try{
  const c=window.echarts.getInstanceByDom?.(e);if(!c)continue;const o=c.getOption(),a=Array.isArray(o.xAxis)?o.xAxis[0]:o.xAxis;
  for(const s of(o.series||[]))out.series.push({name:s.name||'',x:a?.data||[],y:(s.data||[]).map(v=>typeof v==='object'?(v.value??v.y):v)})}catch(_){}
 if(window.Chart)for(const e of document.querySelectorAll('canvas'))try{
  const c=window.Chart.getChart?.(e);if(c)for(const s of(c.data?.datasets||[]))out.series.push({name:s.label||'',x:c.data?.labels||[],y:s.data||[]})}catch(_){}
 for(const e of document.querySelectorAll('svg [data-date],svg [data-x],svg [data-value],svg [aria-label],svg title,[role=graphics-symbol]'))
  out.points.push({text:(e.getAttribute('aria-label')||e.getAttribute('title')||e.textContent||'').trim(),date:e.getAttribute('data-date')||e.getAttribute('data-x'),value:e.getAttribute('data-value')});
 return out;
}"""

def code_of(x):
 m=re.search(r"\b(D\d{1,3})\b",str(x or ""),re.I);return m.group(1).upper() if m else None
def number(x):
 if isinstance(x,bool) or x is None:return None
 m=re.search(r"-?\d+(?:\.\d+)?",str(x).replace(",","").replace("$",""))
 return int(round(float(m.group()))) if m else None
def extract(s):
 a=None
 for p in [r"assignment\s*(?:id)?\s*[:#=]\s*([A-Za-z0-9_-]{3,80})",r"chart\s*id\s*[:#=]\s*([A-Za-z0-9_-]{3,80})"]:
  m=re.search(p,s["text"],re.I)
  if m:a=m.group(1);break
 if not a:
  for x in s["assignment"]:
   m=re.fullmatch(r"(?:assignment[-_ ]?)?([A-Za-z0-9][A-Za-z0-9_-]{2,79})",x,re.I)
   if m and not x.lower().startswith(("http","assignment id")):a=m.group(1);break
 if not a:raise ValueError("No explicit assignment ID; refusing to guess.")
 ss=s["series"];rev=[x for x in ss if "revenue" in x.get("name","").lower()]
 chosen=rev if rev else(ss if len(ss)==1 else [])
 vals={}
 if len(chosen)==1:
  x=chosen[0].get("x") or [];y=chosen[0].get("y") or []
  if len(x)==len(y):
   for k,v in zip(x,y):
    d=code_of(k);n=number(v)
    if not d or n is None or d in vals:vals={};break
    vals[d]=n
 if not vals:
  for p in s["points"]:
   d=code_of(p.get("date") or p.get("text"));n=number(p.get("value"))
   if n is None:
    m=re.search(r"\bD\d{1,3}\b.*?\$?([\d,]+)",p.get("text",""),re.I)
    if m:n=number(m.group(1))
   if d and n is not None:
    if d in vals and vals[d]!=n:vals={};break
    vals[d]=n
 if not vals:raise ValueError("Could not identify one exact revenue series with D-code values; refusing to guess.")
 return {"assignment":a,"values":dict(sorted(vals.items()))}

def gh(method,path,**kwargs):
 if not TOKEN:raise RuntimeError("Set GITHUB_TOKEN in local .env; never paste it into chat.")
 r=requests.request(method,"https://api.github.com"+path,headers={"Authorization":"Bearer "+TOKEN,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"},timeout=30,**kwargs)
 r.raise_for_status();return r.json()
def publish(report):
 owner,repo=REPO.split("/",1);api=f"/repos/{owner}/{repo}"
 meta=gh("GET",api)
 if meta.get("private"):raise RuntimeError("GA6 requires a public repository.")
 try:parent_sha=gh("GET",f"{api}/git/ref/heads/{BRANCH}")["object"]["sha"]
 except requests.HTTPError as e:
  if e.response is None or e.response.status_code!=404:raise
  parent_sha=gh("GET",f"{api}/git/ref/heads/{meta['default_branch']}")["object"]["sha"]
 parent=gh("GET",f"{api}/git/commits/{parent_sha}")
 docs={
  "report.json":json.dumps(report,indent=2)+"\n",
  "README.md":"# GA6 Chart Report\n\nExact chart extraction output for the GA6 question. No authentication material is included.\n",
  "extract.txt":"Extracted from the authenticated interactive chart's client-side data model. Only a single unambiguous revenue series and explicit assignment ID are accepted. No cookies, emails, or signed quiz URLs are included.\n"
 }
 tree=gh("POST",f"{api}/git/trees",json={"base_tree":parent["tree"]["sha"],"tree":[{"path":k,"mode":"100644","type":"blob","content":v} for k,v in docs.items()]})
 commit=gh("POST",f"{api}/git/commits",json={"message":"Publish GA6 chart report","tree":tree["sha"],"parents":[parent_sha]})
 try:gh("PATCH",f"{api}/git/refs/heads/{BRANCH}",json={"sha":commit["sha"],"force":False})
 except requests.HTTPError as e:
  if e.response is None or e.response.status_code!=404:raise
  gh("POST",f"{api}/git/refs",json={"ref":"refs/heads/"+BRANCH,"sha":commit["sha"]})
 return f"https://github.com/{owner}/{repo}/blob/{commit['sha']}/report.json"

async def login_if_needed(page):
 await page.goto(GA6_URL,wait_until="domcontentloaded")
 end=time.monotonic()+300
 while time.monotonic()<end:
  if "logout" in (await page.locator("body").inner_text()).lower():
   await page.locator("#hq-night-chart-server").evaluate("el => { if (el.tagName.toLowerCase() === 'details') el.open = true; }")
   return
  log.warning("Complete Google sign-in in the opened browser window.")
  await page.wait_for_timeout(3000)
 raise TimeoutError("GA6 sign-in not completed.")
async def main():
 async with async_playwright() as p:
  try:ctx=await p.chromium.launch_persistent_context(str(PROFILE),channel="chrome",headless=False,viewport={"width":1440,"height":1000})
  except Exception:ctx=await p.chromium.launch_persistent_context(str(PROFILE),headless=False,viewport={"width":1440,"height":1000})
  page=ctx.pages[0] if ctx.pages else await ctx.new_page()
  await login_if_needed(page)
  status_locator=page.locator("#q-night-chart-server-status")
  await status_locator.wait_for(state="attached",timeout=30000)
  log.info("Authenticated dashboard ready. GA6 itself checks /questionData every 30 seconds.")
  attempted_open_window=False
  while True:
   try:
    status_text=(await status_locator.inner_text()).strip()
    link=page.get_by_role("link",name=re.compile("open your chart",re.I))
    opened=("chart is open" in status_text.lower()) or (await link.count()>0)
    log.info("GA6 chart status: %s",status_text)
    if not opened:
     attempted_open_window=False
    elif not attempted_open_window:
     attempted_open_window=True
     log.info("Chart is open; opening the page-generated signed chart link.")
     await page.goto(GA6_URL,wait_until="domcontentloaded")
     await page.locator("#hq-night-chart-server").wait_for(state="attached",timeout=30000)
     await page.locator("#hq-night-chart-server").evaluate("el => { if (el.tagName.toLowerCase() === 'details') el.open = true; }")
     end=time.monotonic()+45
     while time.monotonic()<end and "/questionData" not in page.url:
      link=page.get_by_role("link",name=re.compile("open your chart",re.I))
      if await link.count():await link.first.click();break
      await page.wait_for_timeout(500)
     if "/questionData" not in page.url:raise RuntimeError("The page did not expose its chart link after status became open.")
     await page.wait_for_load_state("domcontentloaded");await page.wait_for_timeout(1500)
     report=extract(await page.evaluate(SNAPSHOT_JS));url=publish(report);log.info("Published %s",url)
     await page.goto(GA6_URL,wait_until="domcontentloaded")
     await page.locator("#hq-night-chart-server").wait_for(state="attached",timeout=30000)
     await page.locator("#hq-night-chart-server").evaluate("el => { if (el.tagName.toLowerCase() === 'details') el.open = true; }")
     await page.locator("#github_report_permalink").fill(url)
     await page.locator("#submit-and-grade").click();await page.wait_for_timeout(2500)
     text=(await page.locator("#hq-night-chart-server").inner_text()).lower()
     if "correct!" in text and "incorrect" not in text:
      log.info("GA6 confirmed Correct!");break
     log.error("Submission was not confirmed correct; report URL: %s",url)
   except Exception:log.exception("Monitoring cycle failed; continuing.")
   await asyncio.sleep(5)
  await ctx.close()
if __name__=="__main__":asyncio.run(main())
