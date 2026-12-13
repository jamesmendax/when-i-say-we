/* CPU optics for Accord. No model or graphics driver dependencies. */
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
static inline float fetch(byte *src,int w,int h,float x,float y) {
    x=fminf(w-1.001f,fmaxf(0.f,x));y=fminf(h-1.001f,fmaxf(0.f,y));
    int i=x,j=y;float dx=x-i,dy=y-j;
    byte *p=&src[j*w+i];
    return mix(mix(p[0],p[1],dx),mix(p[w],p[w+1],dx),dy);
}
static inline float wrap(byte *src,int n,float x,float y){
    x+=32768.f;y+=32768.f;int xx=x,yy=y;float u=x-xx,v=y-yy;
    int l=xx&(n-1),r=(xx+1)&(n-1);int a=(yy&(n-1))*n,b=((yy+1)&(n-1))*n;
    return mix(mix(src[a+l],src[a+r],u),mix(src[b+l],src[b+r],u),v);
}
static inline void ww(float *tex,int n,float x,float y,float *p,float *q){
    x+=8192.f;y+=8192.f;
    int i=x,j=y;float fx=x-i,fy=y-j;
    int xa=(i&(n-1))<<1,xb=((i+1)&(n-1))<<1;
    float *a=&tex[(j&(n-1))*n*2], *b=&tex[((j+1)&(n-1))*n*2];
    *p=mix(mix(a[xa],a[xb],fx),mix(b[xa],b[xb],fx),fy);
    *q=mix(mix(a[xa+1],a[xb+1],fx),mix(b[xa+1],b[xb+1],fx),fy);
}
static inline float wave(float x){
    x=x*(.5f/PI);x-=floorf(x+.5f);
    float r=x*(8.f-16.f*fabsf(x));return r*(.775f+.225f*fabsf(r));
}
/* A moving surface driven by deep water dispersion. The virtual light consists
   of a low horizon and a few narrow tall sources. Change its size and yaw to
   go from metallic close-ups to a moon path across an expanse of water. */
