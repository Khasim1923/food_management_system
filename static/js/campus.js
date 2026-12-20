/* No CDN or frontend framework. The charts read JSON serialized by Django. */
(() => {
  const menu = document.querySelector('#nav-toggle');
  const links = document.querySelector('#top-links');
  menu?.addEventListener('click', () => {
    const open = links.classList.toggle('open');
    menu.setAttribute('aria-expanded', String(open));
  });
  const source = document.querySelector('#chart-data');
  if (!source) return;
  const data = JSON.parse(source.textContent);
  const colors = ['#f9a825','#12ba88','#a78bfa'];
  const text = '#9aa8bc', grid = '#293344';
  function setup(id) {
    const canvas = document.getElementById(id);
    if (!canvas) return;
    const w = Math.max(240, canvas.clientWidth), h = 265, ratio = window.devicePixelRatio || 1;
    canvas.width = w*ratio; canvas.height = h*ratio;
    const ctx = canvas.getContext('2d'); ctx.scale(ratio,ratio);
    ctx.font = '11px Arial'; ctx.lineWidth = 1;
    return {ctx,w,h,left:34,right:12,top:13,bottom:30};
  }
  function frame(c,max,percent) {
    const {ctx,w,h,left,right,top,bottom}=c;
    const plotH=h-bottom-top, plotW=w-left-right;
    for (let i=0;i<=5;i++){
      const value=max*i/5, y=h-bottom-plotH*i/5;
      ctx.strokeStyle=grid;ctx.beginPath();ctx.moveTo(left,y);ctx.lineTo(w-right,y);ctx.stroke();
      ctx.fillStyle=text;ctx.textAlign='right';ctx.fillText((percent?value.toFixed(0)+'%':Math.round(value)),left-7,y+4);
    }
    const group=plotW/data.length;
    ctx.textAlign='center';ctx.fillStyle=text;
    data.forEach((d,i)=>ctx.fillText(d.date,left+group*(i+.5),h-8));
    return {group,plotH,y:v=>h-bottom-plotH*v/max,x:i=>left+group*(i+.5)};
  }
  function draw() {
    let c=setup('demand-chart');
    if(c){
      const max=Math.max(5,Math.ceil(Math.max(0,...data.flatMap(d=>d.meals))/5)*5);
      const f=frame(c,max,false), bw=Math.min(17,f.group/4.3);
      data.forEach((d,i)=>d.meals.forEach((v,j)=>{
        const x=f.x(i)+(j-1)*(bw+2)-bw/2,y=f.y(v);
        c.ctx.fillStyle=colors[j];c.ctx.fillRect(x,y,bw,Math.max(0,f.y(0)-y));
      }));
    }
    c=setup('waste-chart');
    if(c){
      const max=Math.max(10,Math.ceil(Math.max(7,...data.map(d=>d.waste||0))/5)*5);
      const f=frame(c,max,true),ctx=c.ctx;
      ctx.strokeStyle='#20c69a';ctx.setLineDash([5,5]);ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(c.left,f.y(7));ctx.lineTo(c.w-c.right,f.y(7));ctx.stroke();ctx.setLineDash([]);
      ctx.strokeStyle='#38bdf8';ctx.lineWidth=2.5;ctx.beginPath();let started=false;
      data.forEach((d,i)=>{if(d.waste===null){started=false;return;} if(!started){ctx.moveTo(f.x(i),f.y(d.waste));started=true;}else ctx.lineTo(f.x(i),f.y(d.waste));});
      ctx.stroke();data.forEach((d,i)=>{if(d.waste!==null){ctx.fillStyle='#38bdf8';ctx.beginPath();ctx.arc(f.x(i),f.y(d.waste),3.5,0,Math.PI*2);ctx.fill();}});
    }
  }
  draw();window.addEventListener('resize',draw);
})();
