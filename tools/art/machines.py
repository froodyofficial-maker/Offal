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

# ---------- the lift ----------
@model
def liftcab():
    m = Model('liftcab', False); H = 2.96; m.box('iron', 1.94, .05, 1.94, 0, .025, 0, b=.006)
    for i in range(17): # chequer plate: raised tears, the way they roll it
        for k in range(17): x, z = -.88 + i * .11, -.88 + k * .11; m.box('iron', .052, .006, .013, x, .0515, z, b=0, ry=45 if (i + k) % 2 else -45)
    for x in (-.94, .94):
        for z in (-.94, .94): m.box('yellow' if z < 0 else 'green', .07, H, .07, x, H / 2, z)
        for y in (.32, 1.02, 2.62): m.box('green', .045, .06, 1.82, x, y, 0)
        m.box('green', .012, .26, 1.82, x, .17, 0, b=.002); m.tube('iron', [(x * .93, 1.02, -.8), (x * .93, 1.02, .8)], .018, smooth=0); [m.box('iron', .06, .03, .03, x * .97, 1.02, z) for z in (-.7, 0, .7)]
        for i in range(12): # the mesh: flat bar, woven corner to corner, riveted where it crosses
            z = -.88 + i * .16
            for d in (1, -1): a, b = z, z + d * .8; lo = max(-.90, min(.90, a)); hi = max(-.90, min(.90, b)); f = lambda q: 1.06 + (q - a) / (b - a) * 1.54; m.tube('iron', [(x + d * .006, f(lo), lo), (x + d * .006, f(hi), hi)], .0065, smooth=0, n=5) if abs(hi - lo) > .05 else None
    m.box('green', 1.82, .06, .045, 0, 1.02, .94); m.box('green', 1.82, .06, .045, 0, .32, .94); m.box('green', 1.82, .06, .045, 0, 2.62, .94); m.box('green', 1.82, .26, .012, 0, .17, .94, b=.002)
    for x in (-.46, 0, .46): m.box('green', .05, 1.62, .035, x, 1.82, .94)
    m.box('iron', 1.94, .10, .05, 0, H - .06, -.95); m.box('iron', 1.90, .035, .09, 0, .062, -.93)
    for z in (-.6, 0, .6): m.box('green', 1.9, .06, .05, 0, H - .05, z)
    for i in range(14): m.box('iron', .012, .03, 1.86, -.91 + i * .14, H - .1, 0, b=0)
    m.cyl('iron', .11, .06, 0, H - .13, .2, n=26); m.lathe('iron', [(.105, 0), (.112, 0), (.112, -.012), (.105, -.012)], 0, H - .20, .2, n=26)
    for i in range(8): a = i * math.pi / 4; m.tube('iron', [(math.sin(a) * .108, H - .16, .2 + math.cos(a) * .108), (math.sin(a) * .11, H - .27, .2 + math.cos(a) * .11), (math.sin(a) * .05, H - .36, .2 + math.cos(a) * .05), (0, H - .375, .2)], .0045, n=6, smooth=3)
    m.tube('rubber', [(.92, 1.62, .1), (.92, 2.2, .12), (.90, 2.8, .14), (.6, H - .1, .18), (.1, H - .1, .2)], .014); return m
@model
def liftgate(): # a folding gate, shut: pivots and crossed flats, on a track. Origin at the sill, the gate in z 0
    m = Model('liftgate', False); H = 2.72
    for i in range(12): x = -.94 + i * .171; m.box('iron', .018, H, .010, x, H / 2 + .02, 0, b=.002); m.cyl('ss', .018, .014, x, .03, 0, axis='z', n=16); m.cyl('ss', .018, .014, x, H + .02, 0, axis='z', n=16)
    for y0 in (.15, .95, 1.75):
        for i in range(11):
            x = -.94 + i * .171
            for d in (0, 1): m.tube('iron', [(x, y0 + (0 if d else .62), .009 + d * .006), (x + .171, y0 + (.62 if d else 0), .009 + d * .006)], .0062, smooth=0, n=5)
        for i in range(12): x = -.94 + i * .171; [m.cyl('ss', .009, .02, x, y0 + q, .012, axis='z', n=10, b=0) for q in (0, .62)]
        for i in range(11): m.cyl('ss', .009, .022, -.94 + (i + .5) * .171, y0 + .31, .014, axis='z', n=10, b=0)
    m.box('iron', .05, .34, .05, .90, 1.15, .03, b=.01); m.tube('brass', [(.90, 1.02, .05), (.90, 1.05, .10), (.90, 1.25, .10), (.90, 1.28, .05)], .011); return m