KERNEL water(int w,int h,int b,int e,byte *dst,float *map,byte *glass,
    float size,float time,float height,float tilt,float scale,float yaw,
    float locx,float locy,float density,float lampX,float lampY,float width,float broad,
    float drops,float rad,float reveal,float refraction,float rake,float exposure){
    int n=(int)size;
    float c=cosf(yaw),s=sinf(yaw),pitch=tilt,cp=cosf(pitch),sp=sinf(pitch);
    float iw=1.f/w,H=(float)h/w;float factor=n*scale;
    for(int j=b;j<e;j++){
        float y=(j+.5f)*iw-H*.5f;
        float d=fmaxf(.025f,sp+cp*y*.78f),z=sp/d;
        float fy=(cp-sp*y*.78f)/d;
        float ay=-y*z/sp;float wy=ay*factor;
        float lightY=lampY+.11f*wave(ay*5+time*.23f);
        for(int i=0;i<w;i++){
            float x=(i+.5f)*iw-.5f;
            float ax=x*z;float wx=ax*factor;
            float vx=wx*c-wy*s+locx*n,vy=wx*s+wy*c+locy*n;
            float u,v,o,p;
            ww(map,n,vx,vy,&u,&v);
            ww(map,n,vy*3.822f+time*1.6f,-vx*3.822f-time*.49f,&o,&p);
            float fine=(.185f+.045f*wave(ax*32.f+ay*10.f))*smooth(.045f,.24f,d);
            u-=p*fine;v+=o*fine;
            float px=(c*u+s*v)*height,py=(c*v-s*u)*height;
            float focus=0;
            if(drops>0){
                float dx=ax+.105f,dy=ay-.047f;float r=sqrtf(dx*dx+dy*dy+.0000001f);
                float freq=(r-rad)*97.f;
                float outline=ratio((r-rad)*29.f);
                float amp=drops*(outline*.12f*wave(freq*1.92f)+ratio((r-rad+.055f)*9.5f)*.057f*wave(freq*(1.52f-freq*.034f)))*smooth(.002f,.026f,r)*smooth(rad+.053f,rad,r);
                px+=amp*dx/r;py+=amp*dy/r;focus=outline*.08f*drops;
            }
            float axr=.78f*x,ayr=cp-sp*y*.78f;
            float q=2.f*(px*axr+py*ayr+d)/(1+px*px+py*py);
            float rx=axr-q*px, ry=ayr-q*py, rz=q-d;
            float dx=rx-lampX,dy=rz-lightY;
            float shadow=smooth(-.2f,.13f,rz);
            float a=dx+rake*dy+.05f*ry;
            float rim=ratio(7.f*a)*ratio(5.3f*dy);
            float narrow=ratio((a+.008f)*width)*ratio(dy*4.8f);
            float bar=ratio((a-.082f)*52.f)*ratio((dy-.036f)*8.5f);
            float edge=ratio((py*2.18f-1.1f*px+.21f+(.21f*y))*11.f);
            float spangle=ratio((dx-.006f)*52.f)*ratio((dy+.028f)*45.f);
            float sky=.015f+.25f*sq(sat(.84f-rz*1.36f))+.026f*edge;
            float L=(sky+focus+rim*.16f+narrow*1.6f+bar*.2f+spangle*3.0f)*shadow;
            if(broad>0){
                float ribbon=smooth(.26f,.04f,fabsf(dx+.45f*dy-.15f))*smooth(-.23f,.22f,dy);
                float fall=ratio(17.f*(dx-.17f-.33f*dy));
                float mask=smooth(.115f,.04f,fabsf(a+.27f))*.44f;
                float v1=smooth(.023f,.001f,fabsf(dx-.28f*dy+.1f))*.5f;
                float seam=ratio(78.f*(dy+.29f*dx+.035f));
                L+=broad*shadow*(ribbon*1.6f+fall*.45f+mask+v1+.27f*seam);
            }
            L=bloom(L*exposure);
            float result=255*(smooth(.012f,.825f,L)*.81f+L*.19f);
            if(reveal>0){
                float gx=(x+.5f-px*refraction)*w-.5f,gy=(y-.72f*py*refraction)*w+h*.5f-.5f;
                float v=fetch(glass,w,h,gx,gy);
                result=mix(result,v*.89f+.22f*result,reveal);
            }
            dst[j*w+i]=lum(result*density);
        }
    }
}
/* Gentle gate shading with optical grain from a stock of Gaussian samples. */
KERNEL printfilm(int w,int h,int b,int e,byte *dst,byte *noise,byte *table,
    float seedx,float seedy,float strength,float shade,float exposure,float clean){
    int ax=seedx,ay=seedy;float k=1920.f/w;
    for(int j=b;j<e;j++){
        float y=2.f*(j+.5f)/h-1.f;
        float yy=sq(y);float mark=smooth(1.f,.992f,fabsf(y));
        int row=((j+ay)&1023)<<10;
        for(int i=0;i<w;i++){
            float x=2.f*(i+.5f)/w-1.f;float r=sq(x)*.86f+yy*.74f;
            int id=j*w+i;
            float v=dst[id];
            float lum0=table[dst[id]]*(1.f-shade*r*(.43f+.39f*r))*exposure;
            float grain=((int)noise[row+((ax+i)&1023)]-128)*(.028f+.071f*(1-sq((v-120)*.0078f)))*strength;
            dst[id]=lum((lum0+grain)*clean*mark);
        }
    }
}

static inline uint32_t avalanche(uint32_t x){
    x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;x^=x>>16;return x;
}
static inline float dice(uint32_t x){return (x&65535)*(1.f/65536.f);}
/* Traverse the raised faces of movable sorts. The centre pair have a second
   oversized matrix, so we can photograph their paper fibres at macro scale. */
