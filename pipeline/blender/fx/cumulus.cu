// Tropical convection for the portrait negative. One orthographic volume
// per depth plane, in units of its own width. Coordinates face the camera:
// +y points up, +z away. All randomness is stationary in cloud space.
#include <cuda_runtime.h>
#include <algorithm>
#include <cmath>

#define D __device__ inline
using V = float3;
D V v(float x,float y,float z){return make_float3(x,y,z);}
D V operator+(V a,V b){return v(a.x+b.x,a.y+b.y,a.z+b.z);}
D V operator-(V a,V b){return v(a.x-b.x,a.y-b.y,a.z-b.z);}
D V operator*(V a,float r){return v(a.x*r,a.y*r,a.z*r);}
D float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
D float sat(float a){return __saturatef(a);}
D float smooth(float a,float b,float x){float q=sat((x-a)/(b-a));return q*q*(3-2*q);}
D V mix(V a,V b,float f){return a+(b-a)*sat(f);}
D unsigned hash3(int x,int y,int z){
    unsigned a=x*1597334677u ^ y*3812015801u ^ z*2798796415u;
    a ^= a>>16; a*=0x7feb352du; a^=a>>15; a*=0x846ca68bu;return a^(a>>16);
}
D V random3(int x,int y,int z,int mask){
    unsigned a=hash3(x&mask,y&mask,z&mask);
    return v(a&1023,(a>>10)&1023,(a>>20)&1023)*(1.f/1024);
}
// Seamless curl-like displacement and a cellular erosion field. Texture
// filtering makes the five octaves cheap enough to sample on shadow rays.
constexpr int N=128;
__global__ void weather(uchar4 *data){
    int i=blockIdx.x*blockDim.x+threadIdx.x;
    int x=i%N,y=i/N%N,z=i/(N*N);
    V p=v(x,y,z)*(8.f/N);
    int a=floorf(p.x),b=floorf(p.y),c=floorf(p.z);
    float f=2.f;
    V t=v(smooth(a,a+1,p.x),smooth(b,b+1,p.y),smooth(c,c+1,p.z)),w=v(0,0,0);
    for(int u=-1;u<=1;u++)for(int j=-1;j<=1;j++)for(int k=-1;k<=1;k++){
        V r=random3(a+u,b+j,c+k,7);
        V d=v(a+u,b+j,c+k)+r-p;
        f=fminf(f,dot(d,d));
        if(u>=0&&j>=0&&k>=0)
            w=w+r*((u?t.x:1-t.x)*(j?t.y:1-t.y)*(k?t.z:1-t.z));
    }
    data[i]=make_uchar4(255*w.x,255*w.y,255*w.z,255*sat(1-sqrtf(f)*.91f));
}

