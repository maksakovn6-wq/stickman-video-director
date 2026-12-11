"""Shot list for «Он обманул Аль Капоне, просто вернув ему деньги!» (TZ section 6). Durations are filled from the voice
anchors by build.py; here every shot only declares its picture, camera, atmosphere and micro-motion.
Coordinates are original-image pixels (941 x 1670)."""

SMOKE_DESK = dict(type='smoke', at=(565, 600), strength=.42, lean=.05, height=520, width=.12, seed=3)


def shots():
    S = []
    add = lambda **k: S.append(k)
    # 1 — hook: Capone point-blank, cigar smoke across the face
    add(id='s1', scene=1, img='1000027863', cam=[(0, 470, 820, 1.08), (1, 470, 870, 1.16)], par=[(0, 0, -10), (1, 0, 18)], dolly=[(0, 0), (1, .03)],
        focus=[(0, .8), (1, .8)], breath=dict(anchor=(470, 1650), amp=.0045, frm=.5), heads=[dict(pivot=(560, 760), r=330, deg=.5, seed=2)],
        fx=[dict(type='smoke', at=(200, 1112), strength=.55, lean=-.45, height=900, width=.16, seed=1), dict(type='ember', at=(200, 1112)),
            dict(type='flicker', amt=.05), dict(type='haze', amt=.05)], punch=[.0])
    # 2 — Chicago night street: crane down from the marquee to the wet cobbles
    add(id='s2', scene=2, img='1000027864', cam=[(0, 600, 640, 1.2), (1, 560, 1130, 1.12)], par=[(0, 0, -25), (1, 0, 25)], focus=[(0, .55), (1, .7)], dof=.5,
        ripple=dict(y=1000, amp=3), fx=[dict(type='rain'), dict(type='smoke', at=(590, 1280), strength=.45, lean=.08, height=520, width=.14, seed=7, color=(.9, .86, .8)),
                                          dict(type='flicker', amt=.09, seed=8), dict(type='haze', amt=.1)], whip_out=.22)
    # 3 — Lustig in the hotel corridor (tracking dolly behind him), then his face on the name
    add(id='s3a', scene=3, img='1000027865', cam=[(0, 470, 900, 1.05), (1, 480, 860, 1.18)], par=[(0, -18, 0), (1, 18, 0)], dolly=[(0, 0), (1, .05)], focus=[(0, .75), (1, .75)],
        breath=dict(anchor=(400, 1650), amp=.003, frm=.55), fx=[dict(type='flicker', amt=.06), dict(type='haze', amt=.07),
        dict(type='dust', poly=[(500, 0), (941, 0), (941, 700), (560, 900)], n=110, amt=.5)], whip_in=.18)
    add(id='s3b', scene=3, img='1000027860', cam=[(0, 400, 640, 1.12), (1, 395, 560, 1.22)], par=[(0, 10, 0), (1, -10, 0)], focus=[(0, .7), (1, .7)],
        breath=dict(anchor=(460, 1650), amp=.004, frm=.45), heads=[dict(pivot=(380, 330), r=260, deg=.6, seed=4)],
        fx=[dict(type='flicker', amt=.05), dict(type='haze', amt=.06), dict(type='dust', poly=[(560, 0), (941, 0), (941, 600), (600, 700)], n=80, amt=.45)], title='lustig')
    # 4 — the meeting: wide dolly to the desk, crop on Lustig, cash plan
    add(id='s4a', scene=4, img='1000027866', cam=[(0, 470, 920, 1.0), (1, 480, 860, 1.12)], par=[(0, 0, 0), (1, 0, 12)], dolly=[(0, 0), (1, .04)], focus=[(0, .7), (1, .7)],
        moves=[dict(center=(420, 400), r=80, delta=(-6, 0), t0=.3, t1=2.6)], fx=[SMOKE_DESK, dict(type='flicker', amt=.06), dict(type='haze', amt=.1)])
    add(id='s4b', scene=4, img='1000027866', cam=[(0, 230, 800, 1.8), (1, 250, 780, 1.9)], par=[(0, -22, 0), (1, 22, 0)], focus=[(0, .75), (1, .75)],
        breath=dict(anchor=(200, 1500), amp=.004, frm=.55), heads=[dict(pivot=(150, 640), r=150, deg=.6, seed=6)], fx=[dict(type='flicker', amt=.05), dict(type='haze', amt=.08)])
    add(id='s4c', scene=4, img='1000027862', cam=[(0, 470, 1050, 1.04), (1, 400, 1200, 1.2)], par=[(0, 0, 0), (1, -12, 10)], dolly=[(0, 0), (1, .03)], focus=[(0, .85), (1, .85)],
        breath=dict(anchor=(600, 1600), amp=.004, frm=.5), fx=[dict(type='flicker', amt=.05), dict(type='haze', amt=.07)])
    # 5 — Capone does not trust him (squint, crawling shadow); insert: cigar hand by the ashtray
    add(id='s5a', scene=5, img='1000027867', cam=[(0, 500, 660, 1.1), (1, 520, 620, 1.2)], dolly=[(0, 0), (1, .03)], focus=[(0, .75), (1, .75)],
        breath=dict(anchor=(520, 1600), amp=.004, frm=.45), heads=[dict(pivot=(540, 640), r=300, deg=.5, seed=8)],
        fx=[dict(type='shadow', angle=20, speed=.25, amt=.32), dict(type='flicker', amt=.05), dict(type='haze', amt=.06)])
    add(id='s5b', scene=5, img='1000027863', cam=[(0, 250, 1140, 2.2), (1, 245, 1120, 2.35)], focus=[(0, .9), (1, .9)], dof=.6,
        fx=[dict(type='smoke', at=(200, 1112), strength=.6, lean=-.3, height=600, width=.2, seed=2), dict(type='ember', at=(200, 1112)), dict(type='flicker', amt=.05)])
    # 6 — macro: the cash, rack focus hand -> money; the stacks slide in
    add(id='s6', scene=6, img='1000027868', cam=[(0, 470, 860, 1.06), (1, 500, 980, 1.18)], par=[(0, 0, -8), (1, 0, 10)], focus=[(0, .55), (.6, .82), (1, .82)], dof=1.2,
        moves=[dict(center=(520, 1060), r=230, delta=(-34, 26), t0=0, t1=.9)], fx=[dict(type='flicker', amt=.06), dict(type='haze', amt=.05),
        dict(type='dust', poly=[(600, 0), (941, 0), (941, 700), (500, 900)], n=90, amt=.4)], punch=[.0])
    # 7 — the safe deposit drawer (cold vault): slow orbit, travelling metal highlights
    add(id='s7', scene=7, img='1000027869', cam=[(0, 520, 900, 1.05), (1, 540, 960, 1.15)], par=[(0, -30, 0), (1, 30, 0)], roll=[(0, -.6), (1, .6)], focus=[(0, .75), (1, .75)],
        breath=dict(anchor=(520, 1600), amp=.003, frm=.5), moves=[dict(center=(545, 1160), r=120, delta=(4, -22), t0=.2, t1=1.6)],
        fx=[dict(type='sheen', amt=.2), dict(type='flicker', amt=.05), dict(type='haze', amt=.05, color=(.6, .68, .8))], cold=.6)
    # 8 — two months: calendar pages fly off, clock hands run, light slides from day to night
    add(id='s8', scene=8, img='1000027870', cam=[(0, 560, 760, 1.12), (1, 600, 720, 1.2)], par=[(0, -10, 0), (1, 10, 0)], focus=[(0, .7), (1, .7)], dof=.5,
        fx=[dict(type='clock', c=(740, 257), r_h=78, r_m=118, turns=6), dict(type='pages', box=(480, 560, 890, 1060), n=6),
            dict(type='dust', poly=[(0, 250), (260, 120), (720, 900), (380, 1120)], n=160, amt=.6), dict(type='daynight'), dict(type='haze', amt=.06)])
    # 9 — the return: low push-in + tension crops (cuts accelerate)
    add(id='s9a', scene=9, img='1000027871', cam=[(0, 470, 1000, 1.03), (1, 470, 940, 1.14)], par=[(0, 0, 10), (1, 0, -10)], dolly=[(0, 0), (1, .04)], focus=[(0, .55), (1, .55)],
        breath=dict(anchor=(450, 1500), amp=.003, frm=.4), fx=[dict(type='smoke', at=(700, 760), strength=.25, lean=0, height=400, width=.2, seed=9, rise=4.),
        dict(type='flicker', amt=.1), dict(type='haze', amt=.1)])
    add(id='s9b', scene=9, img='1000027859', cam=[(0, 500, 520, 1.65), (1, 500, 500, 1.75)], focus=[(0, .8), (1, .8)],
        breath=dict(anchor=(500, 1300), amp=.0025, frm=.5, period=5.5), heads=[dict(pivot=(500, 520), r=280, deg=.35, seed=11)], fx=[dict(type='flicker', amt=.1), dict(type='haze', amt=.05)])
    add(id='s9c', scene=9, img='1000027871', cam=[(0, 470, 1195, 2.4), (1, 470, 1190, 2.55)], focus=[(0, .7), (1, .7)], dof=.6, fx=[dict(type='flicker', amt=.1)])
    add(id='s9d', scene=9, img='1000027860', cam=[(0, 385, 245, 3.0), (1, 385, 245, 3.15)], focus=[(0, .8), (1, .8)], dof=.3, fx=[dict(type='flicker', amt=.08)])
    add(id='s9e', scene=9, img='1000027871', cam=[(0, 150, 430, 3.0), (1, 155, 425, 3.12)], focus=[(0, .45), (1, .45)], dof=.5, fx=[dict(type='flicker', amt=.12), dict(type='haze', amt=.08)])
    add(id='s9f', scene=9, img='1000027871', cam=[(0, 430, 620, 1.45), (1, 425, 560, 1.65)], focus=[(0, .55), (1, .55)],
        heads=[dict(pivot=(420, 330), r=120, deg=.5, seed=12)], fx=[dict(type='flicker', amt=.12), dict(type='haze', amt=.1)], slowmo=.7, label='reconstruction')
    add(id='s9g', scene=9, img='1000027871', cam=[(0, 470, 1080, 1.6), (1, 470, 1150, 1.85)], focus=[(0, .6), (1, .6)], dof=.6,
        moves=[dict(center=(470, 1190), r=120, delta=(0, -12), t0=0, t1=.8)], fx=[dict(type='flicker', amt=.1), dict(type='haze', amt=.08)], slowmo=.8)
    add(id='s9h', scene=9, img='1000027859', cam=[(0, 480, 640, 1.3), (1, 490, 600, 1.42)], focus=[(0, .8), (1, .8)],
        breath=dict(anchor=(500, 1400), amp=.0025, frm=.5, period=5.5), heads=[dict(pivot=(500, 520), r=280, deg=.4, seed=16)], fx=[dict(type='flicker', amt=.1), dict(type='haze', amt=.05)])
    # 10 — Capone is impressed: counts out 5 000; tilt up from the hands to his face, a nod
    add(id='s10', scene=10, img='1000027872', cam=[(0, 470, 1080, 1.25), (.45, 470, 1000, 1.25), (1, 600, 560, 1.25)], focus=[(0, .8), (.5, .8), (1, .6)],
        moves=[dict(center=(420, 1040), r=110, delta=(-10, 5), t0=k * .45, t1=k * .45 + .3) for k in range(5)],
        heads=[dict(pivot=(680, 420), r=220, deg=.4, seed=13, nod=1.2, nod_t=3.2)], breath=dict(anchor=(650, 1500), amp=.004, frm=.45),
        fx=[dict(type='flicker', amt=.06), dict(type='haze', amt=.07)])
    # 11 — the twist: Lustig's half-smile, safe flashback, punch-in, cash into the pocket
    add(id='s11a', scene=11, img='1000027873', cam=[(0, 470, 720, 1.05), (1, 440, 500, 1.55)], dolly=[(0, 0), (1, .05)], focus=[(0, .85), (1, .85)],
        breath=dict(anchor=(470, 1600), amp=.004, frm=.5), heads=[dict(pivot=(420, 520), r=320, deg=.5, seed=14)], fx=[dict(type='rim'), dict(type='flicker', amt=.04)], flash_in=True)
    add(id='s11b', scene=11, img='1000027869', cam=[(0, 540, 1120, 1.35), (1, 540, 1110, 1.45)], focus=[(0, .7), (1, .7)], fx=[dict(type='sheen', amt=.15)], cold=1.)
    add(id='s11e', scene=11, img='1000027860', cam=[(0, 400, 700, 1.05), (1, 390, 470, 1.32)], par=[(0, -12, 0), (1, 12, 0)], dolly=[(0, 0), (1, .04)], focus=[(0, .7), (1, .7)],
        breath=dict(anchor=(460, 1650), amp=.004, frm=.45), heads=[dict(pivot=(380, 330), r=260, deg=.5, seed=17)], fx=[dict(type='rim'), dict(type='flicker', amt=.05), dict(type='haze', amt=.06)])
    add(id='s11c', scene=11, img='1000027873', cam=[(0, 425, 470, 1.8), (.7, 425, 470, 1.9), (1, 425, 470, 2.5)], focus=[(0, .85), (1, .85)], heads=[dict(pivot=(420, 470), r=260, deg=.4, seed=15)], fx=[dict(type='rim')])
    add(id='s11d', scene=11, img='1000027873', cam=[(0, 690, 1060, 2.0), (1, 690, 1050, 2.15)], focus=[(0, .85), (1, .85)], dof=.4, fx=[dict(type='flicker', amt=.04)], fade_out=10 / 30)
    return S
