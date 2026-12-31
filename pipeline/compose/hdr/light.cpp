#include <cmath>
#include <algorithm>
#include <cstdint>
using namespace std;
constexpr int N=2160*3840, Q=65536;
float lin[Q+1],enc[Q+1],hlg[Q+1],gain[Q+1];
inline int idx(float x){return int(min(1.f,max(0.f,x))*Q+.5f);}
extern "C" void init(){
 for(int i=0;i<=Q;i++){
  float x=float(i)/Q;
  lin[i]=x<=.04045f?x/12.92f:powf((x+.055f)/1.055f,2.4f);
  enc[i]=x<=.0031308f?12.92f*x:1.055f*powf(x,1/2.4f)-.055f;
  hlg[i]=x<=1/12.f?sqrtf(3*x):.17883277f*logf(12*x-.28466892f)+.55991073f;
  gain[i]=powf(max(x,1e-9f),-1/6.f);
 }
}
extern "C" void render(const _Float16* raw,float* s,float* extra,float exposure,float gamma,float* peaks){
 for(int i=0;i<N;i++){
  float c[3]={float(raw[2*N+i]),float(raw[i]),float(raw[N+i])};
  for(auto &v:c){v=max(0.f,v*exposure);if(gamma!=1)v=powf(v,1/gamma);}
  float x=min({c[0],c[1],c[2]}),o=x<.08f?x-6.25f*x*x:.04f;
  float peak=max({c[0],c[1],c[2]}),p=peak-o;
  float n=p<.76f?p:1-.0576f/(p-.52f),g=1-1/(1+.15f*(p-n));
  peaks[i]=peak;
  for(int j=0;j<3;j++){
   float v=(c[j]-o)*(p>.76f?n/p:1);
   v+=g*(n-v);
   s[3*i+j]=enc[idx(v)];
   extra[3*i+j]=max(0.f,c[j]-v);
  }
 }
}
inline float rise(float x){
 x=max(0.f,x);
 float a=x*x*x;
 return a/(1+a);
}
extern "C" void expand(float* extra,float* peaks,float* local){
 for(int i=0;i<N;i++){
  float p=peaks[i];
  if(p<=.8f){extra[3*i]=extra[3*i+1]=extra[3*i+2]=0;continue;}
  float contrast=rise((p-local[i]-.12f)/.65f);
  float strength=rise((p-.8f)/.34f);
  float x=max({extra[i*3],extra[i*3+1],extra[i*3+2]});
  float broad=.44f*tanhf(x/.86f);
  float point=3.9261f*tanhf(x*(1+2.8f*rise((p-.8f)/.55f))/3.9261f);
  float factor=strength*(broad+(point-broad)*contrast)/max(x,1.e-7f);
  float hot=.46f*contrast*rise((p-1.6f)/1.6f);
  for(int j=0;j<3;j++)extra[3*i+j]=factor*(extra[3*i+j]*(1-hot)+hot*x);
 }
}
extern "C" void compose(float* s,float* extra,float* u,float* mask,uint16_t* yuv,uint8_t* preview,float* light){
 uint32_t seed=78123;
 for(int i=0;i<N;i++){
  float m=mask[i],rgb[3],white=0;
  for(int j=0;j<3;j++){
   int k=3*i+j;
   float v=(1-m)*lin[idx(s[k])]+m*lin[idx(u[k])];
   if(preview)preview[k]=uint8_t(255*enc[idx(v)]+.5f);
   rgb[j]=min(1.f,.203f*(v+(1-m)*extra[k]));
   white=max(white,rgb[j]);
  }
  if(light)light[i]=1000*white;
  float r=.627404f*rgb[0]+.329283f*rgb[1]+.043313f*rgb[2];
  float b=.016391f*rgb[0]+.088013f*rgb[1]+.895596f*rgb[2];
  float g=.069097f*rgb[0]+.919540f*rgb[1]+.011363f*rgb[2];
  float y=.2627f*r+.678f*g+.0593f*b;
  float a=y<.001f?powf(max(y,1e-12f),-1/6.f):gain[idx(y)];
  auto code=[a](float v){float e=v*a;return e<.004f?sqrtf(3*e):hlg[idx(e)];};
  r=code(r);g=code(g);b=code(b);y=.2627f*r+.678f*g+.0593f*b;
  seed=seed*1664525u+1013904223u;
  yuv[i]=64+876*y+(seed>>16)/65536.f;
  yuv[N+i]=512+448*(b-y)/.9407f+((seed>>8)&255)/256.f;
  yuv[2*N+i]=512+448*(r-y)/.7373f+(seed&255)/256.f;
 }
}
