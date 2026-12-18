import {AbsoluteFill, Audio, Composition, Img, Sequence, interpolate, random, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import spots from '../spots.json';

const colors = {Aurora:'#71efc5', Krampus:'#ff6750', Polaris:'#ffcc66', Prism:'#bd9aff', Frost:'#86dfff', Claus:'#ff9357'};
type Theme = keyof typeof colors;
type Brief = {theme:Theme; title:string; message:string; narrated:boolean};
const ink='#09172b', paper='#fff6df';
const ramp=(t:number,a:number,b:number)=>interpolate(t,[a,b],[0,1],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});
const ease=(x:number)=>1-(1-x)**4;
const star='M0 -52 Q4 -5 38 0 Q4 5 0 52 Q-4 5 -38 0 Q-4 -5 0 -52';

function Lodge({t}:{t:number}){
 return <g transform={`translate(0 ${180*(1-ease(ramp(t,0,2)))})`}>
  <path d="M-105 100V-40L0 -130 105 -40V100Z" fill="#a23724"/>
  <path d="M0 -130L105 -40V100H0Z" fill="#642536"/>
  <path d="M-134 -24L0 -149 134 -24" fill="none" stroke={paper} strokeWidth={23}/>
  {[-68,0,68].map((x,i)=><g key={i} transform={`translate(${x} 10)`}><rect x={-19} width={38} height={64} fill={t>1+i*.34?'#ffcd67':ink}/><path d="M0 0V64M-19 30H19" stroke={ink} strokeWidth={5}/></g>)}
  <circle cy={-57} r={20} fill="#ffdc88"/>
 </g>;
}

function Emblem({theme,t}:{theme:Theme;t:number}){
 const hue=colors[theme];
 const p=ease(ramp(t,0,1.1));
 const light=ramp(t,1,3);
 switch(theme){
 case 'Aurora':return <g><Lodge t={t}/>{Array.from({length:5},(_,i)=><path key={i} d={`M-380 ${-145-i*15} Q-80 ${-295+60*Math.sin(t+i*.2)} 70 -208 T380 -245`} stroke={hue} strokeWidth={6} strokeOpacity={.8-i*.12} fill="none" pathLength={1} strokeDasharray={`${light} 1`}/>)}</g>;
 case 'Krampus':return <g transform={`rotate(${-7+Math.sin(t*3)*3})`}>
  {[-1,1].map(s=><path key={s} transform={`scale(${s} ${p})`} d="M73 -52Q222 -104 162 -248Q158 -146 55 -135" fill={paper}/>)}
  <path d="M-152 -110L0 -150 152 -110 112 48 0 143 -112 48Z" fill={hue}/><path d="M-118 -57L-15 -24 -47 5H-90ZM118 -57L15 -24 47 5H90Z" fill={ink}/>
  <path d={`M-52 48 Q0 ${50+42*light} 52 48`} fill="none" stroke={ink} strokeWidth={13}/>
  <path d="M-42 56L-28 88 -22 62M42 56L28 88 22 62" fill={paper}/></g>;
 case 'Polaris':return <g>{[105,161,208].map(r=><circle key={r} r={r} fill="none" stroke={paper} strokeOpacity={.55} strokeDasharray="3 11" strokeWidth={4}/>)}<g transform={`rotate(${280*(1-p)+18*Math.sin(t*2)})`}><path d="M-38 0L0 -203 38 0Z" fill={hue}/><path d="M-38 0L0 203 38 0Z" fill={paper}/></g><circle r={22} fill={ink}/><path d={star} transform={`translate(${200*Math.cos(t)} ${200*Math.sin(t)}) scale(.6)`} fill={hue}/></g>;
 case 'Prism':return <g><path d="M-900 0H-82" stroke={paper} strokeWidth={13}/>{['#ff643d','#ffb84b','#daff92','#5deabe','#76bdff',hue].map((c,i)=><path key={i} d={`M80 0L980 ${(i-2.5)*145*(.7+.3*Math.sin(t))}`} stroke={c} strokeWidth={22} pathLength={1} strokeDasharray={`${p} 1`}/>)}<path d="M0 -196L185 130H-185Z" fill="#abbeff44" stroke={paper} strokeWidth={8}/><path d="M0 -196V55L185 130M0 55L-185 130" fill="none" stroke={hue} strokeWidth={4}/></g>;
 case 'Frost':return <g><ellipse cy={112} rx={235*p} ry={41*p} fill={hue}/><Lodge t={t}/><circle cy={-38} r={216} fill="none" stroke={paper} strokeWidth={5} pathLength={1} strokeDasharray={`${light} 1`}/><path d="M-160 -85Q-137 -182 -44 -205" stroke={paper} strokeWidth={18} strokeLinecap="round" fill="none"/></g>;
 case 'Claus':return <g>{Array.from({length:6},(_,i)=><g key={i} transform={`rotate(${i*60+t*12})`}><path d="M0 0Q80 -120 0 -198" fill="none" stroke={paper} strokeDasharray="6 9" strokeWidth={3}/><circle cy={-198} r={18} fill={paper}/><circle cy={-198*(1-(t*.62+i/6)%1)} r={11} fill={hue}/></g>)}<rect x={-78} y={-62} width={156} height={134} fill="#c43b2d"/><path d="M0 -62V72M-78 -16H78M0 -62C-148 -164 -50 -198 0 -62C148 -164 50 -198 0 -62" stroke={hue} fill="none" strokeWidth={20}/></g>;
 }
}

