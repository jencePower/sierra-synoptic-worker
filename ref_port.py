"""Line-by-line Python port of the reference front_id (Sansom & Catto, MIT licence, (c) 2022 Phil Sansom)
used ONLY to validate Sierra Hotel's JS engine on identical input (R is not available here).
Arrays are [lat, lon] with latitude ASCENDING (the R code works on [lon, lat] after invert_lat)."""
import numpy as np, contourpy

R_EARTH = 6378137.0  # opts$radius in identify_fronts.R

def compute_rh(T, q, p_pa):
    a1w,a3w,a4w=611.21,17.502,32.19; a1i,a3i,a4i=611.21,22.587,-0.7; t0,ti=273.16,250.16; eps=0.621981
    e = p_pa*q/(q+eps*(1-q))
    esw = a1w*np.exp(a3w*(T-t0)/(T-a4w)); esi = a1i*np.exp(a3i*(T-t0)/(T-a4i))
    alpha = np.ones_like(T); alpha[T<=ti]=0
    m=(ti<T)&(T<t0); alpha[m]=((T[m]-ti)/(t0-ti))**2
    es = alpha*esw+(1-alpha)*esi
    return 100*e/es

def compute_thetaw(T, RH, p_hpa):
    p0=1000; Rd=287.04; cpd=1005.7; eps=0.622; kappad=Rd/cpd; C=273.15; a=17.67; b=243.5; esC=6.112
    es = esC*np.exp(a*(T-C)/(T-C+b)); e = RH/100*es
    with np.errstate(all='ignore'):
        td = C + b*np.log(e/esC)/(a-np.log(e/esC))
        r = eps*e/(p_hpa-e)
        tl = 1/(1/(td-56)+np.log(T/td)/800)+56
        thetal = T*(p0/(p_hpa-e))**kappad*(T/tl)**(0.28*r)
        thetae = thetal*np.exp((3036/tl-1.78)*r*(1+0.448*r))
    a0,a1,a2,a3,a4=7.101574,-20.68208,16.11182,2.574631,-5.205688
    b1,b2,b3,b4=-3.552497,3.781782,-0.6899655,-0.5929340
    X=thetae/C
    tw = thetae-np.exp((a0+a1*X+a2*X**2+a3*X**3+a4*X**4)/(1+b1*X+b2*X**2+b3*X**3+b4*X**4))
    m=(thetae<173.15)|np.isnan(thetae); tw[m]=thetae[m]
    return tw

def smooth_2d(x, n):
    z=x.copy(); ny,nx=z.shape
    for _ in range(n):
        y=z.copy()
        z[1:-1,1:-1]=(y[1:-1,1:-1]+y[:-2,1:-1]+y[2:,1:-1]+y[1:-1,:-2]+y[1:-1,2:])/5
        z[0,0]=(y[0,0]+y[1,0]+y[0,1])/3; z[0,-1]=(y[0,-1]+y[1,-1]+y[0,-2])/3
        z[-1,0]=(y[-1,0]+y[-2,0]+y[-1,1])/3; z[-1,-1]=(y[-1,-1]+y[-2,-1]+y[-1,-2])/3
        z[1:-1,0]=(y[1:-1,0]+y[:-2,0]+y[2:,0]+y[1:-1,1])/4; z[1:-1,-1]=(y[1:-1,-1]+y[:-2,-1]+y[2:,-1]+y[1:-1,-2])/4
        z[0,1:-1]=(y[0,1:-1]+y[1,1:-1]+y[0,:-2]+y[0,2:])/4; z[-1,1:-1]=(y[-1,1:-1]+y[-2,1:-1]+y[-1,:-2]+y[-1,2:])/4
    return z

def fd(x, h, axis):
    x=np.moveaxis(x,axis,-1); z=np.empty_like(x)
    z[...,0]=(x[...,1]-x[...,0])/h; z[...,-1]=(x[...,-1]-x[...,-2])/h; z[...,1:-1]=(x[...,2:]-x[...,:-2])/(2*h)
    return np.moveaxis(z,-1,axis)

def fd2(x, h, axis):
    x=np.moveaxis(x,axis,-1); z=np.empty_like(x)
    z[...,0]=x[...,0]-2*x[...,1]+x[...,2]; z[...,1:-1]=x[...,:-2]-2*x[...,1:-1]+x[...,2:]; z[...,-1]=x[...,-3]-2*x[...,-2]+x[...,-1]
    return np.moveaxis(z/(h*h),-1,axis)

