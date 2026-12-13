"""A monochrome macro lens following a rotating chain of silver droplets."""

from functools import lru_cache
from math import sin, cos, pi

import cv2 as cv
import numpy as np

# Pad for one off-screen center and the full radius of its splat.
_GUARD = 64


@lru_cache(maxsize=1)
def _sculpture():
    rng = np.random.default_rng(7323)
    def droplets(y, distance, tangent, radius, gloss, phase):
        angle = 2*pi*y/.635 + phase
        x = distance*np.cos(angle) - tangent*np.sin(angle)
        z = distance*np.sin(angle) + tangent*np.cos(angle)
        brightness = gloss * rng.uniform(.68, 1.15, len(y))
        return np.stack((x, y, z, radius, brightness), axis=1)

    # Paired spiral rails with an irregular coating of much smaller droplets.
    step = .635 / 13
    anchors = step*np.arange(-20, 24)
    a = np.repeat(anchors, 48)
    k = np.arange(len(a))
    j = k % 6
    theta = rng.uniform(0, 2*pi, len(k))
    y = a + step*(k//6 % 4)/4 + rng.normal(0, .003, len(k))*(j != 0)
    distance = .145 + np.where(j >= 3, .019*np.sin(theta),
                               rng.normal(0, .003 + .006*(j > 0)))
    tangent = np.where(j >= 3, .018*np.cos(theta), .016*((j+1)%3 - 1))
    radius = rng.uniform(np.choose(j, [.013,.007,.007,.003,.003,.003]),
                         np.choose(j, [.018,.011,.011,.007,.007,.007]))
    rails = droplets(y, distance, tangent, radius, np.where(j == 0, 1., .91),
                     pi*(k//24 % 2))

    # Thin transverse links. Each is a single cluster with a few larger beads.
    y = np.repeat(anchors, 18)
    a = np.tile(np.linspace(-.127, .127, 18), len(anchors))
    q = rng.normal(0, .0016, len(y))
    r = rng.uniform(.0074, .0095, len(y)) + .002*(np.arange(len(y))%4 == 0)
    links = droplets(y + rng.normal(0, .001, len(y)), a, q, r, .89, 0)
    i = rng.random(len(y)) < .53
    chips = droplets(y[i] + rng.choice([-.008,.008], i.sum()), a[i],
                     q[i], rng.uniform(.0035,.005, i.sum()), .75, 0)

    model = np.vstack((rails, links, chips)).astype(np.float32)
    # Neighboring droplets partially screen the key light as the chain turns.
    # Precompute their average direction over short sections of the sculpture.
    indices = np.arange(len(model))[:, None] + np.arange(-12, 13)
    neighbors = model[indices % len(model)]
    delta = model[:, None, :3] - neighbors[:, :, :3]
    reach = model[:, None, 3] + neighbors[:, :, 3]
    falloff = np.sum(delta*delta, axis=2) / reach**2
    weight = np.exp(-falloff*1.5) * neighbors[:, :, 3] / reach
    direction = np.sum(delta * (weight/reach)[:, :, None], axis=1)
    return np.concatenate([model, direction], axis=1).T.copy()


@lru_cache(maxsize=1)
def _silver():
    u = np.linspace(-1, 1, 257, dtype=np.float32)
    x, y = u[None, :], u[:, None]
    z = np.sqrt(np.maximum(0, 1 - x*x - y*y))
    key = np.maximum(0, .57*z - .47*x - .67*y)
    edge = np.maximum(0, .17*z + .96*x + .23*y)
    top = np.maximum(0, .50*z + .24*x - .832*y)
    rim = (1-z)**2
    v = (5 + 47*key + 128*key**5 + 346*key**44 +
         70*edge**3 + 189*edge**20 + 194*top**30 + 135*rim)
    v += 57*np.exp(-((z - .59) * 8)**2) * (1-key)
    v += 64*np.exp(-((y - .34*x - .54) * 14)**2) * z
    return np.ascontiguousarray(v)


@lru_cache(maxsize=20)
def _stamp(lo, hi, n):
    """Cache quarter-pixel sphere samples for highlights and the depth buffer."""
    a, b = np.mgrid[-hi:hi+1, -hi:hi+1]
    keep = (a*a + b*b) <= (hi + 1)**2
    dx = b[keep].astype(np.intp)
    dy = a[keep].astype(np.intp)
    offsets = dy * (n + 2*_GUARD) + dx
    index = np.arange((hi - lo)*64, dtype=np.float32)[:, None]
    r = lo + .25*(index//16 + 1)
    u = (dx.astype(np.float32) - (index%4)*.25)/r
    v = (dy.astype(np.float32) - ((index//4)%4)*.25)/r
    shell = 1 - u*u - v*v
    luma = cv.remap(_silver(), u*128+128, v*128+128, cv.INTER_LINEAR)
    shade = luma.clip(0, 508).astype(np.int32)
    depth = np.rint(np.sqrt(np.maximum(0, shell))*r*(16384/n))
    surface = depth.astype(np.int32) << 16
    surface[shell<0] = -1500000000
    return offsets, shade, surface


def _negative(n, t):
    x, y, z, r, albedo, nx, ny, nz = _sculpture()
    phase = .35 + t * .348
    lateral = x*cos(phase) - z*sin(phase)
    depth = z*cos(phase) + x*sin(phase)
    axis = y - .009*t
    tilt = -.125 + .04*sin(.34*t)
    z = depth*cos(tilt) + axis*sin(tilt)
    h = axis*cos(tilt) - depth*sin(tilt)
    roll = .47 + .055*sin(.31*t)
    scale = n * (.96 + .008*t) / (1 - .54*z)
    x = (.5 + .014*sin(.26*t))*n + (lateral*cos(roll) - h*sin(roll))*scale
    y = .49*n + (lateral*sin(roll) + h*cos(roll))*scale
    r = r*scale
    # Project the occlusion direction onto a stationary off-camera soft box.
    key = (-.72*(nx*cos(phase) - nz*sin(phase))
           - .39*ny + .53*(nz*cos(phase) + nx*sin(phase)))
    exposure = (.78 + 1.62*z - .4*h) * (1. + .85*key)
    luma = albedo * np.clip(exposure, .20, 1.16)
    inside = (x+r > 0) & (x-r < n) & (y+r > 0) & (y-r < n)
    b = _GUARD
    w = n + 2*b
    buf = np.zeros(w*w, np.int32)
    x4, y4 = np.rint(x*4).astype(np.intp), np.rint(y*4).astype(np.intp)
    offset = (y4//4 + b)*w + x4//4 + b
    r4 = np.rint(r*4).astype(np.int32)
    stamp = (r4-1)*16 + x4%4 + 4*(y4%4)
    # A packed z-buffer chooses the nearest surface with one max operation.
    # Low 16 bits store brightness (up to 508 x 128), high bits store depth.
    strength = np.rint(luma*96).astype(np.int32)
    center = np.rint((z + .5)*16384).astype(np.int32) << 16
    lo = 0
    for radius in (3, 4, 5, 6, 7, 8, 10, 12, 14, 16, 19, 23, 30):
        idx = inside & (r4 > 4*lo) & (r4 <= 4*radius)
        if idx.any():
            offsets, light, shell = _stamp(lo, radius, n)
            sample = stamp[idx] - lo*64
            coord = offset[idx, None] + offsets
            packed = light[sample]
            packed *= strength[idx, None]
            packed += shell[sample]
            packed += center[idx, None]
            np.maximum.at(buf, coord.ravel(), packed.ravel())
        lo = radius
    buf = buf.reshape(w, w)[b:b+n, b:b+n]
    image = cv.convertScaleAbs(buf & 65535, alpha=1./96)
    return image, (buf >> 22).astype(np.uint8)


@lru_cache(maxsize=2)
def _light(n):
    out = n
    n = 160
    u = np.arange(n, dtype=np.float32) / n
    x, y = u[None, :], u[:, None]
    rng = np.random.default_rng(163)
    f = np.zeros((n, n), np.float32)
    for k in (4, 8, 16, 32, 64):
        noise = rng.standard_normal((k,k), dtype=np.float32)
        f += cv.resize(noise, (n,n), interpolation=cv.INTER_CUBIC)/k**.7
    mist = np.exp(-((x-.41 + .26*y)**2 + (y-.15)**2)*7)
    plate = np.clip(4 + (17 + 12*f)*mist, 0, 50).astype(np.uint8)
    return cv.resize(plate, (out, out), interpolation=cv.INTER_CUBIC)


@lru_cache(maxsize=2)
def _haze(n, layer):
    rng = np.random.default_rng(8521+layer)
    field = np.zeros((n*3//2, n*3//2), np.uint8)
    count = 63 if layer else 274
    for x, y, r, strength in rng.random((count, 4)):
        if layer:
            radius, peak = (.006 + .028*r*r)*n, 10 + 13*strength
        else:
            radius, peak = (.0014 + .006*r*r)*n, 18 + 54*strength
        cv.circle(field, (int(1.5*n*x), int(1.5*n*y)), max(1, round(radius)),
                  int(peak*(1.12-y)), -1, cv.LINE_AA)
    return cv.GaussianBlur(field, (0,0), (.011 if layer else .0029)*n)


def _atmosphere(n, t):
    m = n//2
    d = m*(.75 - .007*t)
    near = cv.getRectSubPix(_haze(m,1), (m,m), (d-.009*m*t, d+.016*m*t))
    far = cv.getRectSubPix(_haze(m,0), (m,m), (d+.004*m*t, d-.001*m*t))
    return cv.add(_light(n), cv.resize(cv.add(near,far), (n,n)))


def _diffuse(frame, sigma):
    if sigma < 3:
        return cv.GaussianBlur(frame, (0,0), sigma)
    n = frame.shape[0]
    m = round(n / sigma * 2)
    d = cv.resize(frame, (m,m), interpolation=cv.INTER_AREA)
    return cv.resize(cv.GaussianBlur(d, (0,0), 1.94), (n,n))


def helix(size, t):
    """Return a square unsigned 8-bit film frame at time t in seconds."""
    n = 800
    image, depth = _negative(n, t)
    target = .093 + .044*sin(t*.46)
    defocus = np.abs(np.arange(256, dtype=np.float32)/256 - .5 - target)
    curve = np.maximum(0, 1 - 4.8*defocus)
    focus = cv.LUT(depth, (curve*255).astype(np.uint8))
    focus = cv.dilate(focus, np.ones((5,5), np.uint8))
    focus = cv.blur(focus, (5,5))
    sharp = _diffuse(image, n*.00074)
    half = cv.resize(image, (n//2, n//2), interpolation=cv.INTER_AREA)
    soft = cv.resize(cv.GaussianBlur(half, (9,9), 1.54), (n,n))
    frame = cv.add(cv.multiply(sharp, focus, scale=1./255),
                   cv.multiply(soft, cv.bitwise_not(focus), scale=1./255))
    frame = cv.addWeighted(frame, .98, _diffuse(frame, n*.016), .2, 0)
    frame = cv.add(frame, _atmosphere(n,t))
    if n != size:
        method = cv.INTER_AREA if size < n else cv.INTER_CUBIC
        frame = cv.resize(frame, (size,size), interpolation=method)
    rng = np.random.default_rng(round(t*1000)+5315)
    grain = rng.integers(0, 256, (size,size), dtype=np.uint8)
    return cv.addWeighted(frame, 1., grain, .029, -3.69)
