"""The plant's machines and fittings. Run: python machines.py <out.glb> [names...]   finishes: hard.js / machines.js"""
import sys, numpy as np, math
from hs import Model, write, R
ALL = {}
def model(f): ALL[f.__name__] = f; return f
def feet(m, P, h=.09, f='iron'):
    for x, z in P: m.cyl(f, .034, .014, x, .007, z, n=16); m.cyl(f, .011, h, x, h / 2, z, n=10, b=0); m.cyl(f, .02, .014, x, h - .012, z, n=6)
def hinge(m, x, y, z, f='ss'): m.cyl(f, .011, .09, x, y, z, n=12); m.box(f, .04, .07, .006, x + .022, y, z - .004, b=.002)

@model
def mincer():
    m = Model('mincer'); m.gore = lambda V: np.exp(-(((V[:, 0] - 1.2) / .25) ** 2 + ((V[:, 1] - .7) / .5) ** 2)) * .9 + np.clip(1 - (V[:, 1] - .85) / .5, 0, 1) * (V[:, 1] > .85) * .35 + .1
    m.box('ss', 1.04, .82, .84, 0, .55, 0, b=.018); m.box('iron', .96, .05, .76, 0, .115, 0); feet(m, [(x, z) for x in (-.44, .44) for z in (-.34, .34)])
    # front: a door on two hinges, its latch, louvres, the plate it was built with
    m.box('ss', .62, .62, .014, -.12, .56, .427, b=.005); [hinge(m, -.44, y, .437) for y in (.36, .76)]; m.cyl('iron', .022, .02, .14, .56, .44, axis='z', n=18); m.box('iron', .016, .11, .014, .14, .53, .456, b=.004)
    for i in range(7): m.box('ss', .3, .011, .02, -.12, .33 + i * .026, .436, b=.002, rx=35)
    m.bolts('ss', [(x, y, .428) for x in (.24, .48) for y in (.2, .9)])
    # the drive end: a finned motor hung off the back, its box, its cable
    m.cyl('green', .15, .38, -.72, .62, 0, axis='x', n=28, b=.01); m.cyl('green', .158, .05, -.53, .62, 0, axis='x', n=28)
    for i in range(16): a = i / 16 * 2 * math.pi; m.box('green', .30, .032, .007, -.72, .62 + math.cos(a) * .163, math.sin(a) * .163, b=.0015, rx=math.degrees(a))
    m.lathe('green', [(0, 0), (.06, 0), (.135, .02), (.15, .06), (.14, .06), (.12, .03), (0, .015)], -.965, .62, 0, axis='x', n=24); m.box('green', .12, .06, .11, -.70, .80, 0, b=.008); m.tube('rubber', [(-.70, .84, .04), (-.70, .95, .12), (-.60, .98, .3), (-.53, 1.02, .42)], .011)
    # the throat, and the tray over it: folded sheet, deep, with a rolled lip and gussets
    m.lathe('ss', [(.17, 0), (.17, .26), (.21, .26), (.21, .285), (.15, .285), (.15, 0)], 0, .94, 0, n=36, b=.003)
    t = m.box('ss', 1.36, .40, 1.10, 0, 1.55, 0, b=.02); m.cut(t, m.box('ss', 1.31, .40, 1.05, 0, 1.575, 0, b=0), m.cyl('ss', .15, .3, 0, 1.36, 0, n=36, b=0))
    for z in (-.56, .56): m.tube('ss', [(-.69, 1.752, z), (.69, 1.752, z)], .016, smooth=0)
    for x in (-.69, .69): m.tube('ss', [(x, 1.752, -.56), (x, 1.752, .56)], .016, smooth=0)
    for sx in (-1, 1):
        for sz in (-1, 1): m.poly('ss', [(0, 0), (.24, 0), (0, -.30)], .008, sx * .20, 1.35, sz * .2, ry=(0 if sx > 0 else 180) + (-40 if sx * sz > 0 else 40)); m.tube('iron', [(sx * .5, 1.36, sz * .4), (sx * .47, .97, sz * .37)], .018, smooth=0)
    # the barrel, the ring nut you'd need two hands and a bar to shift, the plate
    m.cyl('ss', .165, .56, .78, .70, 0, axis='x', n=40, b=.008); m.cyl('ss', .195, .035, .53, .70, 0, axis='x', n=40); m.bolts('ss', [(.553, .70 + math.cos(a) * .178, math.sin(a) * .178) for a in np.arange(8) * math.pi / 4], axis='x', r=.009)
    m.cyl('ss', .205, .10, 1.09, .70, 0, axis='x', n=40, b=.01)
    for i in range(6): a = i * math.pi / 3; m.box('ss', .075, .05, .045, 1.09, .70 + math.cos(a) * .218, math.sin(a) * .218, b=.008, rx=math.degrees(a))
    p = m.cyl('iron', .152, .024, 1.142, .70, 0, axis='x', n=40, b=.002); H = [(0, 0)] + [(r * math.cos(a), r * math.sin(a)) for r, k in ((.045, 6), (.088, 12), (.128, 18)) for a in np.arange(k) * 2 * math.pi / k]
    m.cut(p, *[m.cyl('iron', .0145, .09, 1.142, .70 + y, z, axis='x', n=10, b=0) for y, z in H]); m.cyl('iron', .143, .01, 1.118, .70, 0, axis='x', n=30, b=0)
    # the control box on its post
    m.box('ss', .05, .42, .05, -.40, 1.13, .48); m.box('yellow', .24, .34, .13, -.40, 1.36, .50, b=.012); m.box('yellow', .225, .325, .012, -.40, 1.36, .572, b=.004); m.cyl('black', .034, .012, -.46, 1.44, .584, axis='z', n=24); m.lathe('red', [(0, .03), (.02, .029), (.032, .018), (.03, .006), (.014, 0)], -.46, 1.44, .588, axis='z', n=20); m.cyl('black', .026, .012, -.35, 1.44, .584, axis='z', n=20); m.cyl('greenlit', .018, .018, -.35, 1.44, .59, axis='z', n=18); m.cyl('black', .026, .014, -.40, 1.32, .584, axis='z', n=20); m.box('black', .012, .046, .02, -.40, 1.32, .596, b=.004, rz=30); m.bolts('ss', [(x, y, .579) for x in (-.495, -.305) for y in (1.22, 1.50)], r=.005, h=.004)
    return m