def compute_tfp(lon, lat, tw, u, v, nsmooth, radius):
    dd=np.pi/180; dy=radius*dd; dx=radius*np.cos(dd*lat)*dd   # per degree
    dlon=(lon.max()-lon.min())/(len(lon)-1); dlat=(lat.max()-lat.min())/(len(lat)-1)
    tw=smooth_2d(tw,nsmooth); u=smooth_2d(u,nsmooth); v=smooth_2d(v,nsmooth)
    dtdx=fd(tw,dlon,1)/dx[:,None]; dtdy=fd(tw,dlat,0)/dy
    G=np.sqrt(dtdx**2+dtdy**2); G[G==0]=np.nan
    dGdx=fd(G,dlon,1)/dx[:,None]; dGdy=fd(G,dlat,0)/dy
    tfp=(dtdx*dGdx+dtdy*dGdy)/G
    frloc=fd2(G,dlon,1)/dx[:,None]**2+fd2(G,dlat,0)/dy**2
    gG=np.sqrt(dGdx**2+dGdy**2); gG[gG==0]=np.nan
    abz=G+(1/np.sqrt(2))*dx[:,None]*gG
    frs=u*dGdx/gG+v*dGdy/gG
    return dict(tw=tw,frloc=frloc,tfp=tfp,maggrad=abz,frspeed=frs,G=G)

def bilin(lon,lat,z,px,py):
    out=np.full(len(px),np.nan)
    for k,(x,y) in enumerate(zip(px,py)):
        i=np.searchsorted(lon,x)-1; j=np.searchsorted(lat,y)-1
        if i<0 or j<0 or i>=len(lon)-1 or j>=len(lat)-1: continue
        tx=(x-lon[i])/(lon[i+1]-lon[i]); ty=(y-lat[j])/(lat[j+1]-lat[j])
        out[k]=(z[j,i]*(1-tx)+z[j,i+1]*tx)*(1-ty)+(z[j+1,i]*(1-tx)+z[j+1,i+1]*tx)*ty
    return out

def gcd_km(a,b,radius):
    la1,lo1,la2,lo2=map(np.radians,(a[1],a[0],b[1],b[0]))
    h=np.sin((la2-la1)/2)**2+np.cos(la1)*np.cos(la2)*np.sin((lo2-lo1)/2)**2
    return 2*radius*np.arcsin(np.sqrt(np.minimum(1,h)))/1000

def identify(lon,lat,D,thresh_t,thresh_g,minlength,searchrad,radius):
    gen=contourpy.contour_generator(lon,lat,np.ma.masked_invalid(D['frloc']),name='serial',line_type='Separate')
    lines=gen.lines(0.0)
    fronts=[]
    for L in lines:
        x,y=L[:,0],L[:,1]
        tfp=bilin(lon,lat,D['tfp'],x,y); mg=bilin(lon,lat,D['maggrad'],x,y); fs=bilin(lon,lat,D['frspeed'],x,y)
        mask=np.where((tfp<thresh_t)&(thresh_g<mg))[0]
        if len(mask)==0: continue
        def store(idx,append):
            seg=dict(x=list(x[idx]),y=list(y[idx]),tfp=list(tfp[idx]),mg=list(mg[idx]),fs=list(fs[idx]))
            if append and fronts:
                for k in seg: fronts[-1][k]+=seg[k]
            else: fronts.append(seg)
        alpha=mask[0]; append=False
        for i in range(len(mask)-1):
            if mask[i]+1<mask[i+1]:
                store(np.arange(alpha,mask[i]+1),append)
                d=[gcd_km((x[mask[i]],y[mask[i]]),(x[k],y[k]),radius) for k in range(mask[i]+1,mask[i+1]+1)]
                if all(dd<=searchrad for dd in d): append=True; alpha=mask[i]+1
                else: append=False; alpha=mask[i+1]
        store(np.arange(alpha,mask[-1]+1),append)
    out=[]
    for f in fronts:
        n=len(f['x']); L=0 if n==1 else sum(gcd_km((f['x'][k],f['y'][k]),(f['x'][k+1],f['y'][k+1]),radius) for k in range(n-1))
        if L>=minlength: f['len']=L; out.append(f)
    return out