struct Bank {
    float x,y,width,height,haze,seed,lean,time;
    float4 updraft[24];  // centre, radius
};
struct Light {
    V sun,shade,pearl,lit,edge;
    float warm,night;
};
D float4 sample3(cudaTextureObject_t tex,V p){
    return tex3D<float4>(tex,p.x,p.y,p.z);
}
D V wind(float4 a){return v(a.x-.5f,a.y-.5f,a.z-.5f);}
D float billow(float4 a){return a.w-.525f;}
// The broad skirt dissolves below the condensation level. Above it,
// individual updrafts shear with altitude, fray and swell at different rates.
D float density(const Bank &b,cudaTextureObject_t tex,V p,bool fine){
    float scale=fminf(b.height*2.6f,1.f);
    if(p.y < -.075f*scale || p.y > b.height+.24f*scale) return 0;
    p.x-=b.lean*(smooth(.02f,.94f,p.y/b.height)-.28f)*fminf(1.f,b.height*1.9f);
    V phase=v(b.seed,b.seed*.456f,b.seed*.734f);
    V q=p*(1.f/scale)+phase;
    q.y-=.008f*b.time;
    float4 w=sample3(tex,q*.63f);
    V r=q+wind(w)*.048f;
    float4 a=sample3(tex,r*1.57f);
    V warped=wind(w)*.087f+wind(a)*.032f;
    V m=p+warped*scale;
    float d=-2.f;
    #pragma unroll 4
    for(int i=0;i<24;i++){
        float4 o=b.updraft[i];
        V u=m-v(o.x,o.y,o.z);
        float k=o.w-sqrtf(dot(u,u));
        float h=fmaxf(.036f*scale-fabsf(k-d),0.f);
        d=fmaxf(k,d)+h*h/(.144f*scale);
    }
    d/=scale;
    if(d<-.119f) return 0;
    float4 e=sample3(tex,r*3.12f);
    V s=r+wind(e)*.014f;
    float noise=.155f*billow(w)+.092f*billow(a)+.056f*billow(e)
                +.033f*billow(sample3(tex,s*6.41f))
                +.018f*billow(sample3(tex,s*13.2f));
    if(fine) noise+=.010f*billow(sample3(tex,s*26.7f))+.005f*billow(sample3(tex,s*54.1f));
    float altitude=p.y/scale;
    float interior=fminf(d+noise,altitude+.24f*warped.y+.25f*noise);
    return smooth(-.013f,.033f,interior)*(.55f+.45f*sat(.55f+3*noise));
}
// Optical depth to the light. Short steps at the point of entry, long
// steps once through the skin. The wider lobes model multiply scattered
// light finding its way around the crown and through the body.
D float optical(const Bank &b,cudaTextureObject_t tex,V p,V dir,float jitter){
    float ds=.005f,fog=0,at=0;
    for(int i=0;i<18;i++){
        fog+=density(b,tex,p+dir*(at+jitter*ds),false)*ds;
        if(fog>.61f)break;
        at+=ds; ds*=1.245f;
    }
    return fog;
}
D V scatter(const Light &l,float depth,float height,float trans,float leak){
    float clear=expf(-depth*43.f);
    float diffuse=.52f*expf(-depth*11.f)+.48f*expf(-depth*3.7f);
    float high=smooth(-.08f,.95f,height);
    float open=.06f+.52f*high+.36f*diffuse;
    V sky=mix(l.shade,l.pearl,open);
    V c=mix(sky,l.lit,(.31f+.49f*high)*diffuse+.27f*clear);
    c=mix(c,l.edge,clear*(.60f+.35f*trans)+.45f*leak);
    return c;
}
__global__ void trace(float4 *frame,int W,int H,int left,int top,Bank b,Light l,cudaTextureObject_t tex){
    int x=blockIdx.x*blockDim.x+threadIdx.x+left,y=blockIdx.y*blockDim.y+threadIdx.y+top;
    if(x>=W||y>=H)return;
    float u=((x+.5f)/W-b.x)/b.width, h=(b.y-(y+.5f)/H)*H/(W*b.width);
    float scale=fminf(b.height*2.6f,1.f);
    float offset=(hash3(x,y,137)&65535)/65536.f;
    float ds=.0028f*scale+.00042f, tr=1;
    V rgb=v(0,0,0);
    for(float z=-.51f+offset*ds;z<=.51f&&tr>.002f;z+=ds){
        V p=v(u,h-z*.085f,z);
        float den=density(b,tex,p,true);
        if(den<.0001f)continue;
        float depth=optical(b,tex,p,l.sun,.37f+.26f*offset);
        float weight=tr*(1-expf(-den*ds*100.f/scale));
        float bottom=1-smooth(0.f,.22f,p.y/b.height);
        rgb=rgb+scatter(l,depth/scale,p.y/b.height,tr,l.warm*bottom*expf(-depth*7.f))*weight;
        tr-=weight;
    }
    if(tr>.9999f)return;
    float4 old=frame[y*W+x];
    V background=v(old.x,old.y,old.z);
    float alpha=1-tr;
    V c=rgb*(1/alpha);
    float haze=b.haze+(1-b.haze)*.14f*(1-smooth(0,.42f,h/b.height));
    c=mix(c,l.edge,(1-alpha)*(.14f+.46f*l.warm));
    V out=mix(background,c,alpha*(1-haze));
    frame[y*W+x]=make_float4(out.x,out.y,out.z,1);
}

#define CHECK(x) do {cudaError_t err=(x);if(err!=cudaSuccess) return cudaGetErrorString(err);} while(0)
extern "C" const char *clouds(float4 *pixels,int W,int H,int count,Bank *banks,Light *light){
    static cudaTextureObject_t texture=0;
    if(!texture){
        cudaArray_t a;
        auto format=cudaCreateChannelDesc<uchar4>();
        auto size=make_cudaExtent(N,N,N);
        CHECK(cudaMalloc3DArray(&a,&format,size));
        uchar4 *data;
        CHECK(cudaMalloc(&data,N*N*N*sizeof(uchar4)));
        weather<<<N*N*N/256,256>>>(data);
        cudaMemcpy3DParms copy={};
        copy.srcPtr=make_cudaPitchedPtr(data,N*sizeof(uchar4),N,N);
        copy.dstArray=a; copy.extent=size; copy.kind=cudaMemcpyDeviceToDevice;
        CHECK(cudaMemcpy3D(&copy));
        CHECK(cudaFree(data));
        cudaResourceDesc res={};
        res.resType=cudaResourceTypeArray;
        res.res.array.array=a;
        cudaTextureDesc desc={};
        desc.normalizedCoords=1; desc.filterMode=cudaFilterModeLinear;
        desc.readMode=cudaReadModeNormalizedFloat;
        for(int i=0;i<3;i++)desc.addressMode[i]=cudaAddressModeWrap;
        CHECK(cudaCreateTextureObject(&texture,&res,&desc,nullptr));
    }
    float4 *frame;
    size_t bytes=(size_t)W*H*sizeof(float4);
    CHECK(cudaMalloc(&frame,bytes));
    CHECK(cudaMemcpy(frame,pixels,bytes,cudaMemcpyHostToDevice));
    for(int i=0;i<count;i++){
        Bank b=banks[i];
        float w=b.width*W;
        int left=std::max(0,(int)((b.x-.75f*b.width)*W)),right=std::min(W,(int)((b.x+.75f*b.width)*W)+1);
        int top=std::max(0,(int)(b.y*H-(b.height+.30f)*w)),bottom=std::min(H,(int)(b.y*H+.15f*w)+1);
        if(left>=right||top>=bottom)continue;
        trace<<<dim3((right-left+15)/16,(bottom-top+7)/8),dim3(16,8)>>>(frame,W,H,left,top,b,*light,texture);
        CHECK(cudaGetLastError());
    }
    CHECK(cudaMemcpy(pixels,frame,bytes,cudaMemcpyDeviceToHost));
    CHECK(cudaFree(frame));
    return nullptr;
}