@model
def conveyor():
    m = Model('conveyor'); L = 3.6; m.gore = lambda V: np.exp(-((V[:, 1] - .85) / .12) ** 2) * .55
    for z in (-.36, .36): # folded channel, slotted, bolted together in the middle
        s = np.sign(z); c = [(-.075, 0), (.075, 0), (.075, .035), (.068, .035), (.068, .007), (-.068, .007), (-.068, .035), (-.075, .035)]; m.poly('green', [(y, x) for y, x in c], L, 0, .80, z - s * .017, b=.002, ry=90, rz=90 if s > 0 else -90) if False else None
        m.box('green', L, .15, .007, 0, .80, z, b=.002); m.box('green', L, .007, .04, 0, .8715, z - s * .02, b=.002); m.box('green', L, .007, .04, 0, .7285, z - s * .02, b=.002); m.box('green', .30, .12, .008, 0, .80, z + s * .007, b=.002); m.bolts('galv', [(x, y, z + s * .012) for x in (-.11, .11) for y in (.77, .83)])
        for x in np.arange(-1.6, 1.61, .4): m.box('green', .012, .13, .03, x, .80, z - s * .016, b=.002)
        for x in np.arange(-1.5, 1.6, 1.): m.box('ss', .03, .15, .006, x, .90, z - s * .012, b=.002); m.bolts('galv', [(x, .855, z - s * .006)], r=.007)
        m.box('ss', L - .16, .075, .004, 0, .935, z - s * .05, b=.0015); m.tube('ss', [(-L / 2 + .08, .974, z - s * .05), (L / 2 - .08, .974, z - s * .05)], .006, smooth=0, n=8)
    for x in (-1.45, -.35, .75, 1.5):
        for z in (-.33, .33): m.box('green', .06, .66, .06, x, .415, z, b=.004); m.box('green', .13, .10, .008, x, .74, z + np.sign(z) * .024, b=.002); m.bolts('galv', [(x + d, .74, z + np.sign(z) * .03) for d in (-.045, .045)], r=.008)
        feet(m, [(x, -.33), (x, .33)], .10); m.box('green', .04, .04, .62, x, .24, 0); m.box('green', .04, .04, .62, x, .62, 0)
    for a, b_ in ((-1.45, -.35), (.75, 1.5)): m.tube('green', [(a, .26, .33), (b_, .60, .33)], .011, smooth=0); m.tube('green', [(a, .26, -.33), (b_, .60, -.33)], .011, smooth=0)
    for x in (-L / 2 + .07, L / 2 - .07): m.cyl('ss', .056, .62, x, .835, 0, axis='z', n=28); m.cyl('ss', .014, .80, x, .835, 0, axis='z', n=12); [m.box('iron', .10, .10, .03, x, .835, z, b=.012) for z in (-.385, .385)]; [m.cyl('iron', .032, .02, x, .835, z, axis='z', n=20) for z in (-.405, .405)]
    y0, y1, xe = .892, .778, L / 2 - .07; b = [(-xe, y1)] + [(-xe - .057 * math.sin(t), .835 - .057 * math.cos(t)) for t in np.linspace(.2, 2.94, 9)] + [(-xe, y0)] + [(x, y0) for x in np.arange(-1.5, 1.51, .5)] + [(xe, y0)] + [(xe + .057 * math.sin(t), .835 + .057 * math.cos(t)) for t in np.linspace(.2, 2.94, 9)] + [(xe, y1)]
    belt = m.poly('belt', b, .56, 0, 0, 0, b=.002)
    for x in np.arange(-1.4, 1.41, .56): m.cyl('ss', .024, .60, x, .752, 0, axis='z', n=14)
    # the drive under the tail end
    m.box('green', .20, .20, .20, -1.12, .60, .06, b=.02); m.cyl('green', .085, .30, -1.12, .60, -.19, axis='z', n=26, b=.008)
    for i in range(12): a = i / 12 * 2 * math.pi; m.box('green', .02, .006, .24, -1.12 + math.cos(a) * .092, .60 + math.sin(a) * .092, -.18, b=.001, rz=math.degrees(a))
    m.lathe('green', [(0, 0), (.05, 0), (.078, .016), (.088, .05), (.078, .05), (0, .03)], -1.12, .60, -.395, axis='z', n=20); g = m.poly('yellow', [(-.10, -.08), (.10, -.08), (.13, .10), (.62 - .4, .27), (.10, .30), (-.04, .22), (-.12, .06)], .05, -1.14, .58, .44, b=.012); m.tube('rubber', [(-1.05, .68, -.2), (-.95, .5, -.3), (-1.2, .2, -.36), (-1.45, .03, -.4), (-1.8, .012, -.42)], .011)
    # the tray under it
    t = m.box('ss', L - .7, .07, .60, .1, .43, 0, b=.008); m.cut(t, m.box('ss', L - .72, .07, .58, .1, .438, 0, b=0)); m.box('water', L - .73, .008, .57, .1, .428, 0, b=0)
    # the stop station
    ex = L / 2 - .3; m.box('galv', .045, 1.0, .045, ex, .5, -.50); m.box('galv', .16, .012, .16, ex, .006, -.50); m.bolts('galv', [(ex + a, .016, -.5 + c) for a in (-.06, .06) for c in (-.06, .06)], axis='y'); m.box('yellow', .16, .22, .11, ex, 1.08, -.50, b=.012); m.box('yellow', .15, .21, .01, ex, 1.08, -.441, b=.004); m.cyl('black', .04, .012, ex, 1.09, -.43, axis='z', n=24); m.lathe('red', [(0, .042), (.026, .04), (.042, .026), (.040, .012), (.018, 0)], ex, 1.09, -.425, axis='z', n=24); m.tube('rubber', [(ex, .97, -.5), (ex + .05, .8, -.53), (ex + .03, .4, -.53), (ex + .035, .02, -.53)], .009)
    return m