KERNEL typecase(int w,int h,int b,int e,byte*dst,byte *atlas,byte *hero,
    byte *timber,byte *motto,float t,float span,float yaw,float pitch,float locx,float locy,
    float sun,float focus,float field,float settle,float ink,float mass,float remove){
    float cy=cosf(yaw),sy=sinf(yaw);
    float sc=1.f/w;
    float pr=.64f*pitch;
    float pix=(float)w/span;
    float oo=smooth(48,102,span);
    for(int j=b;j<e;j++){
        float v=((j+.5f)-h*.5f)*sc;
        float div=1/(1+pr*v);
        float row=v*span*div*(1+pitch*.54f);
        float rx0=row*sy+locx,ry0=row*cy+locy;
        for(int i=0;i<w;i++){
            float u=(i+.5f)*sc-.5f,x=u*span*div;
            float xx=x*cy+rx0,yy=-x*sy+ry0;
            int col=(int)floorf(xx),line=(int)floorf(yy+.5f);
            float ix=xx-col,iy=yy-line+.5f;
            uint32_t hash=avalanche((col+92731u)*3233u+(line+83293u)*40571u);
            float s=dice(hash),k=dice(hash>>16);
            float drift=smooth(2.f,8.f,span);
            float movement=wave(t*1.2f+col*.215f+line*.48f)*.05f;
            float wobble=settle*(.06f+.095f*wave(s*PI*2+.45f*t)) +movement*drift;
            float fillet=fminf(ix,1.f-ix);
            float edge=fminf(fillet,fminf(iy,1.f-iy));
            float sep=.009f+.003f*s;
            float bevel=smooth(sep,sep+.011f,edge);
            float on=smooth(sep-.004f,sep+.004f,edge);
            float rim=smooth(sep+.026f,sep,edge);
            float ni=(ix-.5f)*(k-.5f)*.034f;
            float feature=0;
            if(mass>.0005f){
                float mx=1024+col*16+8,my=512+line*16;
                if(mx>0&&mx<2047&&my>0&&my<1023)feature=fetch(motto,2048,1024,mx,my)/255.f;
            }
            float engraving=0,side=0,occlude=0,reflection=0;
            if(on>0){
                int ch=hash>>24;
                float tileU=ix+(iy-.5f)*(.02f*s-.01f),tileV=iy+ni+wobble;
                int lead=(line==0&&(col==-1||col==0));
                byte *f=lead?hero:atlas;
                int aW=lead?3072:2048,aH=lead?1536:2048;
                int a=lead?1536:128;
                float aX=(lead?(col+1):(ch&15))*a,aY=(lead?0:(ch>>4))*a;
                float tx=aX+a*sat(tileU),ty=aY+a*sat(tileV);
                float radius=fminf(2.f,.36f*a/pix);
                float d=fetch(f,aW,aH,tx,ty);
                if(radius>.45f){
                    d=(d+fetch(f,aW,aH,tx+radius,ty)+fetch(f,aW,aH,tx,ty+radius)+fetch(f,aW,aH,tx+radius,ty+radius))*.25f;
                }
                engraving=d/255.f;
                float ds=fetch(f,aW,aH,tx+a*.014f,ty-a*.037f)/255.f;
                float dt=fetch(f,aW,aH,tx+a*.008f,ty-a*.018f)/255.f;
                side=sat(fmaxf(dt,ds)-engraving);
                occlude=fetch(f,aW,aH,tx+a*.026f,ty-a*.059f)/255.f;
                float bevelscale=fmaxf(.95f,.0038f*a);
                reflection=fmaxf(0.f,d-fetch(f,aW,aH,tx-bevelscale,ty-bevelscale))/255.f;
            }
            float grain=wrap(timber,1024,(ix+s*6)*852.f,(iy+k*9)*790.f);
            float rough=wrap(timber,1024,(iy+s)*231.f,(ix-k)*200.f);
            float tone=(grain-123)*.92f+(rough-130)*.16f;
            float r0=1.f+.36f*k-.27f*s+wobble;
            float ray=u-sun+.31f*v;
            float gleam=ratio(ray*4.5f+.22f*s)*.78f+ratio((ray+.39f)*19.f)*.35f;
            float lamp=.52f+.74f*gleam+focus*.28f;
            float ground=(41.f+tone*.54f+rim*(iy<.26f?69.f:-17.f)-occlude*22.f)*(.42f+.58f*bevel);
            float top=169.f+tone*.9f+gleam*59.f+reflection*117.f;
            float surface=mix(ground,top,engraving)+side*(12+tone*.22f);
            surface=surface*on*r0*lamp*mix(1.f,.76f,drift);
            surface+=rim*on*ratio((edge-sep-.006f)*318.f)*(iy<.28f||ix<.19f?46.f:8.f);
            surface*=mix(1.f,.53f+.47f*ratio((v-field+u*.18f)*5),1.f-drift);
            surface=mix(surface,surface*.27f+feature*(79.f+surface*.76f+64.f*engraving+gleam*46.f),mass);
            surface=mix(surface,203.f-engraving*189.f+tone*.3f,ink);
            if(remove>0 && line==0&&col==0){
                surface*=1.f-remove;
            }
            dst[j*w+i]=lum(surface);
        }
    }
}

/* Add the flux of a subpixel point to four film samples. */
static inline void deposit(float *img,int w,int h,float u,float v,float q){
    if(u<0.f||u>=w-1.f||v<0.f||v>=h-1.f)return;
    int x=u,y=v;
    float x1=(u-x),y1=(v-y);
    float *p=img+y*w+x;
    p[0]+=q*(1-x1)*(1-y1);p[1]+=q*x1*(1-y1);
    p[w]+=q*(1-x1)*y1;p[w+1]+=q*x1*y1;
}
/* Packed emitter records. Project the same grains through two ideograms and
   into an orbiting disc. Depth, circular velocity, and phase are per emitter. */