@model
def liftpanel(): # 0.5 x 0.7, facing +z; the lamps and the lever go on in the game
    m = Model('liftpanel', False); m.gore = lambda V: np.exp(-((V[:, 0] / .12) ** 2 + ((V[:, 1] + .12) / .16) ** 2)) * .8
    m.box('green', .52, .72, .08, 0, 0, -.012, b=.01); m.box('ss', .46, .66, .006, 0, 0, .030, b=.002); m.bolts('ss', [(x, y, .034) for x in (-.21, .21) for y in (-.31, .31)], r=.007, h=.005)
    for i in range(6): x, y = -.18 + (i % 3) * .18, .2 - i // 3 * .12; m.lathe('chrome', [(.026, 0), (.038, 0), (.038, .008), (.030, .014), (.026, .010)], x, y, .032, axis='z', n=22)
    m.box('brass', .20, .075, .010, 0, -.08, .035, b=.004); m.box('iron', .20, .16, .012, 0, -.25, .034, b=.004); m.lathe('ss', [(.028, 0), (.034, 0), (.034, .012), (.020, .018), (0, .018)], 0, -.22, .036, axis='z', n=22); [m.box('ss', .012, .03, .010, x, -.19, .04, b=.002) for x in (-.085, .085)]
    m.tube('ss', [(.2, .36, -.01), (.2, .75, -.01), (.2, 1.2, -.01)], .016, smooth=0); m.cyl('ss', .026, .03, .2, .37, -.01, n=16); return m
@model
def liftlever(): m = Model('liftlever', False); m.poly('chrome', [(-.018, 0), (.018, 0), (.011, .19), (-.011, .19)], .014, b=.003); m.lathe('red', [(0, .036), (.018, .031), (.030, .016), (.033, 0), (.030, -.016), (.018, -.031), (0, -.036)], 0, .215, 0, n=22); return m

# ---------- what has to be put right ----------
@model
def fusebox(): # 0.7 x 0.8, its back at z -.06; the fuses go in at z .07
    m = Model('fusebox', False); b = m.box('grey', .72, .82, .15, 0, 0, .01, b=.008); m.cut(b, m.box('grey', .66, .76, .15, 0, 0, .035, b=0)); m.box('black', .60, .70, .02, 0, 0, -.045, b=.004)
    for i in range(6): y = .25 - i * .1; [m.box('enamel', .075, .058, .05, x, y, -.005, b=.008) for x in (-.115, .115)]; [m.box('copper', .03, .03, .028, x, y, .03, b=.003) for x in (-.10, .10)]; [m.tube('rubber', [(x, y, .02), (x * 1.6, y + .01, .02), (x * 1.9, y - .06, .01), (x * 1.95, -.36, 0)], .006, n=6) for x in (-.115, .115)]
    for x in (-.255, .255): m.box('copper', .022, .62, .008, x, -.02, -.02, b=.002)
    m.at(-.36, 0, .085, -118); d = m.box('grey', .70, .80, .016, .35, 0, 0, b=.004); m.box('grey', .66, .02, .02, .35, .385, -.012, b=.002); m.box('grey', .66, .02, .02, .35, -.385, -.012, b=.002); m.box('iron', .03, .10, .02, .665, 0, .016, b=.004); m.box('yellow', .16, .16, .002, .35, .10, .0095, b=0); m.at()
    for y in (-.28, .28): m.cyl('iron', .012, .10, -.362, y, .088, n=12)
    for x in (-.18, 0, .18): m.tube('ss', [(x, .40, 0), (x, 1.0, 0), (x, 1.68, 0)], .020, smooth=0); m.cyl('ss', .031, .035, x, .425, 0, n=6, b=.002)
    m.tube('ss', [(.1, -.41, 0), (.1, -.7, 0), (.1, -1.29, 0)], .020, smooth=0); return m
@model
def valvebody(): # on a riser; the wheel sits at z .09
    m = Model('valvebody', False); m.gore = lambda V: np.exp(-((V[:, 1]) / .2) ** 2) * .25
    m.tube('pipe', [(0, -1.24, -.045), (0, 1.74, -.045)], .052, smooth=0, n=18); [m.cyl('pipe', .090, .024, 0, y, -.045, n=26) for y in (-.17, -.143, .143, .17)]; [m.bolts('iron', [(math.cos(a) * .072, y, -.045 + math.sin(a) * .072) for a in np.arange(8) * math.pi / 4], axis='y', r=.008) for y in (-.186, .157)]
    m.lathe('iron', [(.06, -.13), (.075, -.08), (.082, 0), (.075, .08), (.06, .13)], 0, 0, -.045, n=26); m.cyl('iron', .055, .07, 0, 0, .02, axis='z', n=24); m.cyl('iron', .072, .016, 0, 0, .045, axis='z', n=24); m.cyl('ss', .012, .10, 0, 0, .09, axis='z', n=14); m.cyl('brass', .026, .02, 0, 0, .064, axis='z', n=6, b=.002)
    for y in (-.95, 1.2): m.box('iron', .17, .035, .012, 0, y, -.10, b=.003); m.ring('iron', .055, .008, 0, y, -.045, n=22, m=6)
    m.cyl('brass', .016, .08, .07, .23, -.01, axis='x', n=12); m.cyl('brass', .048, .03, .135, .24, .02, axis='z', n=26); m.cyl('white', .041, .004, .135, .24, .036, axis='z', n=26, b=0); m.box('black', .003, .034, .002, .143, .246, .039, b=0, rz=-50); return m
