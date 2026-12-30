"""Write the report as a single web page."""
from __future__ import annotations

import html
import json
from datetime import datetime

from .scan import Item
from .summary import human_age, human_size

PAGE = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Never opened</title>
<style>
:root{color-scheme:light dark;--bg:#f4f1ea;--ink:#26231e;--soft:#726b5f;--line:#ddd6c8;--bar:#b9702b}
@media(prefers-color-scheme:dark){:root{--bg:#1b1917;--ink:#ece6db;--soft:#a0978a;--line:#37322c;--bar:#d98c42}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:860px;padding:56px 24px;background:var(--bg);color:var(--ink);font:16px/1.5 -apple-system,system-ui,sans-serif}
h1{font:600 clamp(30px,6vw,52px)/1.08 ui-serif,Georgia,serif;margin:0 0 10px;text-wrap:balance}
p{color:var(--soft);margin:0}
.years{display:flex;gap:8px;align-items:flex-end;margin:44px 0 36px;border-bottom:1px solid var(--line)}
.years button{flex:1;min-width:0;border:0;padding:0;background:none;color:var(--soft);font:13px/1.3 inherit;font-family:inherit;cursor:pointer}
.years b{display:block;color:var(--ink);font-weight:600}
.years i{display:block;background:var(--bar);border-radius:4px 4px 0 0;margin:4px 0 0}
.years span{display:block;padding:6px 0}
.years button[aria-pressed=true] span{color:var(--ink);font-weight:600}
.years.on button[aria-pressed=false] i{opacity:.3}
.tools{display:flex;gap:10px;margin-bottom:8px}
input,select{font:inherit;color:inherit;background:transparent;border:1px solid var(--line);border-radius:8px;padding:9px 12px}
input{flex:1;min-width:0}
.pick{position:relative}
.pick select{appearance:none;-webkit-appearance:none;height:100%;padding-right:38px;cursor:pointer}
.pick::after{content:"";position:absolute;right:17px;top:50%;width:7px;height:7px;margin-top:-6px;border:solid var(--soft);border-width:0 1.5px 1.5px 0;transform:rotate(45deg);pointer-events:none}
option{color:#26231e;background:#fff}
:focus-visible{outline:2px solid var(--bar);outline-offset:2px}
ul{list-style:none;margin:0;padding:0}
li{display:grid;grid-template-columns:1fr 76px 92px;gap:14px;padding:11px 0;border-bottom:1px solid var(--line);font-variant-numeric:tabular-nums}
li span{overflow-wrap:anywhere}li em{font-style:normal;color:var(--soft);text-align:right}
</style>
<h1>__TITLE__</h1><p>__SUMMARY__</p>
<div class="years" id="years"></div>
<div class="tools"><input id="find" type="search" placeholder="Find a file" aria-label="Find a file">
<span class="pick"><select id="sort" aria-label="Sort by"><option value="size">Largest</option><option value="age">Oldest</option><option value="name">Name</option></select></span></div>
<ul id="list"></ul><p id="none" hidden>No files match.</p>
<script>
const data=__DATA__;let year=null;
const $=id=>document.getElementById(id),years={};
data.forEach(d=>years[d.year]=(years[d.year]||0)+1);
const most=Math.max(...Object.values(years));
if(data.length)for(let y=Math.min(...Object.keys(years));y<=Math.max(...Object.keys(years));y++){
 const n=years[y]||0,b=document.createElement('button');b.setAttribute('aria-pressed',false);
 b.innerHTML=`<b>${n}</b><i style="height:${n?Math.max(3,n/most*130):0}px"></i><span>${y}</span>`;
 b.onclick=()=>{year=year===y?null:y;[...$('years').children].forEach(c=>c.setAttribute('aria-pressed',c===b&&year!==null));$('years').classList.toggle('on',year!==null);draw()};
 $('years').append(b)}
function draw(){
 const q=$('find').value.toLowerCase(),s=$('sort').value;
 const rows=data.filter(d=>(year===null||d.year===year)&&d.name.toLowerCase().includes(q))
  .sort((a,b)=>s==='size'?b.bytes-a.bytes:s==='age'?a.time-b.time:a.name.localeCompare(b.name));
 $('list').replaceChildren(...rows.map(d=>{const li=document.createElement('li');
  for(const[t,v]of[['span',d.name],['em',d.size],['em',d.age]]){const e=document.createElement(t);e.textContent=v;li.append(e)}return li}));
 $('none').hidden=rows.length>0}
$('find').oninput=$('sort').onchange=draw;draw();
</script></html>
"""


def to_page(items: list[Item], chosen: list[Item], now: datetime) -> str:
    rows = [{"name": i.name + ("/" if i.is_dir else ""), "bytes": i.size,
             "size": human_size(i.size), "age": human_age(i.added, now),
             "time": i.added.timestamp(), "year": i.added.astimezone().year} for i in chosen]
    title = (f"{len(chosen):,} download{'s' if len(chosen) != 1 else ''} you never opened"
             if chosen else "Nothing unopened here")
    summary = f"Out of {len(items):,}, taking up {human_size(sum(i.size for i in chosen))}."
    if chosen:
        summary += f" The oldest has waited {human_age(min(i.added for i in chosen), now)}."
    # "<" is escaped so a file name can never close the script tag.
    data = json.dumps(rows).replace("<", "\\u003c")
    return (PAGE.replace("__TITLE__", html.escape(title))
            .replace("__SUMMARY__", html.escape(summary)).replace("__DATA__", data))
