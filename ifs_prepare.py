#!/usr/bin/env python3
"""IFS GRIB (one run, one step) -> region inputs for the synoptic builder.
   analysis grid: 0.5 deg block mean of the native 0.25 deg (the validated AA method), on the region padded by 12 deg
   legacy grid:   the app's own 4 deg point grid of the region (for the LEGACY comparison only)
   display grid:  1 deg (centred 5x5 native box mean) for the fields drawn behind the fronts"""
import sys, os, json, math, numpy as np
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import experiment as E
from ref_port import smooth_2d
REG={"NAT":(-62,8,28,64),"EU":(-20,28,32,68),"NAM":(-126,-64,24,54),"EAT":(-50,30,35,68)}   # EAT: Europe and North Atlantic, validation against DWD charts only
def J(a,nd=3): return [None if (v!=v) else round(float(v),nd) for v in np.asarray(a).ravel()]
def main(files,region,out):
    lo0,lo1,la0,la1=REG[region]; E.PAD=(lo0-12,lo1+12,max(-89,la0-12),min(89,la1+12))
    A,meta=E.load(files)
    # 0.5 deg analysis (AA k=2) + geostrophic wind from gh850 at native, averaged the same way
    lat,lon,T,RH,U,V,MSL=E.make_grid(A,"AA",2)
    ug,vg=E.geostrophic(A); UG=E.block(ug,2,A["below"]); VG=E.block(vg,2,A["below"])
    OROG=E.block(A["orog"],2) if "orog" in A else np.zeros_like(T)
    MASK=(E.block(A["below"].astype(float),2)>0.5)
    # support fields on the analysis grid, smoothed like theta_w (24 five-point passes)
    nsm=int(round((1.55**2-0.5**2/12)/(0.4*0.25)))
    Ms=smooth_2d(np.where(np.isnan(MSL),np.nanmean(MSL),MSL),nsm); Us=smooth_2d(np.nan_to_num(U),nsm); Vs=smooth_2d(np.nan_to_num(V),nsm)
    Rm=6371000.0; phi=np.radians(lat)[:,None]; dl=np.radians(abs(lon[1]-lon[0]))
    def ddx(F): return np.gradient(F,axis=1)/(Rm*np.cos(phi)*dl)
    def ddy(F): return np.gradient(F,np.radians(lat),axis=0)/Rm
    LAPP=ddx(ddx(Ms))+ddy(ddy(Ms)); ZETA=ddx(Vs)-ddy(Us)
    # legacy 4 deg point grid exactly as the app requests it
    la=np.arange(la1,la0-1e-6,-4.0); lo=np.arange(lo0,lo1+1e-6,4.0)
    ri=[int(np.argmin(abs(A["lat"]-x))) for x in la]; ci=[int(np.argmin(abs(A["lon"]-x))) for x in lo]; s=lambda a:a[np.ix_(ri,ci)]
    Tn=np.where(A["below"],np.nan,A["t"]-273.15)
    # 1 deg display grid
    dla=np.arange(la1,la0-1e-6,-1.0); dlo=np.arange(lo0,lo1+1e-6,1.0)
    di=[int(np.argmin(abs(A["lat"]-x))) for x in dla]; dj=[int(np.argmin(abs(A["lon"]-x))) for x in dlo]
    def box(F):
        o=np.empty((len(di),len(dj)))
        for a,i in enumerate(di):
            for b,j in enumerate(dj): o[a,b]=np.nanmean(F[max(0,i-2):i+3,max(0,j-2):j+3])
        return o
    u,v=box(A["u"]),box(A["v"])
    disp=dict(lats=[float(x) for x in dla],lons=[float(x) for x in dlo],elev=J(box(A["orog"]) if "orog" in A else np.zeros((len(di),len(dj))),0),
      vars=dict(temperature_850hPa=J(box(A["t"])-273.15,1),relative_humidity_850hPa=J(box(A["RH"]),0),geopotential_height_850hPa=J(box(A["gh"]),0),
                pressure_msl=J(box(A["msl"]),1),wind_speed_850hPa=J(np.hypot(u,v)/0.514444,1),wind_direction_850hPa=J((np.degrees(np.arctan2(-u,-v))+360)%360,0)))
    g=lambda a,nd=4:[[None if v!=v else round(float(v),nd) for v in row] for row in np.asarray(a)]
    o=dict(region=region,domain=dict(lonMin=lo0,lonMax=lo1,latMin=la0,latMax=la1),meta=meta,
      ana=dict(lat=[float(x) for x in lat],lon=[float(x) for x in lon],T=g(T,3),RH=g(RH,2),U=g(U,3),V=g(V,3),UG=g(UG,3),VG=g(VG,3),
               OROG=J(OROG,0),MASK=[int(x) for x in MASK.ravel()],LAPP=[float('%.4g'%x) for x in LAPP.ravel()],ZETA=[float('%.4g'%x) for x in ZETA.ravel()]),
      leg=dict(lat=[float(x) for x in A["lat"][ri]],lon=[float(x) for x in A["lon"][ci]],T=g(s(Tn),3),RH=g(s(A["RH"]),2),U=g(s(A["u"]),3),V=g(s(A["v"]),3)),
      disp=disp)
    json.dump(o,open(out,"w"),default=str); print(region,"analysis",T.shape,"legacy",(len(ri),len(ci)),"display",(len(di),len(dj)))
if __name__=="__main__": main(sys.argv[1:-2],sys.argv[-2],sys.argv[-1])