@model
def valvewheel():
    m = Model('valvewheel', False); m.gore = lambda V: .25 + 0 * V[:, 0]; m.lathe('red', [(.2 + .024 * math.cos(t) * (1 + .0), .024 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)], axis='z', n=40)
    for k in range(5): a = k * 72; m.poly('red', [(.03, -.016), (.105, -.010), (.185, -.013), (.185, .013), (.105, .010), (.03, .016)], .016, 0, 0, -.004, rz=a + 90, b=.004)
    for k in range(20): a = k * math.pi / 10; m.lathe('red', [(0, .030), (.012, .026), (.014, .018), (.008, .012)], math.cos(a) * .2, math.sin(a) * .2, -.004, axis='z', n=8)
    m.lathe('red', [(.0, -.02), (.04, -.02), (.044, .008), (.034, .022), (0, .022)], axis='z', n=24); m.cyl('ss', .017, .014, 0, 0, .028, axis='z', n=6, b=.002); return m
@model
def breakerbox(): # 0.6 x 0.9 x 0.15
    m = Model('breakerbox', False); m.gore = lambda V: np.exp(-((V[:, 0] / .15) ** 2 + ((V[:, 1] + .02) / .2) ** 2)) * .5
    m.box('grey', .62, .92, .15, 0, 0, 0, b=.01); m.box('grey', .56, .86, .014, 0, 0, .077, b=.004); m.box('black', .12, .40, .012, 0, .17, .086, b=.004); [m.box('ss', .014, .44, .016, x, .17, .088, b=.003) for x in (-.072, .072)]; m.lathe('iron', [(.05, 0), (.05, .014), (.03, .024), (0, .024)], 0, 0, .084, axis='z', n=26)
    m.bolts('ss', [(x, y, .085) for x in (-.255, .255) for y in (-.40, .40)], r=.008, h=.005); m.lathe('chrome', [(.042, 0), (.055, 0), (.055, .012), (.046, .02), (.042, .014)], .22, .36, .083, axis='z', n=24); m.box('iron', .03, .09, .022, -.25, -.02, .09, b=.005)
    for i in range(5): m.box('grey', .20, .012, .02, -.14, -.12 - i * .024 + .05, .085, b=.002, rx=35)
    for x in (-.16, .16): m.tube('ss', [(x, .45, -.02), (x, 1.68, -.02)], .026, smooth=0, n=14); m.cyl('ss', .038, .04, x, .48, -.02, n=6, b=.002)
    return m
@model
def breakerlever(): m = Model('breakerlever', False); [m.poly('iron', [(-.022, -.03), (.022, -.03), (.016, .40), (-.016, .40)], .010, 0, 0, z, b=.003) for z in (-.012, .012)]; m.cyl('ss', .02, .05, 0, 0, 0, axis='z', n=18); m.cyl('red', .030, .20, 0, .42, 0, axis='x', n=22, b=.010); m.bolts('ss', [(0, .37, .018)], r=.008); return m
@model
def scale(): # 0.9 square, 0.12 high; the dial's face goes on at y 1.45, z -.36
    m = Model('scale'); m.gore = lambda V: np.exp(-((V[:, 1] - .12) / .04) ** 2) * .65; m.box('iron', .94, .05, .94, 0, .035, 0, b=.008); m.box('ss', .90, .03, .90, 0, .105, 0, b=.008); m.box('iron', .84, .05, .84, 0, .075, 0)
    for i in range(12):
        for k in range(12): m.box('ss', .038, .004, .010, -.385 + i * .07, .121, -.385 + k * .07, b=0, ry=45 if (i + k) % 2 else -45)
    m.lathe('green', [(.10, 0), (.10, .03), (.055, .06), (.045, .12), (.042, 1.1), (.055, 1.14), (.055, 1.18), (0, 1.18)], 0, .10, -.42, n=28); h = m.box('green', .70, .42, .16, 0, 1.45, -.45, b=.05); m.box('chrome', .64, .34, .014, 0, 1.45, -.372, b=.004); m.box('green', .20, .06, .12, 0, 1.22, -.43, b=.012); m.box('brass', .16, .035, .004, 0, 1.225, -.367, b=.001); m.lathe('chrome', [(.02, 0), (.028, .01), (.028, .03), (0, .034)], .36, 1.45, -.45, axis='x', n=18); return m
@model
def keypad(): # 0.16 x 0.24, facing +z
    m = Model('keypad', False); m.gore = lambda V: .55 + 0 * V[:, 0]; m.box('grey', .19, .27, .05, 0, 0, -.01, b=.010); m.box('ss', .165, .245, .008, 0, 0, .016, b=.003); m.box('black', .10, .035, .006, -.02, .092, .02, b=.002)
    for r in range(4):
        for c in range(3): m.box('ss', .032, .030, .014, (c - 1) * .044, .038 - r * .040, .024, b=.004)
    m.bolts('ss', [(x, y, .02) for x in (-.073, .073) for y in (-.113, .113)], r=.005, h=.003); m.tube('ss', [(0, .13, -.01), (0, .5, -.01), (0, 1.60, -.01)], .013, smooth=0); m.cyl('ss', .02, .025, 0, .15, -.01, n=6, b=.002); return m

