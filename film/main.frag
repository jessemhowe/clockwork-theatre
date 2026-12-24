#version 330
in vec3 P,N,C,local;
flat in int mat;
in vec4 sh;
out vec4 frag;
uniform vec3 eye,light,dir,root;
uniform sampler2DShadow shadow;
uniform sampler2D noiseTex,ref;
uniform float time,power,ratio,red;
uniform int mirror;
float hash(vec2 p){return fract(sin(dot(p,vec2(41.61,32.48)))*999.6);}
float pattern(vec2 a){return texture(noiseTex,a).r;}
float grime(vec2 a){return .52*pattern(a*.003)+.28*pattern(a*.017)+.14*pattern(a*.076)+.06*pattern(a*.53);}
float sat(float a){return clamp(a,0.,1.);}
float vis(vec3 uv){
 if(uv.z>=1.||uv.z<=0.||min(uv.x,uv.y)<.003||max(uv.x,uv.y)>.997)return 1.;
 float r=0.;float a=hash(floor(gl_FragCoord.xy))*6.28;
 for(int i=0;i<9;i++){
 float d=float(i);r+=texture(shadow,uv+vec3(vec2(cos(a),sin(a))*(.0006*sqrt(d)),0));a+=2.4;}
 return r/9.;
}
void main(){
 if(mirror==1 && P.y<.022)discard;
 vec3 n=normalize(N),v=normalize(eye-P),base=C;
 if(dot(n,v)<0.)n=-n;
 vec2 a=local.xz+local.y*vec2(.431,.97);
 float g=grime(a*1.7),m=grime(a*8.),dust=pattern(a*1.5);
 float spec=.19,gloss=24.,ao=1.;
 vec3 extra=vec3(0.);
 if(mat==10){
 vec2 q=vec2(abs(local.x),local.y);float cheeks=exp(-dot((q-vec2(.102,-.063))/vec2(.033,.026),(q-vec2(.102,-.063))/vec2(.033,.026)));
 base=mix(base,vec3(.87,.16,.12),cheeks*.91);
 base*=.87+.13*(1.-smoothstep(.026,.082,q.y));
 float oc=length((q-vec2(.058,-.02))*vec2(1.,.96));
 base*=.64+.36*smoothstep(.042,.068,oc);
 gloss=62.;spec=.35;
 }
 if(mat==1||mat==10){base*=.87+.23*m;spec=.29;gloss=70.;}
 if(mat==2){base*=.48+.93*g;spec=.8;gloss=64.;}
 if(mat==3||mat==8){
  float rust=smoothstep(.55,.78,g+pattern(a*1.41)*.09);base=mix(base,vec3(.195,.056,.024),rust);
  base*=.14+g*.73+dust*.35;spec=.12+.23*m;gloss=16.+42.*m;
  n=normalize(n+vec3(m-.5,dust-.5,g-.5)*.19);
 }
 if(mat==4){
  float f=.8+.22*m+.15*pow(1.-sat(dot(n,v)),2.);
  base*=f;
  vec2 p=vec2(atan(local.x,local.z)*6.36,local.y*43.);
  float rib=cos(p.x*3.14159)*cos(p.y*3.14159);
  base+=vec3(.15,.09,.04)*smoothstep(.67,.9,rib);
  spec=.23;gloss=36.;
 }
 if(mat==5){spec=.19;gloss=38.;base*=(.47+m*.64)*(.70+.3*sin(atan(local.x,local.z)*194.0+3.*sin(local.y*31.)));}
 if(mat==6){spec=.64;gloss=110.;}
 if(mat==7){frag=vec4(C*(C.b<.2?3.5:1.45),1);return;}
 if(mat==8){
  vec2 p=abs(fract(P.xz*vec2(10.,6.25))-.5);
  float mask=1.-smoothstep(.345,.42,max(p.x,p.y));
  vec2 seam=abs(fract(P.xz*vec2(1.,.5))-.5);
  if(max(seam.x,seam.y)>.47)mask=0.;
  base*=1.-.86*mask;spec*=1.-.94*mask;
  ao=1.-.76*exp(-dot(P.xz-root.xz,P.xz-root.xz)*6.);
  ao*=.45+.55*smoothstep(0.,.46,2.-abs(P.x));
  if(mirror==0){
   vec2 uv=gl_FragCoord.xy/vec2(textureSize(ref,0))*ratio;
   vec2 off=vec2(m-.5,g-.5)*.033;
   extra=texture(ref,vec2(uv.x,1.-uv.y)+off).rgb*(.25+.34*m)*(1.-.87*mask);
  }
 }
 vec3 l=light-P;float d=length(l);l/=d;
 float spot=dot(dir,-l);
 float cone=smoothstep(.825,.972,spot)*(.5+.5*smoothstep(.931,.987,spot));
 cone+=.066*exp(-abs(spot-.925)*98.);
 vec3 q=sh.xyz/sh.w*.5+.5;
 q.z-=(.0008+.0008*(1.-abs(dot(n,l))))/max(d,.25);
 float shadowed=sh.w>0.&&cone>.001?vis(q):1.;
 vec3 h=normalize(v+l);
 float nl=max(0.,dot(n,l)),nv=max(.0,dot(n,v));
 float rim=pow(1.-nv,3.);
 vec3 amb=vec3(.046,.065,.093)*(.58+.42*n.y);
 vec3 back=normalize(vec3(-1.5,2.5,-2.3));
 float dn=sat(dot(n,back));
 vec3 edge=vec3(.26,.59,.76)*(.19*dn+.53*rim*dn);
 float top=.05+.48*pow(abs(cos((P.z+3.)*.392699)),14.);
 float ceiling=top*.48*sat(n.y*.65+.35)*(.25+.55*smoothstep(.5,3.3,P.y));
 vec3 cold=vec3(.27,.58,.75)*ceiling;
 vec3 lit=vec3(1.,.853,.67)*cone*power*shadowed/(1.32+.39*d*d);
 vec3 diff=(nl*.91+.09)*lit*(mat==3||mat==8?.42:.60);
 float glint=pow(sat(dot(n,h)),gloss);
 vec3 sp=lit*glint*spec*.34+.62*spec*pow(sat(dot(n,normalize(v+back))),gloss*.5)*vec3(.48,.87,1.);
 if(mat==2)sp*=mix(base,vec3(1),.36)*1.5;
 float rd=length(vec3(abs(P.x)-1.79,P.y-2.26,mod(P.z+5.,6.)-2.2));
 vec3 alarm=vec3(1.,.051,.014)*red*.38*(.52/(.18+rd*rd)+.66*rim*sat(dot(n,vec3(1.,0.,-.2))));
 vec3 color=(base*(amb+diff+cold+edge+alarm)+sp+extra+edge*.16+alarm*.052)*ao;
 float panic=smoothstep(30.5,34.,time)*(1.-smoothstep(39.7,41.,time));
 float fill=pow(1.-nv,2.75)*max(0.,dot(n,normalize(vec3(-.92,.23,.04))));
 if(mat!=3 && mat!=8){
   color+=fill*mix(vec3(.23,.3,.42),vec3(1.4,.12,.035),panic);
   color+=pow(1.-nv,3.)*max(0.,n.x)*vec3(.27,.11,.03);
   if(mat==2) color+=.11*base*(.5+.5*sin(n.y*22.));
 }
 color+=panic*vec3(.27,.004,.001)*(1.-sat(n.y))*.52*(.55+.45*sin(time*4.));
 if(mat==8)color+=.125*extra;
 float fog=1.-exp(-.029*max(0.,distance(eye,P)-1.));
 color=mix(color,vec3(.009,.018,.024),fog);
 frag=vec4(color,1.);
}
