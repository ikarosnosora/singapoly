#include "light.cpp"
// The mask covers two rows and one 4:2:2 chroma pair per sample.
extern "C" void mend(uint16_t *src, const uint8_t *film, const uint8_t *mask, float sun, float sx, float sy) {
    uint32_t seed=9232901;
    for(int row=0;row<3840;row++)for(int x=0;x<2160;x+=2){
        int i=row*2160+x,k=(row/2)*1080+x/2;
        if(!mask[k])continue;
        float u=0,v=0,m=mask[k]/255.f;
        for(int j=0;j<2;j++){
            const auto *p=film+3*(i+j);
            float r=lin[p[0]*257],g=lin[p[1]*257],b=lin[p[2]*257];
            float f=.203f;
            if(sun>0){
                float rr=((x-sx)*(x-sx)+(row-sy)*(row-sy))/(68*68.f);
                float y=.2126f*r+.7152f*g+.0722f*b;
                float disc=clamp((g-.783f)/.055f,0.f,1.f)*clamp((1.45f-rr)*3.f,0.f,1.f);
                float a=clamp((y-.28f)/.5f,0.f,1.f);
                float spread = sun > .99f ? 1.18f : (sun > .86f ? .64f : .79f);
                float halo=a*a*(3-2*a)*(.94f*expf(-rr/3.38f)+spread*expf(-rr/72.f));
                f*=1+sun*min(4.89f/max(.01f,max(r,max(g,b)))-1,halo+disc*(3.87f-halo));
            }
            float R=(.627404f*r+.329283f*g+.043313f*b)*f;
            float B=(.016391f*r+.088013f*g+.895596f*b)*f;
            float G=(.069097f*r+.919540f*g+.011363f*b)*f;
            float Y=.2627f*R+.678f*G+.0593f*B;
            float a=Y<.001f?powf(max(Y,1e-12f),-1/6.f):gain[idx(Y)];
            auto code=[a](float z){z*=a;return z<.004f?sqrtf(3*z):hlg[idx(z)];};
            R=code(R);
            G=code(G);
            B=code(B);
            Y=.2627f*R+.678f*G+.0593f*B;
            seed=seed*1664525u+1013904223u;
            src[i+j]+=int(floorf(m*(64+876*Y-src[i+j])+(seed>>16)/65536.f));
            u+=224*(B-Y)/.9407f;
            v+=224*(R-Y)/.7373f;
        }
        auto &cb=src[N+i/2],&cr=src[N+N/2+i/2];
        cb+=int(floorf(m*(512+u-cb)+((seed>>8)&255)/256.f));
        cr+=int(floorf(m*(512+v-cr)+(seed&255)/256.f));
    }
}