@model
def autopsy():
    m = Model('autopsy'); m.gore = lambda V: np.exp(-((V[:, 1] - .93) / .09) ** 2) * .5 + np.exp(-(((V[:, 0] - .85) / .18) ** 2)) * .4 * (V[:, 1] > .6)
    m.box('ss', .62, .05, .46, 0, .025, 0, b=.015); m.bolts('ss', [(x, .053, z) for x in (-.27, .27) for z in (-.19, .19)], axis='y'); m.box('ss', .44, .72, .32, 0, .40, 0, b=.05, taper=(.86, .86)); m.box('ss', .30, .34, .008, 0, .38, .158, b=.003); m.cyl('iron', .012, .014, .11, .38, .166, axis='z', n=16)
    m.box('ss', .72, .05, .5, 0, .785, 0, b=.02); t = m.box('ss', 2.12, .13, .84, .02, .875, 0, b=.02); m.cut(t, m.box('ss', 2.04, .13, .76, .02, .915, 0, b=.0), m.cyl('ss', .035, .3, .62, .85, 0, n=20, b=0)) # one welded tray, its floor falling to the foot
    for i in range(11): m.box('ss', 1.44, .012, .028, -.20, .858, -.30 + i * .06, b=.004) # the ribs that keep him out of it
    m.lathe('ss', [(.045, 0), (.045, .006), (.034, .006), (.03, -.004), (0, -.004)], .62, .852, 0, n=24)
    s = m.box('ss', .36, .30, .56, .86, .76, 0, b=.03); m.cut(s, m.box('ss', .32, .30, .52, .86, .785, 0, b=0)); m.lathe('ss', [(.03, 0), (.03, .1), (.026, .1), (.026, 0)], .86, .52, 0, n=16); m.tube('ss', [(.86, .54, 0), (.86, .40, 0), (.70, .36, 0), (.3, .36, 0), (.15, .36, 0)], .028)
    m.lathe('ss', [(.028, 0), (.028, .03), (.018, .04), (.018, .07)], 1.02, .94, -.14, n=18); m.tube('chrome', [(1.02, .98, -.14), (1.02, 1.26, -.14), (.99, 1.36, -.13), (.90, 1.38, -.09), (.84, 1.30, -.06), (.835, 1.22, -.06)], .013); m.cyl('chrome', .018, .03, .835, 1.21, -.06, n=16)
    for z in (-.24, -.04): m.cyl('ss', .02, .05, 1.02, .97, z, n=16); m.box('chrome', .015, .012, .085, 1.02, 1.0, z, b=.004, ry=20); m.box('chrome', .085, .012, .015, 1.02, 1.0, z, b=.004, ry=20)
    m.tube('rubber', [(1.03, .96, .15), (1.06, 1.05, .22), (1.08, .80, .38), (1.02, .45, .42), (.8, .38, .40), (.62, .55, .42), (.60, .80, .455)], .012); m.box('ss', .05, .09, .035, .60, .87, .445, b=.008); m.cyl('black', .014, .12, .60, .93, .46, n=12); m.lathe('chrome', [(.012, 0), (.022, .03), (.022, .04), (0, .04)], .60, .985, .46, n=16)
    m.box('rubber', .16, .10, .30, -.78, .915, 0, b=.02); return m