# ---------- overhead ----------
@model
def rail(): # one metre of the overhead rail, its top at y 0
    m = Model('rail', False); m.box('iron', 1.0, .010, .07, 0, -.005, 0, b=0); m.box('iron', 1.0, .075, .008, 0, -.045, 0, b=0); m.box('iron', 1.0, .012, .055, 0, -.088, 0, b=0); m.box('iron', .06, .012, .16, 0, -.006, 0, b=.002); m.bolts('iron', [(0, -.015, z) for z in (-.055, .055)], axis='y', r=.010); return m
@model
def trolley(): # runs on it: two wheels and a hook. Hangs from y 0
    m = Model('trolley', False); m.gore = lambda V: np.clip(-V[:, 1] / .3, 0, 1) * .5; [m.cyl('ss', .034, .016, x, -.052, z, axis='z', n=22) for x in (-.05, .05) for z in (-.018, .018)]; [m.poly('iron', [(-.08, -.03), (.08, -.03), (.05, -.12), (.02, -.17), (-.02, -.17), (-.05, -.12)], .008, 0, 0, z, b=.002) for z in (-.036, .036)]; m.cyl('ss', .012, .09, 0, -.15, 0, axis='z', n=12); m.tube('ss', [(0, -.15, 0), (0, -.24, 0), (.005, -.30, 0), (.045, -.35, 0), (.05, -.41, 0), (0, -.445, 0), (-.05, -.42, 0), (-.058, -.37, 0)], .0085, n=10); return m
@model
def meathook(): # an S of 14 mm bar, both ends ground to a point. Hangs from y 0
    m = Model('meathook', False); m.gore = lambda V: np.clip(-V[:, 1] / .2, 0, 1) * .75; P = [(.022, -.012, 0), (.012, .010, 0), (-.012, .012, 0), (-.022, -.010, 0), (-.012, -.05, 0), (.0, -.12, 0), (.012, -.17, 0), (.05, -.215, 0), (.052, -.27, 0), (.0, -.305, 0), (-.055, -.28, 0), (-.066, -.225, 0)]; m.tube('ss', P, .0068, n=10); m.lathe('ss', [(.0068, 0), (.0045, .02), (0, .042)], -.066, -.227, 0, n=10, rz=-6); return m
@model
def pipelen(): # 1.2 m of main along x at y 0, a flange in the middle, its bracket to the wall at z -.25
    m = Model('pipelen', False); m.cyl('pipe', .17, 1.2, 0, 0, 0, axis='x', n=30, b=0); [m.cyl('pipe', .235, .030, x, 0, 0, axis='x', n=34) for x in (-.017, .017)]; [m.bolts('iron', [(x, math.cos(a) * .205, math.sin(a) * .205) for a in np.arange(12) * math.pi / 6 + .2], axis='x', r=.012, h=.012) for x in (-.038, .038)]
    m.ring('iron', .182, .012, .40, 0, 0, axis='x', n=30, m=6); m.box('iron', .05, .05, .26, .40, -.20, -.12); m.box('iron', .09, .20, .014, .40, -.20, -.243, b=.003); m.tube('copper', [(-.6, .215, -.14), (.6, .215, -.14)], .012, smooth=0); m.tube('ss', [(-.6, -.26, -.20), (.6, -.26, -.20)], .016, smooth=0); return m
@model
def pipevalve():
    m = Model('pipevalve', False); m.lathe('iron', [(.17, -.2), (.23, -.12), (.25, 0), (.23, .12), (.17, .2)], axis='x', n=30); m.cyl('iron', .10, .22, 0, .26, 0, n=26); m.cyl('iron', .15, .03, 0, .36, 0, n=28); m.cyl('ss', .018, .26, 0, .48, 0, n=14); m.ring('red', .16, .016, 0, .58, 0, n=34); [m.box('red', .31, .014, .022, 0, .58, 0, b=.004, ry=a) for a in (0, 60, 120)]; return m
@model
def ivstand():
    m = Model('ivstand'); [(m.tube('chrome', [(0, .11, 0), (math.sin(a) * .12, .10, math.cos(a) * .12), (math.sin(a) * .27, .075, math.cos(a) * .27)], .011), m.cyl('rubber', .026, .018, math.sin(a) * .27, .027, math.cos(a) * .27, axis='x', n=18, ry=math.degrees(a)), m.cyl('ss', .006, .05, math.sin(a) * .27, .055, math.cos(a) * .27, n=8)) for a in np.arange(5) * 2 * math.pi / 5]
    m.cyl('chrome', .013, 1.1, 0, .64, 0, n=16); m.cyl('chrome', .009, .85, 0, 1.55, 0, n=14); m.cyl('black', .022, .05, 0, 1.18, 0, n=18); m.cyl('black', .010, .035, .03, 1.18, 0, axis='x', n=12)
    for a in range(4): t = a * math.pi / 2; s, c = math.sin(t), math.cos(t); m.tube('chrome', [(0, 1.95, 0), (s * .06, 1.97, c * .06), (s * .13, 1.96, c * .13), (s * .15, 1.98, c * .15), (s * .15, 2.0, c * .15)], .005, n=8)
    return m
