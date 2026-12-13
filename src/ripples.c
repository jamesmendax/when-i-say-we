/* Auxiliary CPU lens for the closing water shot. The film's original
   capillary-wave sampling and tone response continue through this shot. */
#include <math.h>
#include <stdint.h>
#define KERNEL __declspec(dllexport) void
#define PI 3.14159265358979f
typedef unsigned char byte;
static inline float mix(float a,float b,float x) {return a+(b-a)*x;}
static inline float sat(float a){return fminf(fmaxf(a,0.f),1.f);}
static inline float sq(float a){return a*a;}
static inline float smooth(float l,float h,float x){float a=sat((x-l)/(h-l));return a*a*(3-2*a);}
static inline byte lum(float x){return (byte)fminf(255.f,fmaxf(x+.5f,0.f));}
static inline float ratio(float v){return 1.f/(1.f+v*v);}
static inline float bloom(float v){v=fmaxf(0,v);return v/(1.f+v);}
static inline void ww(float *tex,int n,float x,float y,float *p,float *q){
    x+=8192.f;y+=8192.f;
    int i=x,j=y;float fx=x-i,fy=y-j;
    int xa=(i&(n-1))<<1,xb=((i+1)&(n-1))<<1;
    float *a=&tex[(j&(n-1))*n*2],*b=&tex[((j+1)&(n-1))*n*2];
    *p=mix(mix(a[xa],a[xb],fx),mix(b[xa],b[xb],fx),fy);
    *q=mix(mix(a[xa+1],a[xb+1],fx),mix(b[xa+1],b[xb+1],fx),fy);
}
static inline float wave(float x){
    x=x*(.5f/PI);x-=floorf(x+.5f);
    float r=x*(8.f-16.f*fabsf(x));return r*(.775f+.225f*fabsf(r));
}
/* Photograph both wave trains in a single mirror. Both contributions
   modify the same normal before the reflected ray is evaluated. */
static inline float wave_profile(float *v,float rr) {
    float t=rr*8192.f;
    if(t>=4095.f)return 0.f;
    int i=(int)t;
    return mix(v[i],v[i+1],t-i);
}
KERNEL crossing(int w,int h,int b,int e,byte *dst,float *map,float *left,float *right,
        float n0,float clock,float zoom,float light){
    const int n=(int)n0;
    float cp=cosf(.59f),sp=sinf(.59f),c=cosf(1.04f),s=sinf(1.04f);
    float iw=1.f/w,H=(float)h/w;
    for(int j=b;j<e;j++){
        float y=(j+.5f)*iw-H*.5f;
        float d=sp+cp*y*.78f,z=sp/d;
        float ay=-y*z/sp;
        float wy=ay*n*zoom;
        float lightY=.633f+.11f*wave(ay*5+clock*.23f);
        for(int i=0;i<w;i++){
            float x=(i+.5f)*iw-.5f,ax=x*z;
            float wx=ax*n*zoom;
            float vx=wx*c-wy*s+.2f*n,vy=wx*s+wy*c;
            float u,v,o,p;
            ww(map,n,vx,vy,&u,&v);
            ww(map,n,vy*3.822f+clock*1.6f,-vx*3.822f-clock*.49f,&o,&p);
            float fine=.193f+.053f*wave(ax*32.f+ay*10.f);
            u-=p*fine;v+=o*fine;
            /* An underlying current displaces both fronts identically. */
            float bx=(c*u+s*v)*.0207f,by=(c*v-s*u)*.0207f;
            ax+=.079f*bx;
            float my=ay+.083f*by;
            float x1=ax+.118f,y1=my-.061f;
            float x2=ax-.125f,y2=my-.042f;
            float r1=sqrtf(sq(x1)+sq(y1)+.00000001f);
            float r2=sqrtf(sq(x2)+sq(y2)+.00000001f);
            float integral=0.f;
            for(int slice=0;slice<3;slice++){
                float s1=wave_profile(left+4096*slice,r1)/r1;
                float s2=wave_profile(right+4096*slice,r2)/r2;
                float px=bx+s1*x1+s2*x2;
                float py=by+s1*y1+s2*y2;
                float axr=.78f*x,ayr=cp-sp*y*.78f;
                float q=2.f*(px*axr+py*ayr+d)/(1+px*px+py*py);
                float rx=axr-q*px,ry=ayr-q*py,rz=q-d;
                float dx=rx-.113f,dy=rz-lightY;
                float shadow=smooth(-.2f,.13f,rz);
                float a=dx+.07f*dy+.05f*ry;
                float rim=ratio(7.f*a)*ratio(5.3f*dy);
                float narrow=ratio((a+.008f)*48.f)*ratio(dy*4.8f);
                float bar=ratio((a-.082f)*52.f)*ratio((dy-.036f)*8.5f);
                float edge=ratio((py*2.18f-1.1f*px+.21f+(.21f*y))*11.f);
                float spangle=ratio((dx-.006f)*52.f)*ratio((dy+.028f)*45.f);
                float sky=.015f+.25f*sq(sat(.84f-rz*1.36f))+.026f*edge;
                float L=(sky+rim*.139f+narrow*1.10f+bar*.2f+spangle*2.6f)*shadow;
                float ribbon=smooth(.26f,.04f,fabsf(dx+.45f*dy-.15f))*smooth(-.23f,.22f,dy);
                float fall=ratio(17.f*(dx-.17f-.33f*dy));
                float mask=smooth(.115f,.04f,fabsf(a+.27f))*.44f;
                float v1=smooth(.023f,.001f,fabsf(dx-.28f*dy+.1f))*.5f;
                float seam=ratio(78.f*(dy+.29f*dx+.035f));
                L+=.108f*shadow*(ribbon*1.6f+fall*.45f+mask+v1+.27f*seam);
                /* The second lamp belongs to the same sky. A narrow streak
                   overhead catches the sloping facets on both near rims. */
                float f=rx+.129f-.2f*dy+.028f*ry;
                float counter=ratio(f*59.f)*ratio(5.8f*(dy+.046f));
                float thread=ratio(97.f*(dy+.075f*rx-.077f))*ratio(rx*4.2f);
                float glint=ratio(133.f*(rx+.127f))*ratio(60.f*(dy+.071f));
                L+=(.487f*counter+.395f*thread+1.94f*glint)*shadow*light;
                L=bloom(L*1.64f);
                float value=255.f*(smooth(.012f,.825f,L)*.81f+L*.19f);
                if(slice==0&&r1>=.5f&&r2>=.5f){integral=value;break;}
                integral+=value*(slice==0?4.f/9.f:5.f/18.f);
            }
            dst[j*w+i]=lum(integral);
        }
    }
}