@model
def sink():
    m = Model('sink'); m.gore = lambda V: np.exp(-((V[:, 1] - .80) / .07) ** 2) * .7 + (V[:, 1] > .9) * .1
    b = m.box('enamel', .56, .20, .44, 0, .81, .23, b=.03); m.cut(b, m.box('enamel', .46, .20, .31, 0, .85, .26, b=0)); m.box('enamel', .56, .05, .09, 0, .925, .052, b=.018); m.box('water', .455, .006, .305, 0, .80, .26, b=0); m.lathe('chrome', [(.028, .004), (.022, .006), (.018, 0), (0, 0)], 0, .806, .26, n=20)
    m.lathe('chrome', [(.026, .16), (.026, .10), (.018, .09), (.018, 0)], 0, .56, .24, n=18); m.tube('chrome', [(0, .57, .24), (0, .48, .24), (0, .45, .20), (0, .49, .13), (0, .53, .09), (0, .53, .01)], .018); m.cyl('chrome', .035, .008, 0, .53, .006, axis='z', n=20)
    for x in (-.15, .15): m.cyl('chrome', .02, .02, x, .955, .05, n=20); m.cyl('chrome', .012, .04, x, .98, .05, n=14); [m.box('chrome', *(q), x, 1.002, .05, b=.005, ry=25 * x * 8) for q in ((.07, .013, .013), (.013, .013, .07))]; m.tube('copper', [(x, .72, .06), (x, .5, .04), (x, .3, .03), (x, .02, .03)], .008)
    m.cyl('chrome', .022, .02, 0, .955, .05, n=20); m.tube('chrome', [(0, .96, .05), (0, 1.08, .055), (0, 1.12, .10), (0, 1.10, .17), (0, 1.065, .185)], .012)
    for x in (-.24, .24): m.poly('iron', [(0, 0), (.30, 0), (.30, -.02), (.04, -.22), (0, -.22)], .012, x, .71, .005, ry=-90)
    f = m.box('ss', .47, .62, .02, 0, 1.52, .012, b=.004); m.cut(f, m.box('ss', .43, .58, .05, 0, 1.52, .012, b=0)); m.bolts('ss', [(x, y, .024) for x in (-.225, .225) for y in (1.25, 1.79)], r=.005, h=.004); m.box('black', .10, .19, .09, .38, 1.24, .05, b=.014); m.box('black', .06, .03, .05, .38, 1.135, .07, b=.006); return m

