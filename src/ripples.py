"""Two impulses on a single water surface. Input time is the film clock."""
from functools import lru_cache
from math import pi
import numpy as np
import ctypes as ct
from core import sm, TMP


@lru_cache(maxsize=2)
def spectrum(index):
    # The slope of a circular mode is proportional to J1(k r).
    # Integrate near the centre, use its far-field expansion elsewhere.
    r = np.arange(4096, dtype=np.float64)[:, None] / 8192
    k = np.arange(42., 760., 5.)
    z = r * k
    u = 1 / np.maximum(z, 1.)
    phase = z - .75 * pi
    j = np.sqrt(2 / pi * u) * ((1 + (15/128)*u*u) * np.cos(phase)
                               - .375*u * np.sin(phase))
    near = z < 8
    a = np.cos(pi*(np.arange(32) + .5)/32)
    j[near] = np.mean(np.sin(z[near,None]*a)*a,axis=1)
    gravity = 1.58
    tension = .0000082
    omega = np.sqrt(gravity*k + tension*k**3)
    # Both impulses travel in the same medium. A slightly smaller second
    # contact excites a wider range of short capillary waves.
    peak = 186 + index*25
    weights = np.exp(-.5*((k-peak)/14.8)**2)
    weights += .169*np.exp(-.5*((k-peak-24)/69)**2)
    weights += .038*np.exp(-.5*((k-424)/99)**2)
    weights /= weights.sum()
    modes = j * weights * np.sqrt(.30*pi*k)
    modes *= .37 + .63*(1-np.exp(-(r/.033)**2))
    return modes.astype('f'), omega, k


def slope(age, index):
    if age <= 0:
        return np.zeros(4096, np.float32)
    modes, omega, k = spectrum(index)
    amp = (.061+.056*sm(age,.45,2.62))*sm(age,0,.28)*sm(age,5.35-index*.89,4.07-index*.94)
    driver = np.sin(omega*age) * np.exp(-age*.00000185*k*k)
    # A moving contact settles after releasing the first packet.
    settle = max(0.,age-(1.009-index*.095))
    driver += .391*sm(settle,0,.63)*np.sin(omega*settle)*np.exp(-settle*.0000022*k*k)
    slope = amp * (modes @ driver.astype('f'))
    return (.122*np.tanh(slope/.122)).astype('f')


@lru_cache(maxsize=1)
def _lens():
    lib = ct.CDLL(str(TMP/'Ripples.dll'))
    lib.crossing.argtypes = [ct.c_int]*4 + [ct.c_void_p]*4 + [ct.c_float]*4
    lib.crossing.restype = None
    return lib


def exposure(age,index):
    # Gauss-Legendre quadrature over a 24 ms shutter.
    offset = .012*np.sqrt(.6)
    return np.stack([slope(age,index),
                     slope(age-offset,index),
                     slope(age+offset,index)])


def ripples(b, t):
    clock = 89. + t*.3
    base = b.sea.at(clock)
    zoom = .233 + .114*(t-189.42)/6.
    light = sm(t,189.42,190.58)*sm(t,195.44,194.12)
    first = exposure(t-189.95,0)
    second = exposure(t-191.19,1)
    negative = b.blank()
    fn = _lens().crossing
    n = b.lens.threads
    args = (negative.ctypes.data, base.ctypes.data, first.ctypes.data, second.ctypes.data,
            b.sea.n, clock, zoom, light)
    def expose(i):
        fn(b.w,b.h,b.h*i//n,b.h*(i+1)//n,*args)
    if n == 1:
        expose(0)
    else:
        tuple(b.lens.pool.map(expose,range(n)))
    return negative
