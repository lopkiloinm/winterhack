import {AbsoluteFill, Audio, Composition, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import scan from './scan.json';

const ink='#11151a', paper='#f5f3eb', orange='#ff582e';
const story=scan.groups[2];
const ease=(x:number)=>1-Math.pow(1-Math.min(1,Math.max(0,x)),4);
function Shot({n,tag,title,sub,optic}:{n:number,tag:string,title:string,sub:string,optic?:number}){
 const f=useCurrentFrame();const {fps}=useVideoConfig();const t=f/fps;
 const light=[2,4,5,7,8,9,13].includes(n);const accent=light?'#b83314':orange;
 const image=optic===undefined?null:optic===4?`eevee/${String(f+1).padStart(4,'0')}.jpg`:`lens/${optic*8*fps+f}.jpg`;
 const enter=(delay:number)=>({opacity:ease((t-delay)*1.7),transform:`translateY(${(1-ease((t-delay)*1.7))*44}px)`});
 const rows:Record<number,string[]>={2:['Scout','Filter','Editor'],3:['Google News     84','Hacker News     30'],4:['114 headlines','107 groups','5 findings'],5:story.coverage.map(x=>x.source),6:['17    Recency','35    Launch','10    Extra outlet'],7:['Headline','Publisher','Original link'],8:scan.groups.slice(0,5).map(x=>x.category+'   /   '+x.source),9:['01   Confirm access','02   Replay a customer task','03   Compare outcomes'],10:['→  JSON OpenAI','←  5 results'],11:['{','  "category": "Product",','  "score": 62,','  "owner": "Product"','}'],12:['Scout     /   Collect','Filter    /   Rank','Editor    /   Delegate'],13:['Google News','Hacker News','Fetch.ai uAgents']};
 return <AbsoluteFill style={{background:light?paper:ink,color:light?ink:paper,fontFamily:'Helvetica Neue,Arial',overflow:'hidden'}}>
 {image&&<><Img src={staticFile(image)} style={{width:'100%',height:'100%'}}/><AbsoluteFill style={{background:'linear-gradient(90deg,#06090dfc 0%,#06090dda 30%,transparent 68%)'}}/></>}
 {!image&&<div style={{position:'absolute',inset:'92px 116px',borderTop:'2px solid currentColor',borderBottom:'1px solid currentColor',opacity:.32}}/>}
 <div style={{position:'absolute',left:122,top:128,font:'25px monospace',letterSpacing:3,color:accent,...enter(.04)}}>{tag.toUpperCase()}</div>
 <div style={{position:'absolute',left:120,top:226,width:image?830:815,height:610,display:'flex',flexDirection:'column',justifyContent:'center'}}>
 <div style={{...enter(.15),fontSize:n===5?70:n===6?218:n===0?139:105,letterSpacing:'-.052em',lineHeight:1.01,fontWeight:600,whiteSpace:'pre-line'}}>{title}</div>
 <div style={{...enter(1.1),font:'italic 44px/1.2 Georgia',marginTop:40,maxWidth:740}}>{sub}</div></div>
 {rows[n]&&<div style={{position:'absolute',right:120,width:770,top:220,height:640,display:'flex',flexDirection:'column',justifyContent:'center',transform:`translateX(${12-1.5*t}px)`}}>{rows[n].map((r,i)=><div key={i} style={{...enter(.75+i*.55),font:n===11?'42px/1.3 monospace':n===8?'38px/1.3 Helvetica Neue,Arial':'49px/1.3 Helvetica Neue,Arial',whiteSpace:'pre',padding:'22px 0',borderTop:n===11?'none':'1px solid #8888',color:i===2||n===10?accent:undefined}}>{r}</div>)}</div>}
 <div style={{position:'absolute',bottom:124,left:122,font:'24px monospace',letterSpacing:2}}>{n===15?'FETCH CHAT     /     JSON OpenAI':n>=2&&n<=9?'RIVAL WATCHER     /     OPENAI SCAN     /     18 DEC 2026':'RIVAL WATCHER     /     FETCH.AI'}</div>
 <div style={{position:'absolute',height:5,bottom:0,width:`${100*(n+t/8)/16}%`,background:orange}}/>
 <AbsoluteFill style={{background:'#05080b',opacity:1-Math.min(ease(f/10),ease((191-f)/(n===15?32:7)))}}/>
 </AbsoluteFill>
}
function Film(){const {fps}=useVideoConfig();return <AbsoluteFill style={{background:ink}}>
<Audio src={staticFile('mix.wav')}/>
<Sequence name="The question" durationInFrames={8*fps}><Shot n={0} optic={0} tag="One company / Seven days" title={'114\nheadlines.'} sub="Which one changes tomorrow’s plan?"/></Sequence>
<Sequence name="Sculta • EEVEE" from={8*fps} durationInFrames={8*fps}><Shot n={1} optic={4} tag="Competitive intelligence" title={'Rival\nWatcher'} sub="Three agents. Hire them separately."/></Sequence>
<Sequence name="Request" from={16*fps} durationInFrames={8*fps}><Shot n={2} tag="Captured scan / Fetch.ai" title="Watch OpenAI" sub="One request to Editor."/></Sequence>
<Sequence name="Feeds" from={24*fps} durationInFrames={8*fps}><Shot n={3} tag="01 / Scout" title="114 sources?" sub="No. 114 headlines from two feeds."/></Sequence>
<Sequence name="Groups" from={32*fps} durationInFrames={8*fps}><Shot n={4} tag="02 / Filter" title={'Group the\nrepeats.'} sub="Match links and headline wording."/></Sequence>
<Sequence name="Example" from={40*fps} durationInFrames={8*fps}><Shot n={5} tag="Evidence / Story 03" title={story.title} sub="Two reports in one group."/></Sequence>
<Sequence name="Priority" from={48*fps} durationInFrames={8*fps}><Shot n={6} tag="Priority / Out of 100" title={String(story.score)} sub="Every point is accounted for."/></Sequence>
<Sequence name="Verification" from={56*fps} durationInFrames={8*fps}><Shot n={7} tag="Read the evidence" title={'Priority ≠\ncertainty.'} sub="Check the original reporting."/></Sequence>
<Sequence name="Brief" from={64*fps} durationInFrames={8*fps}><Shot n={8} tag="03 / Editor" title={'The first\nfive.'} sub="Up to three checks for your team."/></Sequence>
<Sequence name="Action" from={72*fps} durationInFrames={8*fps}><Shot n={9} tag="Suggested check / Product" title={'Would we\nswitch?'} sub="Benchmark the feature before changing the roadmap."/></Sequence>
<Sequence name="Chat" from={80*fps} durationInFrames={8*fps}><Shot n={10} tag="For builders / Fetch chat" title={'Skip the\ndashboard.'} sub="Send a plain-text command."/></Sequence>
<Sequence name="Contract" from={88*fps} durationInFrames={8*fps}><Shot n={11} tag="Editor / Selected JSON fields" title={'Route by\ncategory.'} sub="Keep the URL with every handoff."/></Sequence>
<Sequence name="Roles" from={96*fps} durationInFrames={8*fps}><Shot n={12} tag="Marketplace / Choose a role" title={'Only hire\nwhat’s missing.'} sub="Keep the tools you already use."/></Sequence>
<Sequence name="Trial" from={104*fps} durationInFrames={8*fps}><Shot n={13} tag="Try the same prompt" title={'No paid\nnews key.'} sub="Compare the results yourself."/></Sequence>
<Sequence name="Resolve" from={112*fps} durationInFrames={8*fps}><Shot n={14} optic={2} tag="From coverage to action" title={'Find your\nnext move.'} sub="Give your agent the evidence."/></Sequence>
<Sequence name="Close" from={120*fps} durationInFrames={8*fps}><Shot n={15} optic={3} tag="Rival Watcher" title={'Start with\nScout.'} sub="Watch your toughest competitor."/></Sequence>
</AbsoluteFill>}
export const MyComposition=()=> <Composition id="RivalWatcher" component={Film} width={1920} height={1080} fps={24} durationInFrames={3072}/>;