@model
def washtrough():
    m = Model('washtrough'); m.gore = lambda V: np.exp(-((V[:, 1] - .72) / .12) ** 2) * .5
    t = m.box('ss', 1.86, .30, .50, 0, .76, .28, b=.025); m.cut(t, m.box('ss', 1.80, .30, .44, 0, .80, .28, b=0)); m.box('ss', 1.86, .42, .02, 0, 1.10, .02, b=.004); m.box('water', 1.79, .006, .43, 0, .70, .28, b=0)
    for z in (.03, .53): m.tube('ss', [(-.93, .911, z), (.93, .911, z)], .012, smooth=0)
    for x in (-.80, .80): m.box('ss', .045, .60, .045, x, .33, .46); m.box('ss', .045, .60, .045, x, .33, .08); m.box('ss', .03, .03, .36, x, .20, .27); feet(m, [(x, .46), (x, .08)], .05)
    for i in range(3):
        x = -.6 + i * .6; m.cyl('ss', .024, .02, x, 1.12, .036, axis='z', n=20); m.tube('chrome', [(x, 1.12, .03), (x, 1.12, .10), (x, 1.17, .16), (x, 1.24, .20), (x, 1.26, .26), (x, 1.20, .30), (x, 1.15, .30)], .012); m.cyl('chrome', .016, .03, x, 1.135, .30, n=16)
        m.box('ss', .20, .13, .012, x, .50, .55, b=.004, rx=-12); m.tube('ss', [(x, .50, .54), (x, .52, .44), (x, .60, .40), (x, .62, .30)], .010); m.box('black', .09, .17, .08, x + .24, 1.20, .07, b=.012); m.box('black', .055, .025, .045, x + .24, 1.105, .09, b=.006); m.tube('copper', [(x, 1.12, .012), (x, 1.40, .012), (x, 1.44, .016)], .008, smooth=3)
    m.tube('copper', [(-1.0, 1.44, .02), (1.5, 1.44, .02)], .011, smooth=0); m.lathe('ss', [(.02, 0), (.02, .16)], 0, .45, .28, n=14); m.tube('ss', [(0, .60, .28), (0, .48, .28), (.02, .30, .28), (.03, .02, .20)], .024)
    # the reel
    m.box('red', .05, .34, .06, 1.32, 1.16, .03); m.cyl('iron', .02, .20, 1.32, 1.16, .12, axis='z', n=14); [m.lathe('red', [(.03, 0), (.25, 0), (.265, .006), (.265, .012), (.25, .012), (.03, .012)], 1.32, 1.16, z, axis='z', n=36, b=0) for z in (.055, .185)]
    for k in range(4):
        for j in range(3): m.ring('rubber', .10 + j * .035, .0165, 1.32, 1.16, .075 + k * .033, axis='z', n=36, m=8)
    m.tube('rubber', [(1.49, 1.16, .10), (1.505, .8, .12), (1.45, .3, .22), (1.30, .03, .50), (.9, .02, .85), (.45, .02, .9), (.30, .02, 1.15), (.55, .02, 1.30)], .0165, n=8); m.cyl('brass', .018, .10, .60, .025, 1.32, axis='x', n=14, ry=-15); m.lathe('brass', [(.010, 0), (.020, .05), (.022, .09), (.016, .09), (.008, .02)], .64, .025, 1.33, axis='x', n=14, ry=-15); return m