@model
def bag_drip(): m = Model('bag_drip', False); m.lathe('glass', [(0, 0), (.02, .004), (.05, .03), (.058, .10), (.055, .19), (.03, .225), (.012, .235), (0, .235)], n=20); m.lathe('water', [(0, .004), (.018, .008), (.046, .032), (.053, .09), (.0, .09)], n=20); m.cyl('white', .010, .03, 0, -.012, 0, n=12); m.tube('glass', [(0, -.02, 0), (.02, -.3, .03), (.10, -.7, .10), (.06, -1.0, .2), (.12, -1.25, .3)], .004, n=6); return m
@model
def toolchest():
    m = Model('toolchest'); m.box('red', .72, .74, .46, 0, .49, 0, b=.012); m.box('black', .70, .04, .44, 0, .10, 0); [(m.cyl('rubber', .045, .03, x, .045, z, axis='x', n=22), m.box('ss', .05, .02, .06, x, .085, z)) for x in (-.3, .3) for z in (-.17, .17)]
    for i, h in enumerate((.10, .10, .13, .16, .18)): y = .84 - sum((.10, .10, .13, .16, .18)[:i]) - h / 2 - .01; m.box('red', .66, h - .012, .02, 0, y, .238, b=.005); m.box('chrome', .56, .016, .018, 0, y + h * .28, .252, b=.004)
    m.box('red', .72, .26, .40, 0, 1.0, -.02, b=.012); m.box('red', .72, .03, .40, 0, 1.14, -.02, b=.01); m.box('chrome', .06, .05, .02, 0, 1.09, .19, b=.004); m.tube('chrome', [(-.12, 1.16, -.02), (-.11, 1.20, -.02), (.11, 1.20, -.02), (.12, 1.16, -.02)], .008); m.tube('chrome', [(.36, .62, -.1), (.42, .64, -.1), (.42, .64, .1), (.36, .62, .1)], .010); return m

# ---------- what a plant collects: wall and corner fittings, all of them within 0.32 m of the wall (nothing to walk into) ----------
@model
def extinguisher():
    m = Model('extinguisher', False); m.lathe('red', [(0, 0), (.055, 0), (.066, .012), (.068, .05), (.068, .40), (.060, .44), (.035, .475), (.022, .485), (.022, .50), (0, .50)], 0, .78, .10, n=28); m.lathe('brass', [(.018, 0), (.020, .02), (.014, .05), (0, .05)], 0, 1.27, .10, n=16)
    m.poly('black', [(-.02, 0), (.09, .015), (.09, .028), (-.02, .018)], .022, 0, 1.31, .10, b=.004); m.poly('black', [(-.02, 0), (.08, -.005), (.08, .008), (-.02, .014)], .022, 0, 1.29, .10, b=.004); m.tube('rubber', [(-.02, 1.30, .10), (-.09, 1.28, .11), (-.10, 1.12, .12), (-.085, .95, .125)], .009); m.lathe('black', [(.010, .1), (.020, 0), (.024, 0), (.013, .1)], -.085, .85, .125, n=14)
    m.box('iron', .05, .5, .012, 0, 1.02, .012); [m.ring('iron', .071, .005, 0, y, .10, n=24, m=6) for y in (.88, 1.12)]; m.box('white', .085, .16, .002, 0, 1.0, .1685, b=0); m.box('red', .20, .28, .006, 0, 1.72, .006, b=.002); m.box('white', .16, .16, .002, 0, 1.75, .0105, b=0); return m
@model
def radiator():
    m = Model('radiator', False); n = 11
    for i in range(n):
        x = (i - (n - 1) / 2) * .062
        for z in (.075, .135, .195): m.tube('cream', [(x, .16, z), (x, .40, z), (x, .72, z)], .017, smooth=0, n=10)
        for y in (.14, .74): m.lathe('cream', [(0, -.03), (.034, -.026), (.038, 0), (.034, .026), (0, .03)], x, y, .135, axis='x', n=14) if False else m.box('cream', .058, .07, .19, x, y, .135, b=.026)
    for x in (-.31, .31): m.box('cream', .05, .11, .07, x, .055, .135, b=.012)
    for y, z in ((.14, .135), (.74, .135)): m.cyl('brass', .018, .05, .37, y, z, axis='x', n=14)
    m.tube('copper', [(.40, .14, .135), (.43, .14, .13), (.44, .10, .10), (.44, .01, .08)], .011); m.tube('copper', [(.40, .74, .135), (.45, .74, .12), (.47, .60, .06), (.47, .02, .05)], .011); m.cyl('black', .022, .04, .43, .19, .13, n=18); return m
