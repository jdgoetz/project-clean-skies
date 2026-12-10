"""Forecast-only features at the aircraft location and along a two-hour plume path."""
import numpy as np
from scipy.ndimage import map_coordinates

RADIUS = 6371000.0
GROUPS = {'downwind':['path_mean_rh','path_end_rh'], 'vertical_motion':['omega'], 'cloud_ice':['ice'],
          'snow':['snow'], 'cloud_cover':['cover'], 'rotation':['vorticity'], 'spreading':['divergence']}

class Weather:
    def __init__(self, arrays, lat, lon, p):
        self.lat, self.lon, self.grids, self.levels = lat, lon, {}, {}
        for key in ('u','v','rh','omega','ice','snow','cover'):
            if key in arrays:
                self.grids[key] = arrays[key]
                if p is not None:
                    levels = np.log(arrays['p_'+key])
                    assert np.all(np.diff(levels)>0)
                    self.levels[key]=np.interp(np.log(p),levels,np.arange(len(levels)),left=np.nan,right=np.nan)

    def sample(self, key, lat, lon):
        if key not in self.grids:
            return np.full(len(lat), np.nan)
        iy=(lat-self.lat[0])/(self.lat[1]-self.lat[0])
        ix=(lon-self.lon[0])/(self.lon[1]-self.lon[0])
        points=[iy,ix]
        if key in self.levels: points.insert(0,self.levels[key])
        return map_coordinates(self.grids[key],points,order=1,mode='constant',cval=np.nan,
                               prefilter=False,output=np.float64)

def extract(current, following, lat, lon):
    """Use forecast pressure velocity locally. Advect at release pressure to isolate horizontal transport."""
    y=lat.copy(); x=lon.copy()
    cos=np.cos(np.deg2rad(y));tan=np.tan(np.deg2rad(y))
    u=current.sample('u',y,x);v=current.sample('v',y,x)
    # Central differences have a two-degree span on a spherical latitude/longitude grid.
    dx=2*np.deg2rad(1.)*RADIUS*cos;dy=2*np.deg2rad(1.)*RADIUS
    du_dx=(current.sample('u',y,x+1)-current.sample('u',y,x-1))/dx
    dv_dx=(current.sample('v',y,x+1)-current.sample('v',y,x-1))/dx
    du_dy=(current.sample('u',y+1,x)-current.sample('u',y-1,x))/dy
    dv_dy=(current.sample('v',y+1,x)-current.sample('v',y-1,x))/dy
    result={k:current.sample(k,y,x) for k in ('omega','ice','snow','cover')}
    result['vorticity']=dv_dx-du_dy+u*tan/RADIUS
    result['divergence']=du_dx+dv_dy-v*tan/RADIUS
    rhs=[]
    for step in range(12):
        f=step/18
        if step:
            u=(1-f)*current.sample('u',y,x)+f*following.sample('u',y,x)
            v=(1-f)*current.sample('v',y,x)+f*following.sample('v',y,x)
        x=x+np.rad2deg(600*u/(RADIUS*np.cos(np.deg2rad(y))))
        y=y+np.rad2deg(600*v/RADIUS)
        f=(step+1)/18
        rhs.append((1-f)*current.sample('rh',y,x)+f*following.sample('rh',y,x))
    result['path_mean_rh']=np.mean(rhs,axis=0);result['path_end_rh']=rhs[-1]
    return result