@model
def vat():
    m = Model('vat', True); r = .82; m.gore = lambda V: np.exp(-((V[:, 1] - 1.9) / .25) ** 2) * .5
    m.lathe('iron', [(0, .16), (r - .08, .16), (r - .02, .19), (r, .25), (r, 1.98), (r + .035, 1.99), (r + .045, 2.015), (r + .035, 2.04), (r - .01, 2.04), (r - .025, 2.02), (r - .025, .3), (0, .3)], n=56)
    for y in (.62, 1.28): m.lathe('iron', [(r, -.05), (r + .012, -.05), (r + .012, .05), (r, .05)], 0, y, 0, n=56); [m.lathe('iron', [(.013, 0), (.012, .006), (.006, .010), (0, .011)], math.sin(a) * (r + .012), y + s, math.cos(a) * (r + .012), axis='z', n=8, ry=math.degrees(a)) for a in np.arange(36) * math.pi / 18 for s in (-.03, .03)]
    for a in (45, 135, 225, 315): x, z = math.sin(R(a)) * (r - .08), math.cos(R(a)) * (r - .08); m.box('iron', .13, .26, .13, x, .13, z, b=.01, ry=a); m.box('iron', .22, .016, .22, x, .008, z, ry=a)
    # the hatch he's fed in and scraped out by
    A = 62; sx, cz = math.sin(R(A)), math.cos(R(A)); M = lambda o: (sx * (r + o), cz * (r + o)); x, z = M(.02); m.cyl('iron', .23, .09, x, .62, z, axis='z', n=36, ry=A, b=.006); x, z = M(.085); m.cyl('iron', .26, .03, x, .62, z, axis='z', n=36, ry=A, b=.006)
    for i in range(6): a = i * math.pi / 3; u, v = math.cos(a) * .235, math.sin(a) * .235; x, z = M(.105); m.box('iron', .05, .07, .05, x + u * cz, .62 + v, z - u * sx, b=.008, ry=A); x, z = M(.14); m.tube('iron', [(x + u * cz - .05 * cz, .62 + v, z - u * sx + .05 * sx), (x + u * cz + .05 * cz, .62 + v, z - u * sx - .05 * sx)], .009, smooth=0)
    # steam in, tallow out
    m.tube('pipe', [(-.95, 3.0, -.35), (-.95, 1.9, -.35), (-.95, 1.0, -.35), (-.93, .55, -.32), (-.80, .45, -.25)], .05, smooth=4); [m.cyl('pipe', .085, .028, -.95, y, -.35, n=24) for y in (1.55, 1.585, 2.6, 2.635)]; m.bolts('iron', [(-.95 + math.cos(a) * .068, 1.605, -.35 + math.sin(a) * .068) for a in np.arange(6) * math.pi / 3], axis='y', r=.008)
    m.cyl('brass', .055, .13, -.95, 1.2, -.35, n=20); m.cyl('brass', .022, .14, -.95, 1.2, -.24, axis='z', n=14); m.ring('red', .10, .012, -.95, 1.2, -.165, axis='z', n=32); [m.box('red', .19, .014, .010, -.95, 1.2, -.165, b=.003, rz=a) for a in (0, 60, 120)]; m.cyl('brass', .055, .035, -.95, 1.80, -.25, axis='z', n=24); m.tube('brass', [(-.95, 1.72, -.32), (-.95, 1.75, -.25), (-.95, 1.78, -.25)], .009); m.cyl('white', .047, .004, -.95, 1.80, -.231, axis='z', n=24, b=0); m.box('black', .004, .04, .002, -.945, 1.81, -.228, b=0, rz=-40)
    m.cyl('iron', .04, .20, .18, .30, r + .06, axis='z', n=18); m.cyl('iron', .065, .02, .18, .30, r + .15, axis='z', n=20); m.box('iron', .02, .13, .03, .18, .38, r + .10, b=.006, rz=20)
    # the ladder
    for x in (-.21, .21): m.tube('iron', [(x - .28, .0, r + .22), (x - .28, 2.05, r + .16), (x - .28, 2.45, r + .15), (x - .28, 2.55, r + .02), (x - .28, 2.45, r - .1), (x - .28, 2.1, r - .06)], .017, smooth=4)
    for y in np.arange(.26, 2.1, .27): m.tube('iron', [(-.49, y, r + .215 - y * .029), (-.07, y, r + .215 - y * .029)], .012, smooth=0, n=8)
    return m

