// 전체 화면 설명 그래픽: S[장면id](t 초, T 길이, c 문장조각 시작시각[]) → SVG 문자열
const INK='#0B1B3B',BL='#2563EB',RD='#E11D48',GR='#C3CEE0',MU='#5B6B88',W='#fff';
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x));
const E=(t,a,d=.55)=>1-Math.pow(1-cl((t-a)/d),3);
const B=(t,a,d=.5)=>{let x=cl((t-a)/d);if(x<=0)return 0;const k=1.5;x-=1;return x*x*((k+1)*x+k)+1};
const L=(a,b,p)=>a+(b-a)*p;
const X=(x,y,s,z,o={})=>`<text x="${x}" y="${y}" font-size="${z}" font-weight="${o.w||800}" fill="${o.f||INK}" text-anchor="${o.a||'middle'}" opacity="${o.o??1}" letter-spacing="${o.ls??-z*.025}">${s}</text>`;
const R=(x,y,w,h,r,f,o='')=>`<rect x="${x}" y="${y}" width="${Math.max(0,w)}" height="${Math.max(0,h)}" rx="${r}" fill="${f}" ${o}/>`;
const C=(x,y,r,f,o='')=>`<circle cx="${x}" cy="${y}" r="${Math.max(0,r)}" fill="${f}" ${o}/>`;
const P=(d,s,w,o='')=>`<path d="${d}" fill="none" stroke="${s}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" ${o}/>`;
const G=(p,s,dy=40)=>`<g opacity="${cl(p)}" transform="translate(0 ${dy*(1-p)})">${s}</g>`;
const Z=(x,y,k,s,o=1)=>`<g opacity="${cl(o)}" transform="translate(${x} ${y}) scale(${k})">${s}</g>`;
const card=(x,y,w,h,s='')=>R(x,y,w,h,28,W,'filter="url(#sh)"')+s;
const N=n=>Math.round(n).toLocaleString('en-US');
const H=(t,s)=>G(E(t,0,.4),X(960,150,s,60,{w:800}),-20);
const check=(x,y,r,p,f=BL)=>C(x,y,r*p,f)+(p>.3?P(`M${x-r*.42} ${y+r*.03}L${x-r*.1} ${y+r*.35}L${x+r*.45} ${y-r*.32}`,W,r*.2):'');
const cross=(x,y,r,p,f=RD)=>C(x,y,r*p,f)+(p>.3?P(`M${x-r*.33} ${y-r*.33}L${x+r*.33} ${y+r*.33}M${x+r*.33} ${y-r*.33}L${x-r*.33} ${y+r*.33}`,W,r*.2):'');
const flag=(k,x,y,w,h)=>{const id='f'+k+x;let s='';
 if(k=='nl')['#AE1C28','#fff','#21468B'].forEach((c,i)=>s+=R(x,y+h*i/3,w,h/3+1,0,c));
 if(k=='de')['#111','#DD0000','#FFCE00'].forEach((c,i)=>s+=R(x,y+h*i/3,w,h/3+1,0,c));
 if(k=='tw')s=R(x,y,w,h,0,'#FE0000')+R(x,y,w/2,h/2,0,'#000095')+Array.from({length:12},(_,i)=>`<path transform="translate(${x+w/4} ${y+h/4}) rotate(${i*30})" d="M${-h*.045} ${-h*.12}L0 ${-h*.21}L${h*.045} ${-h*.12}Z" fill="#fff"/>`).join('')+C(x+w/4,y+h/4,h*.105,'#fff');
 if(k=='kr')s=R(x,y,w,h,0,'#fff')+`<g transform="translate(${x+w/2} ${y+h/2}) rotate(-33.7)"><path d="M${-h/4} 0A${h/4} ${h/4} 0 0 1 ${h/4} 0Z" fill="#CD2E3A"/><path d="M${-h/4} 0A${h/4} ${h/4} 0 0 0 ${h/4} 0Z" fill="#0047A0"/>`+C(-h/8,0,h/8,'#CD2E3A')+C(h/8,0,h/8,'#0047A0')+'</g>'+[[-1,-1,0],[1,-1,1],[-1,1,2],[1,1,3]].map(([a,b,n])=>`<g transform="translate(${x+w/2+a*w*.29} ${y+h/2+b*h*.29}) rotate(${a*b>0?-56:56})">`+[-1,0,1].map((r,q)=>{const br=[[0,0,0],[1,0,1],[0,1,0],[1,1,1]][n][q];return br?R(-h*.125,r*h*.06-h*.02,h*.115,h*.04,0,'#111')+R(h*.01,r*h*.06-h*.02,h*.115,h*.04,0,'#111'):R(-h*.125,r*h*.06-h*.02,h*.25,h*.04,0,'#111')}).join('')+'</g>').join('');
 if(k=='se')s=R(x,y,w,h,0,'#006AA7')+R(x+w*.3,y,w*.13,h,0,'#FECC00')+R(x,y+h*.4,w,h*.2,0,'#FECC00');
 return `<clipPath id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="18"/></clipPath><g clip-path="url(#${id})">${s}</g><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="18" fill="none" stroke="#D5DDEA" stroke-width="3"/>`};
