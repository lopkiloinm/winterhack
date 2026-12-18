import moderngl as gl
from PIL import Image
from pathlib import Path
c=gl.create_standalone_context()
p=c.program(vertex_shader='''#version 330
void main(){gl_Position=vec4(vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.,0,1);}''',fragment_shader='''#version 330
uniform float t;
out vec4 outColor;
mat2 rot(float a){return mat2(cos(a),sin(a),-sin(a),cos(a));}
float expand;
vec2 sdf(vec3 p){
 float r=length(p.xy);float a=atan(p.y,p.x);vec2 ans=vec2(10,0);
 for(int i=0;i<7;i++){
 float k=float(i);float z=p.z-(k-3.)*(.32+expand);float outer=1.32-.055*k+.055*cos(k*3.14);
 float inner=.46+.065*k;float teeth=pow(.5+.5*cos(144.*a+t*(5.+k)),3.);
 vec2 q=abs(vec2(r-(inner+outer)*.5,z))-vec2((outer-inner)*.5-.023-.012*teeth,.105);
 float d=length(max(q,0.))+min(max(q.x,q.y),0.)-.021;
 if(d<ans.x)ans=vec2(d,1.+k);
 d=length(vec2(r-outer+.05,z-.125))-.012;
 if(d<ans.x)ans=vec2(d,10.);
 }
 float d=(length(p*vec3(1,1,2.8))-.62)*.35;
 if(d<ans.x)ans=vec2(d,11.);
 return ans;
}
float dist(vec3 p){return sdf(p).x;}
void main(){vec2 uv=(gl_FragCoord.xy-vec2(800,450))/900.;float u=mod(t,8.)/8.;float cut=floor(t/8.);
 expand=.06+.31*smoothstep(.04,.88,u);float angle=.2+u*1.05;float zoom=5.4+u*1.5;
 if(cut==0.){zoom=3.3+u*2.;angle=1.38-u*.68;expand=.035;}
 if(cut==2.){zoom=7.4-u*2.;angle=1.7-u*.6;expand=.42-u*.37;}
 if(cut==3.){zoom=4.8+u;angle=.64-u*.64;expand=.42*(1.-smoothstep(.1,.8,u));}
 uv.x-=.36;vec3 ro=vec3(0,0,zoom);vec3 rd=normalize(vec3(uv,-1.38));ro.xz*=rot(angle);rd.xz*=rot(angle);ro.yz*=rot(-.32);rd.yz*=rot(-.32);rd.xy*=rot(-.2);
 vec3 col=vec3(.016,.022,.028)+vec3(.14,.17,.2)*exp(-2.8*length(uv-vec2(.25,.32)));float depth=max(0.,zoom-3.1);vec2 m;vec3 pos;
 for(int i=0;i<96;i++){pos=ro+rd*depth;m=sdf(pos);if(m.x<.001||depth>zoom+4.)break;depth+=m.x*.88;}
 if(m.x<.001){vec2 e=vec2(.0015,0);vec3 n=normalize(vec3(dist(pos+e.xyy)-dist(pos-e.xyy),dist(pos+e.yxy)-dist(pos-e.yxy),dist(pos+e.yyx)-dist(pos-e.yyx)));
 vec3 v=reflect(rd,n);float rim=pow(1.-abs(dot(n,rd)),3.);float stripe=exp(-28.*abs(v.x+.36+.12*sin(t)))+exp(-9.*abs(v.y-.72));
 float marks=step(.87,cos(72.*atan(pos.y,pos.x)+t))*smoothstep(.91,.94,length(pos.xy));
 col=vec3(.055,.066,.08)+vec3(.72,.86,1.)*(stripe+.43*rim+.17*max(n.y,0.))+vec3(1.,.26,.07)*exp(-8.*abs(v.y+.52))+.26*marks*abs(n.z);
 if(m.y==10.) col=vec3(1.,.24,.045);
 if(m.y==11.)col=vec3(.03,.12,.19)+vec3(.19,.7,1.)*stripe+vec3(1.,.18,.02)*pow(max(0.,v.z),15.);
 }
 col+=vec3(.3,.045,.008)*exp(-80.*abs(uv.y+.12*sin(t)))*exp(-2.*abs(uv.x));
 col*=smoothstep(-.69,-.12,uv.x);col+=.014*fract(sin(dot(gl_FragCoord.xy,vec2(12.9,78.2))+t)*43211.);
 outColor=vec4(col,1);}
''')
v=c.vertex_array(p,[]);f=c.simple_framebuffer((1600,900));f.use();out=Path('public/lens');out.mkdir(exist_ok=True,parents=True)
for i in range(768):
    p['t'].value=i/24
    v.render(vertices=3)
    Image.frombytes('RGB',f.size,f.read()).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(out/f'{i}.jpg',quality=94)
    if i%96==0:print(i,flush=True)