@model
def smokerack():
    m = Model('smokerack'); m.gore = lambda V: 0 * V[:, 0] + .05
    for x in (-.95, .95):
        for z in (-.36, .36): m.box('soot', .045, 1.98, .045, x, 1.14, z); m.box('soot', .09, .02, .09, x, .155, z); m.box('iron', .05, .09, .012, x - .035 * 0, .105, z - .026); m.box('iron', .05, .09, .012, x, .105, z + .026); m.cyl('rubber', .055, .034, x, .056, z, axis='z', n=24, b=.008); m.cyl('iron', .014, .07, x, .056, z, axis='z', n=10); [m.poly('soot', [(0, 0), (.11, 0), (0, .11)], .006, x, .19, z, rz=0 if x < 0 else 90)]
        m.box('soot', .04, .04, .70, x, 2.11, 0); m.box('soot', .04, .04, .70, x, 1.16, 0); m.box('soot', .04, .04, .70, x, .21, 0)
    for z in (-.36, .36): m.box('soot', 1.90, .04, .04, 0, 2.11, z); m.box('soot', 1.90, .04, .04, 0, .21, z)
    for z in (-.3, 0, .3): m.tube('soot', [(-.97, 2.05, z), (.97, 2.05, z)], .013, smooth=0); [m.box('soot', .03, .06, .03, x, 2.075, z) for x in (-.93, .93)]
    t = m.box('soot', 1.84, .06, .68, 0, .25, 0, b=.008); m.cut(t, m.box('soot', 1.81, .06, .65, 0, .262, 0, b=0)); m.box('fat', 1.80, .012, .64, 0, .243, 0, b=0); return m

@model
def gurney():
    m = Model('gurney'); m.gore = lambda V: np.exp(-((V[:, 1] - .72) / .1) ** 2) * .35
    for z in (-.29, .29): m.tube('chrome', [(-.95, .70, z), (.95, .70, z)], .017, smooth=0); m.tube('chrome', [(-.80, .24, z), (.80, .24, z)], .016, smooth=0); m.tube('chrome', [(-.42, .72, z), (-.42, .92, z * 1.05), (-.36, .95, z * 1.05), (.36, .95, z * 1.05), (.42, .92, z * 1.05), (.42, .72, z)], .010, smooth=4); [m.tube('chrome', [(x, .72, z), (x, .94, z * 1.05)], .007, smooth=0, n=8) for x in (-.2, 0, .2)]
    for x in (-.95, .95): m.tube('chrome', [(x, .70, -.29), (x * 1.08, .70, -.24), (x * 1.08, .70, .24), (x, .70, .29)], .017, smooth=5)
    for x in (-.80, .80): m.tube('chrome', [(x, .24, -.29), (x, .24, .29)], .016, smooth=0)
    m.box('ss', 1.88, .02, .60, 0, .725, 0, b=.006); m.box('ss', 1.5, .012, .5, 0, .262, 0, b=.004)
    for s in (-1, 1):
        for z in (-.24, .24): m.tube('chrome', [(s * .62, .69, z), (s * -.25 + s * .2, .26, z)], .014, smooth=0)
    m.cyl('chrome', .03, .42, 0, .48, 0, n=20); m.cyl('ss', .045, .22, 0, .37, 0, n=22)
    for x in (-.80, .80):
        for z in (-.29, .29): m.cyl('chrome', .014, .08, x, .21, z, n=12); m.box('ss', .06, .012, .05, x, .172, z); [m.box('ss', .05, .11, .005, x, .12, z + d, b=.002) for d in (-.02, .02)]; m.cyl('rubber', .068, .03, x, .068, z, axis='z', n=26, b=.008); m.cyl('ss', .03, .034, x, .068, z, axis='z', n=18)
    return m

