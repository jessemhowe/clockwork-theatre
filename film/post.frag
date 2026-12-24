#version 330
in vec2 uv;
out vec4 frag;
uniform sampler2D scene,depth,art;
uniform float time,fade,card,ratio;
uniform vec2 aim;
uniform mat4 ray;
uniform vec3 origin,beam;
uniform sampler2D dust;
float rng(vec2 p){vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
void main(){
 vec2 v=uv-.5;vec2 q=uv+v*dot(v,v)*.037;
 vec2 px=1./vec2(textureSize(scene,0));
 float z=.035/max(.00001,1.000637-texture(depth,q).r);
 float a=rng(floor(gl_FragCoord.xy))*6.2832;
 float oc=0.;
 vec3 rgb=texture(scene,q).rgb;
 vec3 bloom=vec3(0);
 for(int i=0;i<12;i++){
  vec2 u=vec2(cos(a),sin(a));a+=2.4;
  float r=(float(i)+1.)/12.;
  vec2 offset=u*vec2(.5625,1.)*min(.04,.067/z)*r;
  float d=z-.035/max(.00001,1.000637-texture(depth,q+offset).r);
  oc+=smoothstep(.003,.015,d)*(1.-smoothstep(.036,.153,d));
  vec3 b=textureLod(scene,q+u*vec2(.5625,1.)*.027*r,3.+2.*r).rgb;
  bloom+=max(vec3(0),b-.33);
 }
 rgb*=1.-.051*oc;
 rgb+=bloom*.034;
 vec3 view=mat3(ray)*vec3((q*2.-1.),-1.);
 vec3 farpoint=origin+view*z;
 float vol=0.;
 for(int i=0;i<10;i++){
  float dist=(float(i)+.5)*min(14.,z)*.1;
  vec3 p=origin+view*dist;
  float light=exp(-.85*(p.x*p.x+pow(abs(mod(p.z+7.,8.)-4.),2.))-.37*max(0.,3.25-p.y));
  vol+=light*(.45+.55*texture(dust,(p.xz+p.y+vec2(time*.043,0.))*.018).r);
 }
 rgb+=vol*.1*vec3(.03,.058,.078)*min(z*.62,3.);
 float focus=smoothstep(30.,34.,time)*(1.-smoothstep(39.81,41.,time));
 rgb+=focus*.008*vec3(1.,.04,.01)*min(z,4.0);

 float fog=exp(-length((q-aim)*vec2(1.78,1.))*3.);
 rgb+=vec3(.055,.061,.067)*fog*(1.-exp(-z*.13));
 rgb*=max(.035,1.-dot(v,v)*2.32)*.57;
 rgb=rgb*(2.51*rgb+.03)/(rgb*(2.43*rgb+.59)+.14);
 rgb=pow(clamp(rgb,0.,1.),vec3(.52));
 rgb=rgb*vec3(1.01,.997,.958)+vec3(.008,.011,.019);
 rgb*=fade;
 if(card>0.){vec4 t=texture(art,vec2(uv.x,1.-uv.y));rgb=mix(rgb,t.rgb,t.a*card);}
 rgb+=(rng(gl_FragCoord.xy+fract(time)*1000.)-.5)*.019;
 frag=vec4(rgb,1.);
}
