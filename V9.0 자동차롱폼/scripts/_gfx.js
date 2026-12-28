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
 if(k=='se')s=R(x,y,w,h,0,'#006AA7')+R(x+w*.3,y,w*.13,h,0,'#FECC00')+R(x,y+h*.4,w,h*.2,0,'#FECC00');
 return `<clipPath id="${id}"><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="18"/></clipPath><g clip-path="url(#${id})">${s}</g><rect x="${x}" y="${y}" width="${w}" height="${h}" rx="18" fill="none" stroke="#D5DDEA" stroke-width="3"/>`};
const car=(x,y,k,f)=>Z(x,y,k,`<path d="M-150 20 C-150 -10 -130 -20 -95 -26 C-60 -62 -20 -74 25 -72 C70 -70 98 -46 118 -24 C145 -18 152 -4 150 22 Z" fill="${f}"/><path d="M-72 -28 C-46 -52 -22 -60 4 -61 L4 -28 Z M16 -61 C52 -60 76 -44 92 -28 L16 -28 Z" fill="#DCE8FF"/>`+C(-88,24,28,INK)+C(-88,24,13,'#E6ECF6')+C(90,24,28,INK)+C(90,24,13,'#E6ECF6'));
const cal=(x,y,m,d,sub,p,f=BL)=>Z(x,y,p,card(-190,-210,380,420)+`<path d="M-190 -120 V-182 a28 28 0 0 1 28 -28 H162 a28 28 0 0 1 28 28 V-120 Z" fill="${f}"/>`+X(0,-143,m,56,{f:W})+X(0,75,d,190,{w:900})+X(0,165,sub,46,{f:MU,w:700}),p);
const arrow=(x1,x2,y,p,f=BL,w=14)=>{const x=L(x1,x2,p);return p<=.02?'':P(`M${x1} ${y}H${x}`,f,w)+P(`M${x-28} ${y-28}L${x} ${y}L${x-28} ${y+28}`,f,w)};
const pill=(x,y,s,z,f,p=1)=>{const w=[...s].reduce((a,c)=>a+(c==' '?.28:/[ -~]/.test(c)?.6:.93),0)*z+z*1.3;return Z(x,y,p,R(-w/2,-z*.85,w,z*1.7,z*.85,f)+X(0,z*.35,s,z,{f:W}),p)};
// 반원 좌석 27개
const seats=[];[[9,300],[9,410],[9,520]].forEach(([n,r])=>{for(let i=0;i<n;i++){const a=Math.PI*(1-i/(n-1));seats.push([Math.cos(a)*r,-Math.sin(a)*r,a])}});
seats.sort((a,b)=>b[2]-a[2]||b[1]-a[1]);
const hemi=(x,y,k,fn)=>Z(x,y,k,seats.map((s,i)=>{const [f,p,o]=fn(i);return C(s[0],s[1],38*p,f,o||'')}).join(''));
const VOTE=(t,st,c)=>{ // st 0 찬성 1 반대 2 기권·불참
 const a=st==0?t:99,ab=st==2?t-c[0]:-1,no=st==2?t-(c[1]??1.5):-1;
 let s=H(st==0?t:9,'12월 15일 유럽연합 표결 결과');
 s+=hemi(660,790,1,i=>{ if(i<22)return[BL,.6+.4*B(a,.25+i*.045,.35)]; if(i==22)return[ab>0?MU:GR,.6+.4*B(ab,0,.4)]; return no>0?[ '#fff',.6+.4*B(no,(i-23)*.1,.4),`stroke="${RD}" stroke-width="7" stroke-dasharray="14 10"`]:[GR,.6]});
 s+=X(660,770,N(22*E(a,.25,1)),220,{w:900,f:BL})+X(660,835,'찬성',52,{f:MU});
 const row=(y,f,n,v,p,on)=>G(p,(on?R(1270,y-68,530,130,24,'#E6EEFF'):'')+C(1325,y-3,22,f,n=='대표 불참'?`stroke="${RD}" stroke-width="6" stroke-dasharray="11 8"`:'')+X(1370,y+16,n,54,{a:'start'})+X(1770,y+22,v,72,{a:'end',w:900}));
 s+=row(330,BL,'찬성','22개국',E(a,.3),st==0);
 s+=row(470,RD,'반대','0개국',st>1?1:st==1?E(t,.1):0,st==1);
 s+=row(610,MU,'기권','1개국',ab>=0?E(ab,0):0,ab>=0&&no<0);
 s+=row(750,W,'대표 불참','4개국',no>=0?E(no,0):0,no>=0);
 return s};