KERNEL stellar(int w,int h,int b,int e,float *plate,float *pool,float count,
    float clock,float morph,float fly,float open,float yaw,float inclination,
    float roll,float depth,float zoom,float panX,float panY,float sparkle,float disperse){
    if(b)return;
    float cr=cosf(roll),sr=sinf(roll),cp=cosf(inclination),sp=sinf(inclination);
    float mag=w/1920.f, t=clock;
    for(int j=0;j<(int)count;j++){
        float *p=&pool[12*j];
        float ax=p[0],ay=p[1],bx=p[2],by=p[3],r=p[4],phase=p[5],z=p[6];
        float rnd=p[7],s=p[8],d=p[9],bright=p[10],vel=p[11];
        float angle=phase+yaw+t*vel;
        float x=wave(angle+PI*.5f)*r, y=wave(angle)*r;
        float v=cp*y-sp*z,dist=depth+sp*y+cp*z;
        float projection=zoom/fmaxf(.14f,dist);
        float gx=panX+projection*(x*cr-sr*v),gy=panY+projection*(x*sr+cr*v);
        float q=bright;
        if(fly<1.f || open<1.f){
            float o=smooth(.0f,.56f,open-.42f*rnd);
            float m=smooth(0.f,.62f,morph-.36f*(.53f*rnd+.47f*ax+.23f));
            float k=smooth(.0f,.65f,fly-.34f*s);
            float spread=(m-m*m)*4;
            float curl=spread*(.043f+.119f*d)*(.56f+.44f*wave(t*1.75f+s*7.04f));
            float sx=mix(ax,bx,m)+curl*wave(10.5f*s+5*m+11*ay);
            float sy=mix(ay,by,m)+curl*wave(7.2f*rnd+6*m-18*ax);
            if(o<1.f){
                float spin=(1.f-o)*(.2f+.46f*s)*(.42f+d);
                sx+=spin*wave(rnd*PI*2+o*1.54f);
                sy+=spin*wave(rnd*PI*2+o*1.54f+PI*.5f);
            }
            float swirl=k*(1-k)*4;
            float v0=wave(9.f*s+2*m+k*4)*swirl*.084f;
            float rot=(k*(1.34f+d*.96f)),c=wave(rot+PI*.5f),ss=wave(rot);
            float sx0=sx*c-sy*ss,sy0=sx*ss+sy*c;
            gx=mix(sx0,gx,k)+v0;
            gy=mix(sy0,gy,k)+swirl*.096f*wave(6.f*d+sx*2.+k*5);
            float flutter=.00075f*(1-k)*(.2f+s*s*6.f);
            gx+=flutter*wave(3*t+52*s);
            gy+=flutter*wave(2*t+105*d);
            q=mix(.075f+.11f*d+fminf(bright,.9f)*.13f,q,smooth(.03f,.97f,k));
            q*=.03f+.97f*smooth(-.03f,.44f,open-rnd*.16f);
        }
        float intensity=mix(.91f+.09f*wave(3*rnd+t*1.3f+1.7f*s),.7f+.5f*wave(t*2.4f+phase*2+66*rnd),sparkle);
        if(disperse>0.f){
            float step=smooth(0.f,.71f,disperse-rnd*.29f);
            gx+=wave(t*2.1f+14*d)*step*1.3f;gy+=wave(19*s+t)*step*1.15f;
            q*=1.f-step;
        }
        float u=w*.5f+w*gx,vv=h*.5f+w*gy;
        float light=q*intensity*mag*mag;
        if(dist<=.18f&&fly>=1.f)continue;
        deposit(plate,w,h,u,vv,light);
        if(light>mag*mag*2.8f){
            float size=fminf(2.25f*mag,sqrtf(light)*.31f);
            deposit(plate,w,h,u-size,vv,light*.09f);deposit(plate,w,h,u+size,vv,light*.09f);
            deposit(plate,w,h,u,vv-size,light*.09f);deposit(plate,w,h,u,vv+size,light*.09f);
        }
    }
}
KERNEL develop(int w,int h,int b,int e,byte *out,float *plate,float exposure,float floor){
    for(int i=b*w;i<e*w;i++){
        float v=fmaxf(0.f,plate[i]*exposure);
        out[i]=lum(floor+(255.f-floor)*v/(.93f+v));
    }
}