@model
def conduit(): # up the wall from a switch box, across the ceiling corner
    m = Model('conduit', False); m.box('ss', .13, .19, .07, 0, 1.35, .036, b=.008); m.box('ss', .115, .175, .008, 0, 1.35, .074, b=.003); m.box('black', .03, .055, .022, 0, 1.36, .086, b=.005); [m.cyl('ss', .005, .004, x, y, .079, axis='z', n=8, b=0) for x in (-.045, .045) for y in (1.275, 1.425)]
    m.tube('ss', [(0, 1.44, .03), (0, 2.0, .03), (0, 2.90, .03)], .0125, smooth=0, n=12); m.cyl('ss', .019, .025, 0, 1.455, .03, n=6, b=.001); [(m.box('ss', .055, .018, .004, 0, y, .004, b=.001), m.ring('ss', .0145, .003, 0, y, .03, n=16, m=5)) for y in (1.9, 2.6)]; m.box('ss', .11, .11, .055, 0, 2.42, .03, b=.006); m.tube('ss', [(.055, 2.42, .03), (.4, 2.42, .03), (.92, 2.42, .03)], .0125, smooth=0, n=12); return m
@model
def wallfan(): # extract fan let into the wall
    m = Model('wallfan', False); f = m.box('galv', .62, .62, .10, 0, 2.12, .05, b=.008); m.cut(f, m.cyl('galv', .255, .3, 0, 2.12, .05, axis='z', n=36, b=0)); m.lathe('galv', [(.255, 0), (.28, 0), (.27, .03), (.255, .03)], 0, 2.12, .10, axis='z', n=36); m.cyl('black', .26, .004, 0, 2.12, .008, axis='z', n=30, b=0); m.cyl('iron', .065, .09, 0, 2.12, .055, axis='z', n=22)
    for i in range(4): m.box('iron', .19, .12, .006, *(0, 2.12, .05), b=.002, rz=i * 90 + 20, rx=0) if False else m.poly('iron', [(.05, -.03), (.235, -.075), (.24, .05), (.05, .03)], .006, 0, 2.12, .055 + i * .002, b=.001, rz=i * 90 + 20)
    for r in (.08, .14, .20, .25): m.ring('ss', r, .0028, 0, 2.12, .125, axis='z', n=32, m=5)
    for a in range(6): t = a * math.pi / 3; m.tube('ss', [(0, 2.12, .125), (math.cos(t) * .27, 2.12 + math.sin(t) * .27, .122)], .0035, smooth=0, n=5)
    m.bolts('ss', [(x, 2.12 + y, .102) for x in (-.28, .28) for y in (-.28, .28)], r=.008); return m
@model
def cratestack(): # the plant's own crates, nested four high
    m = Model('cratestack'); m.gore = lambda V: .30 + .25 * np.sin(V[:, 1] * 9) ** 2
    for k in range(4):
        y = .15 * k; q = (0, 1.5, -2, 3)[k]; m.at((0, .01, -.008, .015)[k], y, .17, q); c = m.box('blue' if k != 2 else 'red', .56, .20, .32, 0, .10, 0, b=.012); m.cut(c, m.box('blue', .52, .20, .28, 0, .115, 0, b=0), *[m.box('blue', .032, .055, .5, x, .10, 0, b=0) for x in np.arange(-.20, .21, .08)], *[m.box('blue', .9, .04, .10, 0, .155, 0, b=0)]); [m.box('blue' if k != 2 else 'red', .585, .018, .012, 0, .19, s * .163, b=.004) for s in (-1, 1)]; [m.box('blue' if k != 2 else 'red', .012, .018, .33, s * .287, .19, 0, b=.004) for s in (-1, 1)]
    m.at(); return m
@model
def mopbucket():
    m = Model('mopbucket'); m.M = m.M; m.lathe('yellow', [(0, .07), (.115, .07), (.125, .08), (.155, .34), (.168, .35), (.168, .36), (.150, .36), (.115, .095), (0, .095)], 0, 0, .18, n=28, b=0); m.cyl('water', .135, .006, 0, .24, .18, n=26, b=0); [(m.cyl('rubber', .026, .02, x, .027, z, axis='x', n=16), m.cyl('iron', .008, .04, x, .06, z, n=8)) for x in (-.09, .09) for z in (.09, .27)]
    m.box('ss', .20, .012, .13, 0, .385, .18, b=.003); [m.box('ss', .20, .09, .006, 0, .345, .18 + s * .06, b=.002, rx=s * -18) for s in (-1, 1)]; m.tube('ss', [(-.165, .35, .18), (-.13, .50, .20), (0, .56, .22), (.13, .50, .20), (.165, .35, .18)], .005, n=6)
    m.tube('wood', [(.20, .10, .24), (.13, .95, .12), (.075, 1.62, .03)], .013, smooth=0, n=10); [m.tube('white', [(.20 + math.cos(a) * .012, .13, .24 + math.sin(a) * .012), (.20 + math.cos(a) * .05, .07, .24 + math.sin(a) * .04), (.20 + math.cos(a) * (.07 + .02 * (i % 3)), .012, .24 + math.sin(a) * .055)], .0065, n=5, smooth=3) for i, a in enumerate(np.arange(22) * .2856)]; return m