const STEP=(t,st)=>{ // 42~45
 const D=[['집행위원회','공식 채택','유럽연합 행정부의 최종 결정','2027년 1월 예정'],['유럽연합 관보','게재','유럽연합의 공식 신문에 실림','실려야 효력의 근거'],['네덜란드 RDW','승인 변경','승인 범위를 유럽연합 전체로','차량 승인 기관']];
 let s=H(st?9:t,'유럽 전체에서 켜지기까지, 남은 세 단계');
 D.forEach((d,i)=>{const x=360+i*600,on=st==i+1,dn=st>i+1,p=st?1:E(t,.25+i*.22),q=on?E(t,.05,.5):0;
  s+=G(p,`<g transform="translate(${x} 510) scale(${1+.05*q}) translate(${-x} -510)">`+R(x-250,270,500,500,30,W,'filter="url(#sh)"')+(on?R(x-250,270,500,500,30,'none',`stroke="${BL}" stroke-width="${10*q}"`):'')
   +C(x,365,56,on||dn?BL:GR)+(dn?check(x,365,56,1):X(x,386,i+1,62,{f:W,w:900}))
   +X(x,510,d[0],54,{f:on||dn||!st?INK:'#8A98B3'})+X(x,592,d[1],66,{w:900,f:on||dn?BL:st?'#8A98B3':INK})
   +X(x,672,d[2],37,{w:600,f:MU,o:on?q:dn?1:.55})+(i==0?X(x,730,d[3],40,{f:BL,o:on?q:dn?1:0}):'')+'</g>');
  if(i<2)s+=arrow(x+268,x+332,520,st>i+1?1:0,BL,12)});
 return s};
const KR=(t,st)=>{const D=[['10월 22일','특례 신청','테슬라코리아'],['12월 7일','보완 서류 제출','자료가 부족하다는 지적'],['12월 18일','기술검토 회의','자동차안전연구원']];
 let s=H(st==1?t:9,'한국, 중국산 테슬라 FSD 진행 상황');const px=i=>380+i*580;
 s+=P('M200 500H1720',GR,14)+P(`M200 500H${st==1?L(200,px(0),E(t,.1,.7)):L(px(st-2),px(st-1),E(t,.05,.9))}`,BL,14);
 D.forEach((d,i)=>{const on=i<=st-1,q=i==st-1?B(t,i==st-1&&st>1?.55:.4,.5):on?1:0,u=i==st-1;
  s+=C(px(i),500,30,GR)+(on?check(px(i),500,46,q):'');
  if(on)s+=G(cl(q),X(px(i),390,d[0],u?80:62,{w:900,f:u?BL:INK})+X(px(i),650,d[1],u?66:54)+X(px(i),725,d[2],40,{f:MU,w:600}),24)});
 return s};
