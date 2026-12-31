// Offline position-based dynamics for chickenrice.py. Units in millimetres.
// g++ -O3 -std=c++17 models/jasmine.cpp -o $SIM_CACHE/jasmine/press
// cd $SIM_CACHE/jasmine && ./press > grains.bin
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <random>
#include <vector>
using namespace std;

struct V {
    double x=0,y=0,z=0;
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator*(double s) const {return {x*s,y*s,z*s};}
    V& operator+=(V b) {return *this=*this+b;}
    double dot(V b) const {return x*b.x+y*b.y+z*b.z;}
    V unit() const {return *this*(1./sqrt(max(1.e-16,dot(*this))));}
};
mt19937 gen(7931);
double rnd() {return generate_canonical<double,32>(gen);}
double noise() {return rnd()*2-1;}
V random_axis() {
    double a=rnd()*6.2831853, z=noise(), r=sqrt(1-z*z);
    return {cos(a)*r,sin(a)*r,z};
}
// Centre and unit axis of a rigid capsule. Twist is immaterial to contact.
// Four overlapping or just-touching spherical lobes resolve parallel contacts.
struct Grain {
    V c,u,prev,old,rest;
    double len,r,broken,inertia,stick;
    V point(double d) const {return c+u*d;}
    V step(double d) const {return point(d)-(prev+old*d);}
    double mass_term(double d,V n) const {
        double a=n.dot(u);
        return 1.+inertia*d*d*(1.-a*a);
    }
    void move(double d,V impulse) {
        c+=impulse;
        u+=(impulse-u*u.dot(impulse))*(inertia*d);
        u=u.unit();
    }
};
struct Lobe {int body; double d,r; int next; V p;};
vector<Grain> bodies;
vector<Lobe> lobes;
constexpr int X=64,Z=152;
int cell[X*X*Z];
int hash_cell(V p) {
    auto ix=[](double a,int n){return clamp(int(a/2.55+n*.5),1,n-2);};
    return ix(p.x,X)+X*(ix(p.y,X)+X*ix(p.z+84,Z));
}
void fill(int count) {
    for(int i=0;i<count;i++){
        Grain g{};
        double a=6.2831853*rnd(),r=sqrt(rnd())*44.2;
        g.c=g.prev={r*cos(a),r*sin(a),-4.-i*.0148+noise()*2};
        g.u=g.old=random_axis();
        g.broken=rnd()<.087;
        g.len=(7.+.68*noise()+.55*noise())*(g.broken?.47+.32*rnd():1.);
        g.r=.902+.084*noise()+.085*noise();
        g.inertia=11./(g.len*g.len+3.*g.r*g.r);
        bodies.push_back(g);
        for(int j=0;j<4;j++)
            lobes.push_back({i,(g.len*.5-g.r)*(2.*j/3.-1.),g.r*((j==0||j==3)?.94:1.),-1,{}});
    }
}
V friction(V delta,V normal,double overlap,double mu) {
    V slide=delta-normal*normal.dot(delta);
    return slide*(-min(.34,mu*overlap/sqrt(slide.dot(slide)+1.e-12)));
}
void collide(double mu) {
    fill_n(cell,X*X*Z,-1);
    for(int i=0;i<int(lobes.size());i++){
        Lobe &a=lobes[i];
        Grain &g=bodies[a.body];
        a.p=g.point(a.d);
        int pos=hash_cell(a.p);
        for(int z=pos-X*X;z<=pos+X*X;z+=X*X)
        for(int y=z-X;y<=z+X;y+=X)
        for(int x=y-1;x<=y+1;x++)
        for(int k=cell[x];k!=-1;k=lobes[k].next){
            Lobe &b=lobes[k];
            if(a.body==b.body) continue;
            V delta=a.p-b.p;
            double d2=delta.dot(delta),r=a.r+b.r;
            if(d2>=r*r) continue;
            Grain &h=bodies[b.body];
            delta=g.point(a.d)-h.point(b.d);
            double d=sqrt(delta.dot(delta)+1.e-14);
            if(d>=r) continue;
            V n=delta*(1./d);
            V j=(n*((r-d)*.86)+friction(g.step(a.d)-h.step(b.d),n,r-d,mu))
                *(1./(g.mass_term(a.d,n)+h.mass_term(b.d,n)));
            g.move(a.d,j);
            h.move(b.d,j*(-1));
            b.p=h.point(b.d);
            a.p=g.point(a.d);
        }
        a.next=cell[pos]; cell[pos]=i;
    }
}
// The ramekin has a gently flared lip and a broad, nearly level bottom.
// z points into the bowl, then up from the plate after inversion.
double wall(V p,V& n) {
    double z=max(p.z,0.),r=sqrt(p.x*p.x+p.y*p.y+1.e-10),s=(r+.108*z)/46.,h=z/42.;
    double f=s*s*s+h*h*h-1.;
    double dr=3*s*s/46., dz=3*h*h/42.+dr*.108;
    V d={p.x/r*dr,p.y/r*dr,dz};
    double inv=1./sqrt(d.dot(d)+1.e-12);
    n=d*inv;
    return f*inv;
}
void walls(double plate,double lift) {
    for(auto& a:lobes){
        Grain& g=bodies[a.body];
        V p=g.point(a.d),n;
        p.z-=lift;
        double e=wall(p,n)+a.r;
        if(e>0 && (p.z>-.2 || !lift))
            g.move(a.d,(n*(-e)+friction(g.step(a.d),n,e,.16))*(1/g.mass_term(a.d,n)));
        double depth=plate+a.r-g.point(a.d).z;
        if(depth>0) {
            V up={0,0,1};
            g.move(a.d,(up*depth+friction(g.step(a.d),up,depth,.42))*(1/g.mass_term(a.d,up)));
        }
    }
}
void report(int t) {
    vector<double> z;
    for(auto& g:bodies) z.push_back(g.c.z);
    sort(z.begin(),z.end());
    fprintf(stderr,"%d: z %.1f / %.1f / %.1f / %.1f / %.1f\n",t,z[0],z[z.size()/10],z[z.size()/2],z[z.size()*9/10],z.back());
}
int main(int argc,char** argv){
    fill(argc>1?atoi(argv[1]):13650);
    for(int t=0;t<=345;t++){
        double plate=min(0.,(t-229)*.91);
        double tilt=clamp((t-237.)/38.,0.,1.)*3.14159265;
        double lift=max(0.,(t-277)*.96);
        V gravity={0,.086*sin(tilt),.113*cos(tilt)};
        if(t==275) for(auto& g:bodies){
            // The starch bonds after pressing. The body of the serving holds
            // together while some small groups around the rim can tumble off.
            V n;
            double d=wall(g.c,n);
            V p=g.c;
            double patch=sin(.49*p.x+.32*p.z)*cos(.57*p.y-.24*p.z)+.53*sin(.84*p.y+.23*p.x);
            // Larger groups separate at the edge of a spoonful. Grains
            // trapped at a junction can release along either side.
            V clump={sin(.57*p.y-.47*p.z+.2),cos(.59*p.x+.29*p.z),sin(.66*p.x+.41*p.y)};
            clump=clump-n*clump.dot(n);
            double edge=clamp((d+7.)/6.,0.,1.);
            g.rest=p+n*(edge*(1.98*patch+.73*noise()+.83))+clump*(1.46*edge)+V{.023*p.z,-.011*p.z,0};
            g.stick=.45-.22*edge;
            if(d>-3.5 && p.z<4.1+2.6*patch && rnd()<.52) {
                g.stick=0;
                g.prev=g.prev-n*(rnd()*.75);
            }
        }
        for(auto& g:bodies){
            V v=(g.c-g.prev)*(t<214?.91:.77);
            V spin=(g.u-g.old)*.79;
            g.prev=g.c; g.old=g.u;
            g.c+=v+gravity;
            if(lift && g.stick) g.c+=(g.rest-g.c)*g.stick;
            g.u=(g.u+spin).unit();
        }
        int steps=t<135?2:t<215?3:5;
        for(int it=0;it<steps;it++) {
            collide(t<217?.24:.62);
            walls(plate,lift);
        }
        if(t%50==0 || t==229 || t==275 || t==345) report(t);
    }
    int kept=0;
    for(auto& g:bodies) {
        V n;
        double d=wall(g.c,n);
        if(d < -7.9 || g.c.z<-.15) continue;
        float values[]={float(g.c.x),float(g.c.y),float(g.c.z),float(g.u.x),float(g.u.y),float(g.u.z),
                        float(g.len),float(g.r),float(g.broken),float(d)};
        fwrite(values,sizeof(values),1,stdout);
        kept++;
    }
    fprintf(stderr,"Cached %d in the shell of %zu grains.\n",kept,bodies.size());
}