@model
def fridge_door(): # one of the morgue's: 0.56 x 0.5, origin at its middle, its face at z .025
    m = Model('fridge_door', False); m.gore = lambda V: np.exp(-(((V[:, 0] - .15) / .12) ** 2 + (V[:, 1] / .15) ** 2)) * .8
    m.box('ss', .575, .515, .045, 0, 0, 0, b=.014); m.box('ss', .47, .41, .012, 0, 0, .024, b=.008); m.box('rubber', .585, .525, .014, 0, 0, -.026, b=.004)
    for y in (-.15, .15): m.box('chrome', .13, .042, .012, -.225, y, .032, b=.005); m.cyl('chrome', .013, .075, -.292, y, .032, n=14); m.bolts('ss', [(-.25, y, .040), (-.19, y, .040)], r=.006, h=.004)
    m.box('chrome', .075, .12, .016, .20, 0, .034, b=.008); m.cyl('chrome', .020, .034, .20, .0, .055, axis='z', n=20); m.poly('chrome', [(-.018, .018), (-.022, -.02), (-.012, -.15), (.012, -.15), (.022, -.02), (.018, .018)], .014, .20, 0, .078, b=.005); m.box('chrome', .035, .06, .03, .272, 0, .030, b=.008)
    f = m.box('brass', .12, .065, .008, -.02, .13, .034, b=.003); m.cut(f, m.box('brass', .10, .045, .05, -.02, .13, .034, b=0)); return m
@model
def fridge_frame(): # the bank they're set in: 2 x 2.3
    m = Model('fridge_frame'); f = m.box('ss', 2.02, 2.30, .24, 0, 1.15, .12, b=.01); m.cut(f, *[m.box('ss', .545, .485, .40, (c - 1) * .63, .42 + r * .66, .12, b=0) for r in range(3) for c in range(3)])
    for y in (.09, .75, 1.41, 2.07): m.box('ss', 1.96, .022, .012, 0, y, .243, b=.004)
    m.box('iron', 2.02, .08, .22, 0, .04, .13); m.box('ss', 1.98, .10, .02, 0, 2.21, .245, b=.006); [m.box('iron', .42, .008, .02, -.4, 2.185 + i * .016, .256, b=.002, rx=30) for i in range(4)]; m.cyl('chrome', .045, .02, .55, 2.21, .262, axis='z', n=28); m.cyl('white', .038, .004, .55, 2.21, .272, axis='z', n=28, b=0); m.box('red', .004, .03, .002, .555, 2.217, .275, b=0, rz=-35); return m
@model
def fridge_tray():
    m = Model('fridge_tray', False); t = m.box('ss', .50, .05, 1.80, 0, -.205, -.62, b=.01); m.cut(t, m.box('ss', .47, .05, 1.77, 0, -.193, -.62, b=0)); [m.cyl('ss', .016, .03, s * .255, -.215, z, axis='x', n=14) for s in (-1, 1) for z in (-1.4, -.9, -.4, .1)]; return m

@model
def cabinet(): # steel and glass, for what they kept
    m = Model('cabinet'); [m.box('green', .02, 1.86, .36, s * .72, .97, .19, b=.004) for s in (-1, 1)]; m.box('green', 1.46, 1.86, .012, 0, .97, .012); m.box('green', 1.50, .03, .40, 0, 1.915, .195, b=.008); m.box('green', 1.46, .04, .36, 0, .06, .19); [feet(m, [(x, z) for x in (-.68, .68) for z in (.05, .33)], .05)]
    for y in (.50, 1.10, 1.70 - .2): m.box('green', 1.42, .018, .34, 0, y, .185, b=.004); m.box('green', 1.42, .03, .008, 0, y - .01, .352, b=.002)
    for s in (-1, 1): # two doors, one hanging open
        op = 0 if s < 0 else 68; m.at(s * .715, 0, .375, op); f = m.box('green', .71, 1.76, .02, -s * .357, .97, 0, b=.004); m.cut(f, m.box('green', .62, 1.66, .06, -s * .357, .97, 0, b=0)); m.box('glass', .62, 1.66, .004, -s * .357, .97, 0, b=0); m.box('chrome', .012, .12, .02, -s * .685, 1.0, .02, b=.004); [m.cyl('green', .009, .07, 0, y, 0, n=10) for y in (.3, .97, 1.64)]; m.at()
    return m

if __name__ == '__main__':
    want = sys.argv[2:] or list(ALL); write(sys.argv[1], [ALL[n]() for n in want])