const wheel=(x,y,k,p)=>Z(x,y,k,C(0,0,150,'none',`stroke="${INK}" stroke-width="34"`)+P('M-140 0H140M0 0V140',INK,30)+C(0,0,42,INK)+[-1,1].map(d=>`<g transform="translate(${d*(150+120*(1-p))} -10)" opacity="${cl(p)}">`+R(-34,-62,68,124,34,'#F2B48C',`stroke="${W}" stroke-width="6"`)+'</g>').join(''));
const S={
4:(t,T,c)=>{let s=cal(430,500,'12월','15','유럽연합 표결',B(t,.05),MU);const p=E(t,.5,1.5);for(let i=0;i<7;i++){const q=B(t,.5+i*.2,.35);s+=C(710+i*83,500,30*q,BL)+(q>.5?X(710+i*83,514,i+1,40,{f:W}):'')}
 s+=G(E(t,1.9),X(960,400,'단 7일',110,{w:900,f:BL}));return s+cal(1490,500,'12월','22','독일이 먼저 인정',B(t,1.9))},
5:(t,T,c)=>{const q=E(t,c[1],.6);let s=G(E(t,.05),X(960,200,'독일 테슬라 FSD 요금',58,{f:MU}));
 s+=X(L(960,470,q),L(560,520,q),'€'+N(99*E(t,.2,.8)),L(330,230,q),{w:900})+X(L(960,470,q),L(680,640,q),'월 99유로',64,{f:MU,w:700});
 s+=arrow(770,900,470,E(t,c[1]+.35,.4))+G(E(t,c[1]+.4),X(1350,530,'약 14만 원',190,{w:900,f:BL})+X(1350,640,'한 달 구독료',64,{f:MU,w:700}));
 return s+G(E(t,c[1]+.5),X(960,760,'12월 28일 환율 1유로 1,430원 기준',38,{f:MU,w:600}))+(t>c[2]?pill(960,850,'지금 독일에서 배포 중',50,BL,B(t,c[2])):'')},
9:(t,T,c)=>{const p=E(t,.1),m=c[1]+.1,q=cl((t-m)/1.1),z=q*q*(3-2*q),k=B(t,m+1.25,.35);
 let s=G(p,card(150,180,560,640)+flag('nl',250,240,360,220)+X(430,560,'네덜란드',76,{w:900})+X(430,640,'먼저 승인한 나라',44,{f:MU,w:600}));
 s+=G(E(t,.25),card(1210,180,560,640,k>0?R(1210,180,560,640,28,'none',`stroke="${BL}" stroke-width="${10*cl(k)}"`):'')+flag('de',1310,240,360,220)+X(1490,560,'독일',76,{w:900})+X(1490,640,'12월 22일',56,{f:BL}));
 const x=L(430,1490,z),y=L(735,735,z)-230*Math.sin(Math.PI*z);
 s+=(z>0&&z<1?P(`M430 735Q960 ${735-460} 1490 735`,GR,8,'stroke-dasharray="4 22"'):'');
 s+=Z(x,y,1,R(-150,-48,300,96,18,INK)+X(0,17,'FSD 승인',50,{f:W}),E(t,.5));
 if(k>0)s+=`<g transform="translate(1490 370) rotate(-9) scale(${L(1.7,1,cl(k))})" opacity="${cl(k)}">`+R(-180,-72,360,144,20,W,`stroke="${RD}" stroke-width="12"`)+X(0,30,'인정',92,{f:RD,w:900})+'</g>';
 return s},
11:(t,T,c)=>{const q=E(t,c[1]);return G(E(t,.05),flag('nl',200,260,420,270)+X(410,650,'네덜란드',72,{w:900}))+G(E(t,.35),X(760,370,'RDW',210,{w:900,a:'start'})+X(770,460,'= 네덜란드의 차량 승인 기관',56,{a:'start',f:MU,w:700}))
 +G(E(t,1.3),X(770,600,'2026년 4월',84,{a:'start'}))+G(q,R(760,660,L(0,720,q),140,26,BL)+X(1120,756,'유럽 최초로 FSD 승인',72,{f:W,w:900}))},
12:(t,T,c)=>{const q=E(t,c[1]+.2),z=E(t,c[1]+1.2,.7);let s=H(t,'유럽연합 규정에 있는 두 갈래 길');
 s+=G(E(t,.3),card(130,390,430,280)+X(345,520,'다른 나라의',52)+X(345,600,'임시 승인',72,{w:900,f:BL}));
 s+=P(`M580 530C720 530 700 350 850 350`,GR,12,`opacity="${E(t,.7)}"`)+P(`M580 530C720 530 700 710 850 710`,z>0?BL:GR,z>0?18:12,`opacity="${E(t,.7)}" `);
 s+=G(E(t,.8),R(870,250,900,200,28,W,'filter="url(#sh)"')+X(1320,340,'유럽연합 전체 결정을 기다린다',56,{f:z>.3?'#8A98B3':INK})+X(1320,405,'표결 뒤에도 절차가 남음',40,{f:MU,w:600}));
 s+=G(q,R(870,600,900,220,28,z>0?BL:W,'filter="url(#sh)"')+X(1320,700,'자기 나라에서 먼저 인정한다',62,{f:z>.3?W:INK,w:900})+X(1320,772,'독일이 고른 길',46,{f:z>.3?'#DCE8FF':MU,w:700}));return s},
14:(t,T,c)=>{const g=(x,n,m,a,s1)=>{const p=E(t,a);let s=card(x-400,190,800,620)+X(x,290,s1,56,{f:MU,w:700})+X(x-40,520,N(L(1,n,E(t,a+.1,.9))),250,{w:900,f:BL,a:'middle'})+X(x+(n>9?130:90),520,'번째',64,{a:'start'});
  for(let i=0;i<n;i++){s+=C(x-300+(i%7)*100,640+Math.floor(i/7)*90,34*B(t,a+.2+i*.06,.3),i==n-1?RD:BL)}return G(p,s)};
  return g(500,13,27,.05,'유럽연합에서')+g(1420,14,0,c[1],'유럽 전체로는')},
15:(t,T,c)=>{let s=G(E(t,.05),flag('de',170,230,330,210)+X(335,540,'독일 인구',60,{f:MU,w:700})+X(335,660,'약 '+N(8300*E(t,.2,1.2))+'만',110,{w:900,f:BL}));
 for(let i=0;i<83;i++){const x=690+(i%14)*80,y=240+Math.floor(i/14)*92,q=B(t,.2+i*.016,.3);s+=Z(x,y,q,C(0,-17,13,BL)+`<path d="M-21 26 a21 24 0 0 1 42 0 Z" fill="${BL}"/>`)}
 return s+G(E(t,.9),X(1730,800,'사람 하나 = 100만 명',38,{a:'end',f:MU,w:600}))+(t>c[1]?pill(960,860,'지금까지 켠 유럽연합 나라 중 1위',52,INK,B(t,c[1])):'')},
21:(t,T,c)=>{const v=L(60,142,E(t,.1,c[1]+.3)),over=v>130,a=x=>Math.PI*(1-(x-0)/200),q=E(t,c[1]);const cx=L(960,560,q),cy=690,r=400;
 const pt=(x,rr)=>[cx+Math.cos(a(x))*rr,cy-Math.sin(a(x))*rr],arc=(u,w,rr)=>{const p=pt(u,rr),z=pt(w,rr);return`M${p}A${rr} ${rr} 0 0 1 ${z}`};
 let s=P(arc(0,130,r),GR,46)+P(arc(133,200,r),'#F9B4C3',46)+P(arc(0,Math.min(v,130),r),BL,46)+(over?P(arc(133,v,r),RD,46):'');
 const l=pt(130,r+85);s+=X(l[0]+20,l[1],'130',64,{w:900,f:RD});const n=pt(v,r-60);s+=P(`M${cx} ${cy}L${n}`,INK,16)+C(cx,cy,32,INK);
 s+=X(cx,cy+130,N(v),130,{w:900,f:over?RD:INK})+X(cx+185,cy+130,'km/h',52,{f:MU});
 return s+(q>0?G(q,wheel(1430,430,1.15,E(t,c[1]+.2,.7))+X(1430,750,'운전대 잡기 필수',86,{w:900,f:RD})):'')},
23:(t,T,c)=>{let s=H(t,'무선 업데이트는 차례대로');for(let i=0;i<4;i++){const y=290+i*150,p=cl((t-.3-i*.65)/1.5);s+=G(E(t,.1+i*.1),car(340,y+10,.75,p>=1?BL:'#8FA3C7')+R(520,y-26,1000,52,26,'#DDE5F2')+R(520,y-26,1000*p,52,26,BL)+(p>=1?check(1610,y,40,B(t,1.8+i*.65,.3)):X(1610,y+18,N(p*100)+'%',52,{f:MU})))}return s},
28:(t,T,c)=>{let s=cal(330,480,'12월','15','2026년',B(t,.05));s+=hemi(1230,560,.82,i=>[BL,B(t,.5+i*.04,.35)]);
 return s+G(E(t,c[1]),X(1230,680,'자동차 기술위원회',72,{w:900}))+G(E(t,c[1]+.6),X(1230,770,'유럽연합 27개국 대표가 모여',52,{f:MU,w:700})+X(1230,840,'자동차 기준을 표결하는 회의',52,{f:MU,w:700}))},
29:(t,T,c)=>VOTE(t,0,c),30:(t,T,c)=>VOTE(t,1,c),31:(t,T,c)=>VOTE(t,2,c),
33:(t,T,c)=>{const q=E(t,c[1]);let s=H(t,'통과하려면 두 가지를 모두 넘어야 합니다');
 let a='';for(let i=0;i<27;i++)a+=C(240+(i%9)*77,440+Math.floor(i/9)*84,29,i<15&&t>.4+i*.05?BL:GR);
 s+=G(E(t,.15),card(150,230,770,590)+X(535,330,'나라 수',56,{f:MU,w:700})+a+X(535,765,'27개국 중 15개국 이상',62,{w:900,f:BL}));
 const f=65*E(t,c[1]+.3,1);s+=G(q,card(1000,230,770,590)+X(1385,330,'인구',56,{f:MU,w:700})+X(1385,540,N(f)+'%',190,{w:900,f:BL})+R(1080,600,610,56,28,'#DDE5F2')+R(1080,600,6.1*f,56,28,BL)+X(1385,765,'전체 인구의 65% 이상',62,{w:900,f:BL}));return s},
34:(t,T,c)=>{const p=E(t,.2,1.2),k=c[1],b=(y,n,v,f,m,ml)=>X(180,y-70,n,56,{a:'start',f:MU,w:700})+X(1740,y-62,v,92,{a:'end',w:900,f:BL})+R(180,y-20,1560,80,40,'#DDE5F2')+R(180,y-20,1560*f*p,80,40,BL)+P(`M${180+1560*m} ${y-42}V${y+82}`,RD,8)+X(180+1560*m,y+128,ml,42,{f:RD});
 return H(t,'실제 결과는 기준을 넘겼습니다')+b(360,'찬성한 나라','22개국',22/27,15/27,'기준 15개국')+b(680,'찬성한 나라의 인구',(q=>'약 '+Math.floor(q/10000)+'억 '+N(q%10000)+'만 명')(Math.round(423*p)*100),.94,.65,'기준 65%')+(t>k?pill(700,860,'두 기준 모두 통과',56,BL,B(t,k)):'')},
37:(t,T,c)=>{ // 0 양보 1 FSD는 풀셀프드라이빙 2 완전자율주행 뜻 3 유럽에서는 TAD 4 도와준다는 뜻
 const p=E(t,c[1]-.15),z=E(t,c[3]-.1,.6),w=(x,y,l,r,k,a,f)=>G(E(t,a),X(x,y,`<tspan fill="${f}">${l}</tspan>${r}`,k,{w:900}),24);
 let s=t<c[1]+.3?`<g opacity="${1-p}">`+X(960,470,'테슬라의 양보',150,{w:900})+X(960,600,'이름부터 바꿨습니다',72,{f:MU,w:700})+'</g>':'';
 if(p>0){const x=L(960,500,z),k=L(1,.84,z);
  s+=`<g opacity="${p}" transform="translate(${x} 480) scale(${k})">`+R(-450,-330,900,680,34,W,'filter="url(#sh)"')+X(0,-215,'미국·한국 이름',48,{f:MU,w:700})+X(0,-25,'FSD',220,{w:900,f:z>.5?'#7C8AA6':INK,ls:0})
   +w(0,85,'F','ull <tspan fill="'+BL+'">S</tspan>elf-<tspan fill="'+BL+'">D</tspan>riving',74,c[1]+.35,BL)
   +(t>c[2]?G(E(t,c[2]),R(-360,150,720,140,26,z>.5?'#E8EDF6':INK)+X(0,246,'완전 자율주행',86,{f:z>.5?'#7C8AA6':W,w:900})+(z>0?P(`M-330 220H${L(-330,330,E(t,c[3]+.1,.5))}`,RD,14):'')):'')+'</g>'}
 if(z>0){s+=arrow(905,1005,480,E(t,c[3]+.1,.5));
  s+=`<g opacity="${z}" transform="translate(${L(1700,1420,z)} 480) scale(.84)">`+R(-450,-330,900,680,34,W,'filter="url(#sh)"')+R(-450,-330,900,680,34,'none',`stroke="${BL}" stroke-width="12"`)+X(0,-215,'유럽 이름',48,{f:BL,w:700})+X(0,-25,'TAD',220,{w:900,f:BL,ls:0})
   +w(0,80,'T','esla <tspan fill="'+BL+'">A</tspan>ssisted <tspan fill="'+BL+'">D</tspan>riving',64,c[3]+.35,BL)+(t>c[4]?G(E(t,c[4]),R(-360,150,720,140,26,BL)+X(0,246,'테슬라 주행 보조',80,{f:W,w:900})):'')+'</g>'}
 return s},
38:(t,T,c)=>{const q=E(t,c[1],.9),v=L(50,10,q),x0=300,w=1320;let s=H(t,'제한속도보다 얼마나 빠르게 설정할 수 있나');
 s+=X(960,430,'최대 '+N(v)+'%',220,{w:900,f:q>.5?BL:INK})+R(x0,520,w,70,35,'#DDE5F2')+R(x0,520,w*v/50*E(t,.2,.7),70,35,q>.5?BL:RD)+X(x0,655,'0%',44,{f:MU})+X(x0+w,655,'50%',44,{f:MU});
 return s+G(E(t,.9),X(960,760,'제한속도 100km 도로라면',50,{f:MU,w:700})+X(960,850,`최대 ${N(100+v)}km까지 설정`,72,{w:900}))},
41:(t,T,c)=>{let s=H(t,'유럽연합 27개국 현황');for(let i=0;i<27;i++){const x=250+(i%9)*115,y=330+Math.floor(i/9)*150,on=i<13;s+=on?check(x,y,46,B(t,.1+i*.04,.3)):C(x,y,46*B(t,.7+(i-13)*.07,.35),W,`stroke="${GR}" stroke-width="8"`)}
 return s+G(E(t,.15),X(1550,390,'켠 나라',50,{f:MU,w:700})+X(1550,480,'13곳',90,{w:900,f:BL}))+G(E(t,.9),X(1550,610,'남은 나라',50,{f:MU,w:700})+X(1550,740,N(14*E(t,.9,.8))+'곳',150,{w:900,f:RD}))},
42:(t,T,c)=>STEP(t,0),43:(t,T,c)=>STEP(t,1),44:(t,T,c)=>STEP(t,2),45:(t,T,c)=>STEP(t,3),
47:(t,T,c)=>{let s=G(E(t,.05),card(140,130,960,730)+X(200,230,'2027년 1월',70,{a:'start',w:900}));'일월화수목금토'.split('').forEach((d,i)=>s+=G(E(t,.1),X(230+i*130,310,d,38,{f:i?MU:RD,w:700})));
 for(let d=1;d<=31;d++){const k=d+4,x=230+(k%7)*130,y=385+Math.floor(k/7)*86,h=d>=25,q=h?B(t,1.3+(d-25)*.09,.35):0;s+=(h?C(x,y-14,40*q,BL):'')+X(x,y,d,42,{f:h&&q>.5?W:INK,w:700,o:E(t,.1+d*.02,.3)})}
 return s+G(E(t,1.3),X(1490,400,'무선 업데이트',64,{f:MU,w:700})+X(1490,540,'1월 말쯤',140,{w:900,f:BL}))+(t>2.1?pill(1490,680,'확정이 아닌 전망',50,INK,B(t,2.1)):'')},
48:(t,T,c)=>{const q=E(t,c[1],1.2),x=L(620,1380,q);let s=H(t,'절차가 늦어지면');s+=P('M220 560H1700',GR,16)+P('M1690 530L1720 560L1690 590',GR,16)+C(620,560,26,MU)+X(620,680,'1월 말쯤',60,{f:MU});
 if(q>0)s+=P(`M650 560H${x-60}`,RD,16,'stroke-dasharray="2 34"');s+=Z(x,430,B(t,.2),`<path d="M0 100L-50 20A80 80 0 1 1 50 20Z" fill="${q>.02?RD:BL}"/>`+C(0,-28,36,W));return s+G(q,X(1380,700,'더 밀릴 수 있음',84,{w:900,f:RD}))},
49:(t,T,c)=>{const a=c[1],q=E(t,a+.9),r=E(t,a+1.9);let s=G(E(t,.05),X(960,180,'변수: 나라마다 적용 범위가 다릅니다',62));
 s+=G(E(t,.7),flag('se',150,340,400,250)+X(350,690,'스웨덴',76,{w:900}));
 s+=G(q,card(680,280,500,540,R(680,280,500,540,28,'none',`stroke="${BL}" stroke-width="8"`))+car(930,470,1.25,BL)+X(930,630,'새 차',80,{w:900})+check(930,730,52,B(t,a+1.1,.35)));
 return s+G(r,card(1260,280,500,540)+car(1510,470,1.25,'#9AA9C4')+X(1510,630,'이미 산 차',74,{w:900,f:MU})+cross(1510,730,52,B(t,a+2.1,.35)))},
56:(t,T,c)=>{const p=E(t,.2,1.4),v=76.7*p,r=250,q=2*Math.PI*r;let s=`<g transform="rotate(-90 560 510)"><circle cx="560" cy="510" r="${r}" fill="none" stroke="#DDE5F2" stroke-width="96"/><circle cx="560" cy="510" r="${r}" fill="none" stroke="${BL}" stroke-width="96" stroke-dasharray="${q*v/100} ${q}"/></g>`;
 s+=X(560,545,v.toFixed(1)+'%',116,{w:900});s+=G(E(t,.1),X(1350,260,'한국에 등록된 테슬라 가운데',56,{f:MU,w:700}));
 return s+G(E(t,1),X(1350,400,'중국 상하이 생산',100,{w:900,f:BL}))+G(E(t,1.8),car(1130,570,1,BL)+X(1130,680,'모델3',64)+car(1570,570,1,BL)+X(1570,680,'모델Y',64))},
57:(t,T,c)=>{const q=E(t,c[1]),tg=(x,y,on,p)=>R(x-120,y-60,240,120,60,on?BL:'#9AA9C4')+C(x+(on?1:-1)*60*p,y,48,W);
 return G(E(t,.05),card(170,200,740,620)+X(540,320,'미국산 테슬라',68,{w:900})+car(540,470,1.2,BL)+tg(540,620,1,L(-1,1,E(t,.6,.4)))+X(540,760,'FSD 사용 중',66,{w:900,f:BL}))
 +G(q,card(1010,200,740,620)+X(1380,320,'중국산 테슬라',68,{w:900})+car(1380,470,1.2,'#9AA9C4')+tg(1380,620,0,1)+X(1380,760,'18만여 대 사용 불가',66,{w:900,f:RD}))},
58:(t,T,c)=>KR(t,1),59:(t,T,c)=>KR(t,2),60:(t,T,c)=>KR(t,3),
62:(t,T,c)=>{let s=G(E(t,.05),X(520,360,'네덜란드 검증 기간',58,{f:MU,w:700})+X(520,590,N(18*E(t,.2,1.5))+'개월+',190,{w:900,f:BL})+X(520,700,'서류 분석부터 실제 도로 시험까지',44,{f:MU,w:600}));
 for(let i=0;i<18;i++){const x=1080+(i%6)*125,y=320+Math.floor(i/6)*170,q=B(t,.2+i*.09,.3);s+=R(x-52,y-62,104,124,18,'#DDE5F2')+Z(x,y,q,R(-52,-62,104,124,18,BL)+X(0,18,i+1,52,{f:W}))}return s},
66:(t,T,c)=>{const b=(x,l1,l2,a,f,g)=>Z(x,480,B(t,a),R(-250,-200,500,400,32,f,'filter="url(#sh)"')+X(0,-20,l1,60,{f:g,w:800})+X(0,75,l2,74,{f:g,w:900}),E(t,a,.3));
 return H(t,'독일이 보여 준 방식')+b(330,'네덜란드','검증 인정',.2,W,INK)+G(E(t,c[1]-.2),X(645,515,'+',120,{f:MU}))+b(960,'독일만의','조건 추가',c[1],W,INK)+G(E(t,c[1]+.6),X(1275,515,'=',120,{f:MU}))+b(1590,'빠르게','배포 시작',c[1]+.8,BL,W)}
};
const bands=t=>{let s='';const o=(t*130)%420;for(let i=-3;i<7;i++){const x=i*420+o;s+=`<path d="M${x} 1080L${x+420} 0H${x+630}L${x+210} 1080Z" fill="#DFE9FB"/>`}return s};
function frame(id,t,T,c){const d=(t*14)%60; // 배경 점이 계속 흐름 → 정지 화면 방지
 return `<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080" font-family="PT"><defs><filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="14" stdDeviation="20" flood-color="#17305F" flood-opacity=".15"/></filter><pattern id="d" width="60" height="60" patternUnits="userSpaceOnUse" patternTransform="translate(${d} ${d})"><circle cx="30" cy="30" r="4.5" fill="#BFCEE8"/></pattern></defs><rect width="1920" height="1080" fill="#F2F6FC"/>${bands(t)}<rect width="1920" height="1080" fill="url(#d)"/><g transform="translate(960 500) scale(${1+.045*t/T}) translate(-960 -500)">${S[id](t,T,c)}</g></svg>`}