const car=(x,y,k,f)=>Z(x,y,k,`<path d="M-150 20 C-150 -10 -130 -20 -95 -26 C-60 -62 -20 -74 25 -72 C70 -70 98 -46 118 -24 C145 -18 152 -4 150 22 Z" fill="${f}"/><path d="M-72 -28 C-46 -52 -22 -60 4 -61 L4 -28 Z M16 -61 C52 -60 76 -44 92 -28 L16 -28 Z" fill="#DCE8FF"/>`+C(-88,24,28,INK)+C(-88,24,13,'#E6ECF6')+C(90,24,28,INK)+C(90,24,13,'#E6ECF6'));
const cal=(x,y,m,d,sub,p,f=BL)=>Z(x,y,p,card(-190,-210,380,420)+`<path d="M-190 -120 V-182 a28 28 0 0 1 28 -28 H162 a28 28 0 0 1 28 28 V-120 Z" fill="${f}"/>`+X(0,-143,m,56,{f:W})+X(0,75,d,190,{w:900})+X(0,165,sub,46,{f:MU,w:700}),p);
const arrow=(x1,x2,y,p,f=BL,w=14)=>{const x=L(x1,x2,p);return p<=.02?'':P(`M${x1} ${y}H${x}`,f,w)+P(`M${x-28} ${y-28}L${x} ${y}L${x-28} ${y+28}`,f,w)};
const pill=(x,y,s,z,f,p=1)=>{const w=[...s].reduce((a,c)=>a+(c==' '?.28:/[ -~]/.test(c)?.6:.93),0)*z+z*1.3;return Z(x,y,p,R(-w/2,-z*.85,w,z*1.7,z*.85,f)+X(0,z*.35,s,z,{f:W}),p)};
const scooter=(x,y,k,f)=>Z(x,y,k,C(-34,22,15,INK)+C(36,22,15,INK)+P('M-46 4H-6L10 18H22L30 -28H18',f,13)+C(-14,-44,12,INK)+P('M-16 -26L-14 -2M-14 -20L16 -18',INK,11));
const doc=(x,y,k,t1,f=BL)=>Z(x,y,k,R(-110,-145,220,290,18,W,'filter="url(#sh)"')+R(-110,-145,220,64,18,f)+X(0,-100,t1,36,{f:W})+[-40,0,40,80].map(q=>R(-80,q,q==80?90:160,14,7,'#D5DEED')).join(''));
const stamp=(x,y,s,p,f=RD,z=100)=>p<=0?'':`<g transform="translate(${x} ${y}) rotate(-9) scale(${L(1.7,1,cl(p))})" opacity="${cl(p)}">`+(w=>R(-w/2,-z*.85,w,z*1.7,20,W,`stroke="${f}" stroke-width="13"`))([...s].length*z*.95+70)+X(0,z*.35,s,z,{f,w:900})+'</g>';
const bands=t=>{let s='';const o=(t*130)%420;for(let i=-3;i<7;i++){const x=i*420+o;s+=`<path d="M${x} 1080L${x+420} 0H${x+630}L${x+210} 1080Z" fill="#DFE9FB"/>`}return s};
function frame(id,t,T,c){const d=(t*14)%60; // 배경 점이 계속 흐름 → 정지 화면 방지
 return `<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080" font-family="PT"><defs><filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="14" stdDeviation="20" flood-color="#17305F" flood-opacity=".15"/></filter><pattern id="d" width="60" height="60" patternUnits="userSpaceOnUse" patternTransform="translate(${d} ${d})"><circle cx="30" cy="30" r="4.5" fill="#BFCEE8"/></pattern></defs><rect width="1920" height="1080" fill="#F2F6FC"/>${bands(t)}<rect width="1920" height="1080" fill="url(#d)"/><g transform="translate(960 500) scale(${1+.045*t/T}) translate(-960 -500)">${S[id](t,T,c)}</g></svg>`}