function Alps({theme}:{theme:Theme}){
 const f=useCurrentFrame(), {fps}=useVideoConfig(), t=f/fps, hue=colors[theme];
 return <svg viewBox="0 0 1920 1080" style={{position:'absolute',inset:0}}>
  <defs><linearGradient id="sky" x2="0" y2="1"><stop stopColor={ink}/><stop offset=".5" stopColor="#163556"/><stop offset="1" stopColor={hue}/></linearGradient><radialGradient id="halo"><stop stopColor={hue} stopOpacity=".36"/><stop offset="1" stopColor={hue} stopOpacity="0"/></radialGradient></defs>
  <rect width={1920} height={1080} fill="url(#sky)"/><circle cx={960} cy={480} r={670} fill="url(#halo)"/>
  {Array.from({length:56},(_,i)=><path key={i} d={star} fill={paper} transform={`translate(${random(i)*1920} ${random(i+72)*650}) scale(${.04+.07*random(i+98)+.03*Math.sin(i+t*3)})`}/>)}
  <g transform={`translate(${-t*6} 0)`}><path d="M0 630L290 308 790 787 1200 809 1660 346 2120 720V1080H0Z" fill="#325273"/><path d="M0 630L290 308 478 488 320 407 379 540 263 429Z M1370 586L1660 346 1930 566 1698 447 1612 560 1641 406Z" fill="#d0e1ea"/></g>
  <g transform={`translate(960 ${453-70*ramp(t,9,11)}) scale(${(.87+.13*ease(ramp(t,0,2)))*(1-.39*ease(ramp(t,9,11)))})`}><Emblem theme={theme} t={t}/></g>
  <path d="M0 540Q900 980 1920 580V1080H0Z" fill="#162c43"/>
  {[-1,1].map(s=><g key={s} transform={`translate(960 0) scale(${s} 1)`}>{Array.from({length:26},(_,i)=><path key={i} d="M0 -400L-62 -225H-36L-102 -99H-64L-139 0H139L64 -99H102L36 -225H62Z" transform={`translate(${530+i*32-t*9} ${830+80*random(i)}) scale(${.3+i*.05+random(i)*.5})`} fill={ink}/>)}</g>)}
  <path d="M0 742Q900 926 1920 714V1080H0Z" fill={ink}/>
  {Array.from({length:116},(_,i)=><circle key={i} cx={(random(i+300)*2150+t*(28+i%17))%2150-100} cy={(random(i+123)*1130+t*(34+i%79))%1130-20} r={1+i%5} opacity={.24+random(i)*.5} fill={paper}/>)}
 </svg>;
}

function Optics({theme}:{theme:Theme}){
 const f=useCurrentFrame(),{fps}=useVideoConfig();
 return <AbsoluteFill style={{clipPath:`inset(${50*(1-Math.min(ramp(f/fps,0,.23),1-ramp(f/fps,2.7,3)))}% 0)`}}>
 <Img src={staticFile(`eevee/${String(1+Math.floor(191*f/(3*fps))).padStart(4,'0')}.jpg`)} style={{width:'100%',height:'100%',objectFit:'cover',transform:`scale(${1.35-.32*f/(3*fps)}) rotate(${f*.16}deg)`}}/>
 <AbsoluteFill style={{background:colors[theme],mixBlendMode:'color',opacity:.74}}/></AbsoluteFill>;
}

function Type({line,small=false}:{line:string;small?:boolean}){
 const f=useCurrentFrame(),{fps}=useVideoConfig(), p=ease(ramp(f/fps,0,.8));
 return <AbsoluteFill style={{alignItems:'center',justifyContent:'center',transform:`translateY(${(small?350:202)+60*(1-p)}px)`,opacity:p,color:paper,fontFamily:small?'Georgia':'Helvetica Neue,Arial',fontStyle:small?'italic':'normal',fontWeight:small?400:800,fontSize:Math.min(small?78:189,1610/(line.length*.76)),letterSpacing:small?0:-4,textShadow:'0 6px 24px #071420'}}>{line}</AbsoluteFill>;
}

function Winter({theme,title,message,narrated}:Brief){
 const {fps}=useVideoConfig();
 return <AbsoluteFill style={{background:ink}}>
  <Alps theme={theme}/>
  <Sequence name="Optical interlude" from={5*fps} durationInFrames={3*fps}><Optics theme={theme}/></Sequence>
  <Sequence name="Opening line" durationInFrames={5*fps}><Type line={message} small/></Sequence>
  <Sequence name="Reveal" from={9*fps}><Type line={title.toUpperCase()}/></Sequence>
  <Sequence name="Signature" from={10*fps}><Type line={message} small/></Sequence>
  <div style={{position:'absolute',top:75,width:'100%',textAlign:'center',font:'bold 27px Helvetica Neue, Arial',letterSpacing:10,color:paper}}>NORTHSTAR  /  {narrated && theme!=='Aurora'?'CONCEPT FILM':'WINTER STUDIO'}</div>
  <Audio src={staticFile(`${narrated?theme:'Instrumental'}.mp3`)}/>
 </AbsoluteFill>;
}
export const WinterFilms=()=> <>{(Object.keys(colors) as Theme[]).map(theme=><Composition key={theme} id={theme} component={Winter} defaultProps={{theme,title:theme,message:spots[theme][0],narrated:true}} width={1920} height={1080} fps={24} durationInFrames={360}/>)}</>;
