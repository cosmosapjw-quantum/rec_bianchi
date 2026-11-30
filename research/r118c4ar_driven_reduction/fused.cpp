// Fixed-knot driven interior BE. No allocation in either hot loop.
// Same positive full baseline and guarded affine reduced formulas.
#include <cmath>
#include <cstddef>
#include <algorithm>
extern "C" int full_stepper(int n,int steps,double dt,const int* ix,const double* f,const double* D,const double* B,const double* K,const double* Q,const double* x,double* v,double* out){
 double recoil=0.,bn=0.,bu=0.,minv=1e300;
 for(int k=0;k<steps;k++){
  int i=ix[k];double s=f[k],t=1-s;double dn=0.,du=0.,q=t*Q[i]+s*Q[i+1];
  const double *d0=D+i*n,*d1=d0+n,*b0=B+i*n,*b1=b0+n,*k0=K+i*n,*k1=k0+n;
  for(int j=0;j<n;j++){
   const double d=t*d0[j]+s*d1[j],b=t*b0[j]+s*b1[j],r=t*k0[j]+s*k1[j];
   const double z=(v[j]+dt*b)/(1+dt*d);
   if(!(z>0))return 1;
   const double a=z-v[j];dn+=a;du+=x[j]*a;q-=r*z;v[j]=z;minv=std::min(minv,z);
  }
  recoil+=dt*q;bn-=dn;bu+=dt*q-du;
 }
 out[0]=recoil;out[1]=bn;out[2]=bu;out[3]=minv;return 0;
}
extern "C" int reduced_stepper(int g,int steps,double dt,const int* ix,const double* f,const double* D,const double* B,const double* K,const double* Q,const double* x,const double* G,double* v,double* out){
 int n=2*g;double recoil=0.,bn=0.,bu=0.,minv=1e300;
 for(int k=0;k<steps;k++){
  int i=ix[k];double s=f[k],t=1-s;double dn=0.,du=0.,q=t*Q[i]+s*Q[i+1];
  const double *d0=D+i*4*g,*d1=d0+4*g,*b0=B+i*n,*b1=b0+n,*k0=K+i*n,*k1=k0+n;
  for(int j=0;j<g;j++){
   int a=2*j,b=a+1,c=4*j;
   // A failed local guard exits before publishing the trial; Python full fallback remains authority.
   if(v[a]<0||v[b]<0||G[c]*v[a]+G[c+1]*v[b]<0||G[c+2]*v[a]+G[c+3]*v[b]<0)return 2;
   const double M00=1+dt*(t*d0[c]+s*d1[c]),M01=dt*(t*d0[c+1]+s*d1[c+1]);
   const double M10=dt*(t*d0[c+2]+s*d1[c+2]),M11=1+dt*(t*d0[c+3]+s*d1[c+3]);
   const double r0=v[a]+dt*(t*b0[a]+s*b1[a]),r1=v[b]+dt*(t*b0[b]+s*b1[b]);
   const double det=M00*M11-M01*M10;if(!(det>0))return 3;
   const double z0=(M11*r0-M01*r1)/det,z1=(-M10*r0+M00*r1)/det;
   if(z0<0||z1<0||G[c]*z0+G[c+1]*z1<0||G[c+2]*z0+G[c+3]*z1<0)return 4;
   const double v0=z0-v[a],v1=z1-v[b];dn+=v0+v1;du+=x[a]*v0+x[b]*v1;
   q-=(t*k0[a]+s*k1[a])*z0+(t*k0[b]+s*k1[b])*z1;v[a]=z0;v[b]=z1;minv=std::min(minv,std::min(z0,z1));
  }
  recoil+=dt*q;bn-=dn;bu+=dt*q-du;
 }
 out[0]=recoil;out[1]=bn;out[2]=bu;out[3]=minv;return 0;
}
