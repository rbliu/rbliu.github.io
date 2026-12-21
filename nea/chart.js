'use strict';
(() => {
  const $ = id => document.getElementById(id);
  const tr = (zh, en) => english ? en : zh;
  const names = {'美国':'United States','欧洲':'Europe','中国':'China','日本':'Japan','俄罗斯':'Russia',
    '巴西':'Brazil','澳大利亚':'Australia','南非':'South Africa','智利':'Chile','阿根廷':'Argentina',
    "亚美尼亚": "Armenia", "格鲁吉亚": "Georgia", "蒙古国": "Mongolia", "摩洛哥": "Morocco", "纳米比亚": "Namibia", "阿尔及利亚": "Algeria", "阿塞拜疆": "Azerbaijan", "玻利维亚": "Bolivia", "哥伦比亚": "Colombia", "古巴": "Cuba", "厄瓜多尔": "Ecuador", "埃及": "Egypt", "印度": "India", "印度尼西亚": "Indonesia", "以色列": "Israel", "哈萨克斯坦": "Kazakhstan", "马达加斯加": "Madagascar", "马来西亚": "Malaysia", "墨西哥": "Mexico", "新西兰": "New Zealand", "阿曼": "Oman", "巴基斯坦": "Pakistan", "秘鲁": "Peru", "沙特阿拉伯": "Saudi Arabia", "塔吉克斯坦": "Tajikistan", "泰国": "Thailand", "土耳其": "Turkey", "阿联酋": "United Arab Emirates", "乌拉圭": "Uruguay", "乌兹别克斯坦": "Uzbekistan", "委内瑞拉": "Venezuela",
    '韩国':'South Korea','加拿大':'Canada','国际合作':'International','待核实':'Unassigned'};
  const label = k => tr(k, names[k] || k);
  const extras = ['国际合作','待核实'];
  const num = n => n.toLocaleString('en-US');
  const share = n => n && n/total < 0.0001 ? '<0.01%' : (100*n/total).toFixed(2)+'%';
  const pad = n => String(n).padStart(2,'0');
  function priorMonth() {
    const bj = new Date(Date.now() + 8*3600000);
    return new Date(Date.UTC(bj.getUTCFullYear(),bj.getUTCMonth(),0)).toISOString().slice(0,7);
  }
  function move(ym, n) {
    const [y,m] = ym.split('-').map(Number);
    return new Date(Date.UTC(y,m-1+n,1)).toISOString().slice(0,7);
  }
  const q = new URLSearchParams(location.search);
  let data, ym, latest, total, rows, others, end, ticks, widthOf, methodText;
  let english = q.get('lang')==='en', yearly = q.get('mode')==='year';
  const small = window.matchMedia('(max-width:600px)');
  const el = (parent, tag, cls, text) => {
    const child = document.createElement(tag);
    if (cls) child.className = cls;
    if (text!==undefined) child.textContent = text;
    parent.append(child);
    return child;
  };
  function selectLabels() {
    $('nea').lang = tr('zh-CN','en');
    $('language').textContent = tr('English','中文');
    document.querySelectorAll('#nea [data-en]').forEach(e=>{
      if (!e.dataset.zh) e.dataset.zh = e.textContent;
      e.textContent = tr(e.dataset.zh,e.dataset.en);
    });
    for (const [id,zh,en] of [['yr','年份','Year'],['mo','月份','Month'],['back','上个月','Previous month'],['next','下个月','Next month'],['scale','条形图刻度','Chart scale']])
      $(id).setAttribute('aria-label',tr(zh,en));
    const [y,m]=ym.split('-').map(Number);
    $('yr').replaceChildren(); $('mo').replaceChildren();
    for(let year=+latest.slice(0,4);year>=+data.first.slice(0,4);--year)
      $('yr').add(new Option(year+tr(' 年',''),year,false,y===year));
    for(let i=1;i<=12;i++){
      const option = new Option(tr(i+' 月',new Date(2000,i-1,1).toLocaleString('en-US',{month:'short'})),pad(i),false,i===m);
      const month = y+'-'+pad(i);
      option.disabled = month<data.first || month>latest;
      $('mo').add(option);
    }
    $('back').disabled = ym===data.first;
    $('latest').disabled = $('next').disabled = ym===latest;
    $('yearly').setAttribute('aria-pressed',yearly);
    $('all').setAttribute('aria-pressed',!yearly);
  }
  function compute() {
    const grouped = new Map();
    let thisMonth=0;
    for(const [key,regions] of Object.entries(data.months)){
      if(key>ym || (yearly && key.slice(0,4)!==ym.slice(0,4))) continue;
      for(const [region,sites] of Object.entries(regions)){
        if(!grouped.has(region)) grouped.set(region,{region,n:0,st:new Map(),types:[0,0,0]});
        const row=grouped.get(region);
        for(const [code,types] of Object.entries(sites)){
          const n=types[0]+types[1]+types[2];
          row.st.set(code,(row.st.get(code)||0)+n);
          row.n+=n;
          types.forEach((v,i)=>row.types[i]+=v);
          if(key===ym) thisMonth+=n;
        }
      }
    }
    const groups=[...grouped.values()].sort((a,b)=>b.n-a.n || (a.region<b.region?-1:1));
    total=groups.reduce((s,r)=>s+r.n,0);
    rows=groups.filter(r=>!extras.includes(r.region));
    others=groups.filter(r=>extras.includes(r.region));
    rows.forEach((r,i)=>r.rank=i && r.n===rows[i-1].n ? rows[i-1].rank : i+1);
    const [y,m]=ym.split('-').map(Number);
    end = new Date(Date.UTC(y,m,0)).toISOString().slice(0,10);
    $('headline').textContent=tr('截至 '+end+' 全球'+(yearly?'当年':'历年')+'累计发现',
      (yearly?'Year to date':'All time')+' through '+end);
    $('total').textContent=num(total);
    $('unit').textContent=tr('颗','NEAs');
    $('interval').textContent=tr('当月新增 '+num(thisMonth)+' 颗',num(thisMonth)+' discovered in '+ym);
    const max=rows[0]?.n||1, log=$('scale').value==='log';
    const ceiling=log?Math.pow(10,Math.max(1,Math.ceil(Math.log10(max+1)))):max;
    widthOf=n=>log?Math.log10(1+n)/Math.log10(ceiling):n/max;
    ticks=log?[0,1,10,100,1000,10000].filter(v=>v<=max && (!small.matches || v===0 || (max<100 && v===1) || v===100 || v===10000)):
      [...new Set([0,Math.round(max/2),max])];
    if(small.matches && !log && max>999) ticks=[0,Math.round(max/2)];
    methodText=log?tr('对数刻度 log₁₀(1 + 数量)','Log scale, log₁₀(1 + count)'):tr('线性刻度','Linear scale');
    $('hint').textContent=methodText+tr('。点击条形查看台站明细。','. Select a bar to see stations.');
  }
  function draw() {
    const plot=$('plot'); plot.replaceChildren();
    if(!rows.length) el(plot,'p','',tr('所选时段没有可排名的发现记录。','No ranked discoveries in this period.'));
    else {
      const h=el(plot,'div','heads r');
      el(h,'span','index','#'); el(h,'span','',tr('国家或地区','Origin'));
      const scale=el(h,'span','tick-zone');
      for(const t of ticks) el(scale,'span','tick',num(t)).style.left=100*widthOf(t)+'%';
      el(h,'span','num',tr('数量','Count')); el(h,'span','share',tr('占比','Share'));
    }
    for(const {rank,region,n,types,st} of rows) {
      const entry=el(plot,'details','entry '+(region==='中国'?'cn':rank===1?'top':''));
      const summary=el(entry,'summary','r');
      el(summary,'span','index',rank); el(summary,'span','label',label(region));
      const track=el(summary,'span','track');
      for(const t of ticks) el(track,'i','gridline').style.left=100*widthOf(t)+'%';
      el(track,'span','bar').style.width=100*widthOf(n)+'%';
      el(summary,'span','num',num(n)); el(summary,'span','share',share(n));
      const detail=el(entry,'div','breakdown');
      el(detail,'p','', 'Aten '+num(types[0])+'  /  Apollo '+num(types[1])+'  /  Amor '+num(types[2]));
      el(detail,'p','',tr('MPC 台站代码及常见署名','MPC codes and representative credits'));
      for(const [k,count] of [...st].sort((a,b)=>b[1]-a[1]||a[0].localeCompare(b[0]))) {
        const station=el(detail,'div','station');
        el(station,'b','',k);
        el(station,'span','',data.stations[region+':'+k]||k);
        el(station,'b','',num(count));
      }
    }
    const misc=$('misc');misc.replaceChildren();
    if(others.length){
      el(misc,'div','',tr('单列（计入全球总数，不参与排名）','Included in the global total, outside the ranking'));
      for(const r of others) el(misc,'div','',label(r.region)+'  '+num(r.n)+tr(' 颗','')+'  ('+[...r.st].map(([k,n])=>k+' × '+n).join(', ')+')');
    }
    const notes=$('method');notes.replaceChildren();
    for (const [zh,en] of [
      ['逐颗按 MPC 发现日期统计，历年累计从 1898 年 8 月起，当年累计从所选年份 1 月起，均截至所选月末。Aten 表包括 Atira，不含近地彗星。','Counts use MPC discovery dates through the selected month, starting in August 1898 or January of the selected year. The Aten list includes Atiras. Near-Earth comets are excluded.'],
      ['按巡天项目或发现团队归属，同一颗只计一次。欧洲整体计列，含英国、欧洲航天局和西班牙 Y89。俄罗斯单列。无法核实项目主导国时，按发现台站所在地统计。例如 2025 WF 计入智利。已确认的国际合作项目单列，主导国和台址均不明时列为待核实。','Each asteroid is assigned once, by survey or discovery team. Europe includes the UK, ESA and station Y89. Russia is separate. When the survey origin cannot be verified, we use the discovery site (e.g. Chile for 2025 WF). Confirmed joint projects and records without either attribution are listed separately.'],
      ['每月 1 日用最新目录重算。历史数字会因新确认、轨道更新或发现权修订而变化，月末附近的发现可能延后收录。占比以全球总数为分母。此排名由本站整理。','Updated on the first of each month from the latest catalog. Confirmations, orbital changes and revised credits can alter past totals. Discoveries may appear with a delay. Shares use the global total. Rankings are compiled by this site.']
    ]) el(notes,'p','',tr(zh,en));
    $('credit').textContent='Minor Planet Center  /  '+tr('目录更新 ','Catalog ')+data.sources['Atens.html']+'  /  '+tr('归属规则 ','Rules ')+'v'+data.rules;
  }
  function render(next=ym){
    ym=next<data.first?data.first:next>latest?latest:next;
    selectLabels();compute();draw();
    const u=new URL(location.href);
    for(const [k,v] of Object.entries({month:ym===latest?'':ym,mode:yearly?'year':'',lang:english?'en':'',scale:$('scale').value==='linear'?'linear':''}))
      if(v)u.searchParams.set(k,v);else u.searchParams.delete(k);
    history.replaceState(null,'',u);
    $('notice').hidden=latest>=priorMonth();
    $('notice').textContent=tr('上月底数据尚未发布。最近可用月份为 ','Update pending. Latest available month is ')+latest;
  }
  function download(blob,ext){
    const url=URL.createObjectURL(blob),a=document.createElement('a');
    a.href=url;a.download='NEA-'+ym+'-'+(yearly?'YTD':'cumulative')+'.'+ext;
    a.click();setTimeout(()=>URL.revokeObjectURL(url),10000);
  }
  function csv(){
    const lines=[[tr('截止日期','Through'),tr('统计范围','Period'),tr('排名','Rank'),tr('国家或地区','Origin'),tr('数量','Count'),'Aten','Apollo','Amor',tr('全球总计','Global total')]];
    for(const r of [...rows,...others]) lines.push([end,yearly?'YTD':'All time',r.rank||'',label(r.region),r.n,...r.types,total]);
    download(new Blob(['\uFEFF'+lines.map(line=>line.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}),'csv');
  }
  function save(){
    const canvas=document.createElement('canvas');
    const height=247+rows.length*46;
    canvas.width=2160;canvas.height=height*2;
    const ctx=canvas.getContext('2d');ctx.scale(2,2);
    const rect=(x,y,w,h,col)=>{ctx.fillStyle=col;ctx.fillRect(x,y,w,h)};
    const txt=(s,x,y,size,color='#14344b',align='left',weight='normal')=>{
      ctx.fillStyle=color;ctx.font=weight+' '+size+'px "Segoe UI", "Microsoft YaHei", sans-serif';ctx.textAlign=align;ctx.fillText(s,x,y);
    };
    rect(0,0,1080,height,'#ffffff');rect(0,0,1080,109,'#102c45');
    txt(tr('近地小行星发现统计','Near-Earth Asteroid Discoveries'),33,45,29,'white','left','bold');
    txt($('headline').textContent+'   '+num(total)+' '+$('unit').textContent,33,84,19,'#b8eceb');
    txt(methodText,1042,83,16,'#cfe0ec','right');
    txt(tr('主导国或地区','Survey origin'),33,141,16);
    txt(tr('数量','Count'),933,141,16,'#14344b','right');txt(tr('占比','Share'),1043,141,16,'#14344b','right');
    for(const tick of ticks){
      const x=238+widthOf(tick)*596;
      txt(num(tick),x,141,13,'#486272','center');rect(x,154,1,46*rows.length,'#d4e1e7');
    }
    rows.forEach(({rank,region,n},i)=>{
      const y=182+i*46;
      txt(rank,34,y,16,'#526978');txt(label(region),77,y,19);
      rect(238,y-17,Math.max(1,widthOf(n)*596),21,region==='中国'?'#0b8a86':rank===1?'#163e58':'#397497');
      txt(num(n),933,y,19,'#183950','right','bold');txt(share(n),1043,y,17,'#526978','right');
    });
    rect(33,height-84,1010,1,'#ccdce6');
    txt(others.length?tr('单列  ','Outside ranking  ')+others.map(r=>label(r.region)+' '+r.n).join('    '):'',33,height-52,16);
    txt('Minor Planet Center   /   '+data.sources['Atens.html']+'   /   rbliu.github.io/nea/   /   v'+data.rules,33,height-20,14,'#556f82');
    canvas.toBlob(blob=>download(blob,'png'));
  }
  async function get(url) {
    const response=await fetch(url,{cache:'no-cache',signal:AbortSignal.timeout(14000)});
    if(!response.ok)throw Error('HTTP '+response.status);
    const body=await response.json();
    if(body.schema!==1 || !body.months[body.cutoff.slice(0,7)] || !body.total) throw Error('Invalid data');
    return body;
  }
  async function init(){
    // Pages builds can lag behind an Actions commit. Try the public repository only when stale.
    const last=priorMonth();
    data=await get('./data.json').catch(()=>null);
    if(!data || data.cutoff.slice(0,7)<last){
      const newer=await get('https://raw.githubusercontent.com/rbliu/rbliu.github.io/master/nea/data.json').catch(()=>null);
      if(newer && (!data || newer.cutoff>data.cutoff))data=newer;
    }
    if(!data)throw Error('Data unavailable');
    latest=data.cutoff.slice(0,7)<last?data.cutoff.slice(0,7):last;
    $('scale').value=q.get('scale')==='linear'?'linear':'log';
    $('yr').onchange=$('mo').onchange=()=>render($('yr').value+'-'+$('mo').value);
    $('back').onclick=()=>render(move(ym,-1));
    $('next').onclick=()=>render(move(ym,1));
    $('latest').onclick=()=>render(latest);
    $('language').onclick=()=>{english=!english;render()};
    $('all').onclick=()=>{yearly=false;render()};
    $('yearly').onclick=()=>{yearly=true;render()};
    $('scale').onchange=()=>render();
    $('csv').onclick=csv;$('save').onclick=save;
    small.addEventListener('change',()=>render());
    const request=q.get('month');
    render(/^\d{4}-(0[1-9]|1[0-2])$/.test(request)?request:latest);
  }
  init().catch(error=>{
    $('headline').textContent='数据暂不可用，请稍后刷新。 Data unavailable. Please reload.';
    console.error(error);
  });
})();
