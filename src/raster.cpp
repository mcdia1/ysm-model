// Small orthographic quad renderer. No engine or GPU dependencies.
// Lighting is computed in bind/pose coordinates against a sphere of depth maps.
#include <vector>
#include <cmath>
#include <algorithm>
#include <cstdint>
using namespace std;
struct V{
 float x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(float s)const{return {x*s,y*s,z*s};}
 float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V norm()const{return (*this)*(1.f/sqrtf(dot(*this)));}
};
struct Quad{V p,u,v,n;float x,y,w,h;};
struct Pixel{V p,n,c;float light,total,edge;};
struct View{
 V r,d,k,cen;float zoom;int W,H;
 V project(V p)const{
   p=p-cen;return {r.dot(p)*zoom+.5f*W,d.dot(p)*zoom+.5f*H,k.dot(p)};
 }
};
View makeview(float az,float el,V center,float zoom,int w,int h){
 float s=sin(az),c=cos(az),a=sin(el),b=cos(el);
 return {{c,0,s},{s*a,-b,-c*a},{s*b,a,-c*b},center,zoom,w,h};
}
void raster(View view,Quad* q,int len,vector<float>&Z,Pixel* out=nullptr,uint8_t*tex=nullptr,int size=0){
 int W=view.W,H=view.H;
 fill(Z.begin(),Z.end(),-1e6);
 for(int j=0;j<len;j++){
  Quad f=q[j];
  if(f.n.dot(view.k)<0.00001f)continue;
  V o=view.project(f.p),u=view.project(f.p+f.u)-o,v=view.project(f.p+f.v)-o;
  float det=u.x*v.y-u.y*v.x;
  if(abs(det)<.0001f)continue;
  float ix=v.y/det,iy=-v.x/det,jx=-u.y/det,jy=u.x/det;
  int left=max(0,(int)floor(o.x+min(0.f,u.x)+min(0.f,v.x)));
  int right=min(W,(int)ceil(o.x+max(0.f,u.x)+max(0.f,v.x)));
  int up=max(0,(int)floor(o.y+min(0.f,u.y)+min(0.f,v.y)));
  int dn=min(H,(int)ceil(o.y+max(0.f,u.y)+max(0.f,v.y)));
  for(int y=up;y<dn;y++)for(int x=left;x<right;x++){
    float a=(x+.5f-o.x)*ix+(y+.5f-o.y)*iy,b=(x+.5f-o.x)*jx+(y+.5f-o.y)*jy;
    if(a<-.000001f||a>1.000001f||b<-.000001f||b>1.000001f)continue;
    float dep=o.z+a*u.z+b*v.z;
    int i=y*W+x;
    if(dep<=Z[i])continue;
    Z[i]=dep;
    if(!out)continue;
    auto& p=out[i];
    p.p=f.p+f.u*a+f.v*b; p.n=f.n;
    int tx=int(f.x+min(f.w-1,max(0.f,floorf(a*f.w)))), ty=int(f.y+min(f.h-1,max(0.f,floorf(b*f.h))));
    auto t=tex+4*(tx+size*ty);
    p.c={(float)t[0],(float)t[1],(float)t[2]};
    p.edge=min(min(a,1-a)*sqrt(f.u.dot(f.u)),min(b,1-b)*sqrt(f.v.dot(f.v)));
  }
 }
}
extern "C" void draw(Quad *q,int len,uint8_t*tex,int size,int w,int h,float az,float el,float zoom,float *c,int samples,uint8_t *dst){
 V center={c[0],c[1],c[2]};
 auto camera=makeview(az,el,center,zoom,w,h);
 vector<Pixel> img(w*h);
 vector<float> depths(w*h);
 raster(camera,q,len,depths,img.data(),tex,size);
 vector<int> hits;for(int i=0;i<w*h;i++)if(depths[i]>-1e5)hits.push_back(i);
 int R=samples>30?1024:512;
 vector<float> shadow(R*R);
 for(int j=0;j<samples;j++){
   float azs=2.39996323f*j,els=asinf(1-(2.f*j+1)/samples);
   View L=makeview(azs,els,center,R/62.f,R,R);
   raster(L,q,len,shadow);
   for(int i:hits){
    auto& p=img[i];
    float nl=p.n.dot(L.k);
    if(nl<=0)continue;
    V a=L.project(p.p+p.n*.047f);
    int x=int(a.x),y=int(a.y);
    if(x<0||x>=R||y<0||y>=R)continue;
    float bias=(.6f/L.zoom)/nl;
    float dz=shadow[x+y*R]-a.z;
    float weight=nl*(1+.42f*L.k.y);
    p.total+=weight;
    if(dz>bias)p.light+=weight*(.42f+.58f/(1+.37f*dz));
   }
 }
 for(int i:hits){
    Pixel p=img[i];
    float ao=p.light/max(.001f,p.total);
    float light=.987f+.084f*p.n.y-.018f*p.n.z-.033f*p.n.x-.061f*(1.f-p.n.dot(camera.k));
    if(p.n.y<-.6)light-=.038f;
    float glint=max(0.f,.036f-p.edge)*.86f;
    V color=p.c*(light+glint);
    color.x*=1-.465f*ao;color.y*=1-.588f*ao;color.z*=1-.453f*ao;
    uint8_t* d=dst+4*i;
    d[0]=clamp(color.x+.5f,0.f,255.f);d[1]=clamp(color.y+.5f,0.f,255.f);d[2]=clamp(color.z+.5f,0.f,255.f);d[3]=255;
 }
}