@model
def knifeboard(): # knives, a saw, a steel, on their hooks. One is missing
    m = Model('knifeboard', False); m.gore = lambda V: .12 + .5 * (V[:, 1] < 1.45); m.box('wood', .95, .58, .024, 0, 1.55, .013, b=.004); m.box('ss', .88, .03, .012, 0, 1.74, .031, b=.003); m.bolts('ss', [(x, y, .026) for x in (-.44, .44) for y in (1.30, 1.80)], r=.007)
    def knife(x, L, w, curve=.0): m.poly('ss', [(-w / 2, 0), (w / 2, 0), (w / 2 - curve, -L * .7), (-w / 2 + w * .25, -L), (-w / 2, -L * .8)], .003, x, 1.63, .042, b=.001); m.poly('black', [(-.012, 0), (.014, 0), (.016, .05), (.011, .11), (-.013, .115), (-.011, .05)], .020, x, 1.63, .042, b=.005); [m.cyl('brass', .003, .022, x, 1.655 + k * .035, .042, axis='z', n=8, b=0) for k in range(2)]
    knife(-.38, .19, .045); knife(-.27, .27, .035, .008); knife(-.06, .16, .028, .006)
    m.poly('ss', [(-.055, 0), (.055, 0), (.055, -.20), (-.055, -.21)], .005, .07, 1.62, .042, b=.0015); m.poly('black', [(-.013, 0), (.013, 0), (.015, .11), (-.015, .11)], .022, .07, 1.62, .042, b=.005)
    m.cyl('ss', .0055, .28, .18, 1.52, .042, n=10); m.cyl('black', .013, .11, .18, 1.71, .042, n=14, b=.004); m.cyl('ss', .024, .006, .18, 1.655, .042, n=16)
    m.tube('ss', [(.27, 1.70, .042), (.29, 1.76, .042), (.42, 1.76, .042), (.44, 1.70, .042), (.44, 1.36, .042)], .006, n=8, smooth=3); m.box('ss', .003, .36, .016, .272, 1.53, .042, b=0); m.box('ss', .17, .012, .014, .355, 1.35, .042, b=.002); m.poly('wood', [(-.02, 0), (.02, 0), (.026, .05), (.018, .11), (-.02, .11), (-.012, .05)], .024, .275, 1.70, .042, b=.006); return m
@model
def wallshelf():
    m = Model('wallshelf', False); m.box('galv', .92, .016, .24, 0, 1.52, .13, b=.004); m.box('galv', .92, .05, .008, 0, 1.545, .012, b=.002); [m.poly('iron', [(0, 0), (.20, 0), (.20, -.012), (.02, -.17), (0, -.17)], .012, x, 1.51, .012, ry=-90) for x in (-.34, .34)]
    P = [(-.36, .055, .15, 'cream'), (-.23, .055, .15, 'red'), (-.09, .075, .19, 'galv'), (.09, .04, .22, 'white'), (.19, .04, .22, 'white'), (.33, .07, .12, 'blue')]
    for x, r, h, f in P: m.lathe(f, [(0, 0), (r, 0), (r, .004), (r - .002, .010), (r - .002, h - .010), (r, h - .004), (r, h), (r - .006, h), (r - .006, h - .006), (0, h - .006)] if f != 'white' else [(0, 0), (r, .004), (r, h * .7), (r * .45, h * .86), (r * .38, h * .88), (r * .38, h), (0, h)], x, 1.528, .13 + (r - .055) * .3, n=22)
    m.tube('rubber', [(.46, 1.50, .2), (.48, 1.2, .16), (.44, .95, .17), (.47, .85, .14)], .008, n=6); return m
@model
def duct(): # 1.2 m of square duct along x, its middle at y 0
    m = Model('duct', False); m.box('galv', 1.2, .34, .40, 0, 0, 0, b=.004); [m.box('galv', .03, .39, .45, s * .585, 0, 0, b=.003) for s in (-1, 1)]; [m.box('galv', .012, .345, .405, x, 0, 0, b=.001) for x in (-.3, 0, .3)]; m.bolts('iron', [(s * .567, y, z) for s in (-1, 1) for y in (-.18, .18) for z in (-.21, .21)], axis='x', r=.007); [m.tube('ss', [(0, .17, z), (0, .52, z)], .005, smooth=0, n=6) for z in (-.23, .23)]; m.box('ss', .04, .012, .50, 0, -.178, 0, b=.002); [m.tube('ss', [(0, -.178, z), (0, .2, z)], .005, smooth=0, n=6) for z in (-.23, .23)]; return m
@model
def ductgrille(): m = Model('ductgrille', False); f = m.box('galv', .44, .04, .34, 0, -.185, 0, b=.004); m.cut(f, m.box('galv', .37, .2, .27, 0, -.185, 0, b=0)); m.box('black', .37, .004, .27, 0, -.172, 0, b=0); [m.box('galv', .37, .004, .030, 0, -.19, z, b=.001, rx=35) for z in np.arange(-.115, .13, .0385)]; return m
@model
def floordrain(): m = Model('floordrain', False); f = m.box('ss', .42, .014, .42, 0, .005, 0, b=.003); m.gore = lambda V: .55 + 0 * V[:, 0]; m.cut(f, *[m.box('ss', .34, .1, .014, 0, .005, z, b=0) for z in np.arange(-.15, .16, .03)]); m.box('black', .36, .002, .36, 0, .0005, 0, b=0); return m
@model
def noticeframe(): m = Model('noticeframe', False); f = m.box('iron', .62, .82, .022, 0, 1.6, .012, b=.004); m.cut(f, m.box('iron', .56, .76, .1, 0, 1.6, .012, b=0)); m.bolts('ss', [(x, y, .024) for x in (-.295, .295) for y in (1.22, 1.98)], r=.005, h=.003); return m
@model
def stunbox(): # the knocking pen: 1.0 wide, 2.0 long, heavy plate, a guillotine door, the side that drops
    m = Model('stunbox'); m.gore = lambda V: np.exp(-((V[:, 2] - .8) / .4) ** 2) * .45 + np.exp(-((V[:, 1] - .3) / .4) ** 2) * .2
    for s in (-1, 1):
        m.box('grey', .05, 1.42, 1.96, s * .46, .85, 0, b=.008); [m.box('grey', .06, 1.42, .07, s * .505, .85, z, b=.006) for z in (-.9, -.3, .3, .9)]; [m.box('grey', .05, .07, 1.96, s * .505, y, 0, b=.006) for y in (.2, .85, 1.5)]; m.bolts('iron', [(s * .54, y, z) for y in (.2, .85, 1.5) for z in (-.9, -.3, .3, .9)], axis='x', r=.014)
        for z in (-1.02, 1.02): m.box('yellow', .10, 2.42, .10, s * .47, 1.21, z, b=.006); m.box('iron', .20, .016, .20, s * .47, .008, z)
        m.tube('pipe', [(s * .46, 1.62, -.95), (s * .46, 1.62, .95)], .024, smooth=0, n=12)
    for z in (-1.02, 1.02): m.box('yellow', 1.04, .10, .10, 0, 2.38, z, b=.006); m.lathe('iron', [(.03, -.02), (.09, -.02), (.075, -.008), (.075, .008), (.09, .02), (.03, .02)], 0, 2.27, z, axis='x', n=26); m.tube('ss', [(0, 2.35, z - .0), (0, 1.8, z)], .006, smooth=0, n=6)
    m.box('iron', .86, 1.3, .035, 0, 1.12, -1.02, b=.006); [m.box('iron', .86, .06, .05, 0, y, -1.02) for y in (.55, 1.1, 1.7)]; m.box('iron', .90, .04, 1.96, 0, .10, 0, b=.004); [m.box('iron', .90, .012, .03, 0, .125, z, b=.002) for z in np.arange(-.9, .91, .15)]
    y = m.poly('iron', [(-.44, 0), (.44, 0), (.44, .75), (.15, .75), (.13, .30), (-.13, .30), (-.15, .75), (-.44, .75)], .04, 0, .72, 1.02, b=.006); m.tube('rubber', [(.47, 2.3, 1.08), (.60, 1.9, 1.10), (.56, 1.4, 1.12), (.62, 1.0, 1.1)], .012); m.box('ss', .09, .15, .07, .62, .95, 1.1, b=.01); return m
@model
def trolleycart(): # a meat dolly: stainless tub on four castors
    m = Model('trolleycart'); m.gore = lambda V: np.exp(-((V[:, 1] - .82) / .2) ** 2) * .6; t = m.box('ss', .82, .52, .62, 0, .58, 0, b=.05, taper=(1.1, 1.1)); m.cut(t, m.box('ss', .76, .52, .56, 0, .62, 0, b=0, taper=(1.12, 1.12))); m.box('ss', .70, .05, .50, 0, .30, 0)
    m.tube('ss', [(-.45, .84, -.34), (.45, .84, -.34), (.45, .84, .34), (-.45, .84, .34), (-.45, .84, -.34)], .014, smooth=0, n=10); m.tube('ss', [(.45, .84, -.22), (.56, .95, -.20), (.58, .98, 0), (.56, .95, .20), (.45, .84, .22)], .013)
    for x in (-.28, .28):
        for z in (-.19, .19): m.box('ss', .06, .012, .06, x, .268, z); [m.box('ss', .055, .17, .005, x, .185, z + d, b=.002) for d in (-.024, .024)]; m.cyl('rubber', .078, .034, x, .078, z, axis='z', n=26, b=.009); m.cyl('ss', .034, .04, x, .078, z, axis='z', n=18)
    return m

if __name__ == '__main__':
    want = sys.argv[2:] or list(ALL); ms = []
    for n in want: q = ALL[n](); q.again = ALL[n]; ms.append(q)
    write(sys.argv[1], ms)
