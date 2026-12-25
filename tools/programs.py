# Blurtz's programs. Read by tools/bank.py: prog(name, id=value, ...). Anything not named stays at panel.py's default.
DRY = dict(dmix=0, rmix=0)
GRID16 = dict(clocka="1/16", clockb="1/8", clockh="1/8")

# ---- the box as it is: nothing on the grid, no scale ----
prog("First Words", reso=78, dmix=14, rmix=20)
prog("Pond Talk", ratea=1.3, rateb=2.9, runga=58, rungb=52, holda=30, peak1=210, peak2=640, rung1=55, rung2=62, spread=40, reso=82,
     smooth=35, grit=35, width=55, dmix=18, dtime="1/8 D", rmix=30, rsize=60)
prog("Bubble Lab", ratea=6.5, rateb=11, runga=62, rungb=-40, holda=-25, peak1=260, peak2=520, rung1=48, rung2=48, spread=55, reso=74,
     smooth=60, grit=60, edge=60, width=50, rmix=16, dmix=8)
prog("Tin Aviary", ratea=9, rateb=14, runga=50, rungb=62, crossa=45, crossb=30, peak1=1500, peak2=2700, rung1=42, rung2=50, spread=30,
     reso=84, smooth=12, width=70, rmix=32, rsize=70, dmix=22, low=-3)
prog("Sputter Kettle", ratea=24, rateb=31, runga=78, rungb=-70, holda=40, peak1=420, peak2=1300, rung1=60, rung2=66, spread=45, reso=66,
     grit=45, bite=45, width=45, rmix=12, dmix=10)
prog("Slow Argument", ratea=0.35, rateb=0.9, runga=66, rungb=60, holda=35, peak1=150, peak2=720, rung1=70, rung2=58, spread=50, reso=92,
     dmix=30, dtime="1/4 D", dfb=55, rmix=45, rsize=80, release=2500, width=48)
prog("Rubber Radio", ratea=95, rateb=4.2, runga=55, rungb=50, holda=30, peak1=380, peak2=1500, rung1=50, rung2=55, spread=35, reso=58,
     bite=35, width=35, rmix=10, dmix=10)
prog("Gravel Choir", ratea=70, rateb=108, runga=40, rungb=36, holda=25, peak1=500, peak2=1400, rung1=40, rung2=38, spread=30, reso=70,
     swarm="Three", differ=45, width=80, rmix=34, rsize=75, attack=120, release=1200, dmix=8)
prog("Insect Senate", ratea=33, rateb=2.1, runga=30, rungb=74, holda=60, peak1=2400, peak2=4200, rung1=30, rung2=36, spread=26, reso=88,
     edge=70, swarm="Three", differ=60, width=90, rmix=28, dmix=16, low=-6)
prog("Broken Modem", ratea=310, rateb=17, runga=70, rungb=66, holda=48, crossa=30, peak1=900, peak2=2300, rung1=64, rung2=58, spread=40,
     reso=48, bite=50, width=40, rmix=6, dmix=6, high=-2)
# ---- in tune: rates and peaks drawn to a scale, still running wild ----
prog("Glass Marbles", ratea=2.4, rateb=5.3, runga=46, rungb=50, peak1=523, peak2=1047, rung1=55, rung2=60, spread=40, reso=90,
     scale="Maj Pent", root="C", scaleto="Peaks", drift=0, grit=0, dmix=26, dtime="1/8 D", dfb=48, rmix=36, rsize=70, width=80, release=1500)
prog("Night Gamelan", ratea=1.1, rateb=2.6, runga=50, rungb=44, holda=30, peak1=196, peak2=392, rung1=62, rung2=56, spread=45, reso=94,
     scale="Phrygian", root="D", scaleto="Peaks", drift=6, grit=22, dmix=16, rmix=42, rsize=78, width=70, release=3000)
prog("Pentatonic Leak", ratea=3.8, rateb=1.7, runga=60, rungb=36, holda=0, peak1=330, peak2=880, rung1=64, rung2=44, spread=52, reso=86,
     scale="Min Pent", root="A", scaleto="Peaks", drift=0, grit=10, smooth=18, dmix=32, dtime="1/8 T", dfb=52, rmix=26, width=65)
prog("Talking Organ", ratea=131, rateb=196, runga=38, rungb=30, holda=22, peak1=520, peak2=1250, rung1=44, rung2=44, spread=30, reso=52,
     clocka="1/4", clockb="1/2", clockh="1/8", scale="Dorian", root="C", drift=4, width=40, chorus=35, rmix=28, attack=20, release=500)
prog("Choir Of One", ratea=110, rateb=0.6, runga=0, rungb=60, holda=36, peak1=600, peak2=1100, rung1=36, rung2=36, spread=34, reso=68,
     smooth=90, scale="Minor", root="A", mix=70, src2="Wave A", swarm="Three", differ=20, width=80, attack=300, release=1800, rmix=45, rsize=80, chorus=30)
# ---- on the beat: the registers step with the MPC ----
prog("Loop The Frog", **GRID16, ratea=55, rateb=82.4, runga=50, rungb=44, holda=20, peak1=300, peak2=900, rung1=55, rung2=60, spread=40,
     length=8, loop=85, reso=76, pluck=85, pdecay=160, pfrom="Bit A", ptone=60, scale="Min Pent", root="A", restart="Key", seed=7,
     grit=30, width=40, dmix=18, rmix=10)
prog("Acid Reflux", clocka="1/16", clockb="1/4", clockh="1/8", ratea=55, rateb=55, runga=42, rungb=0, holda=0, peak1=420, peak2=600, rung1=62,
     rung2=50, spread=48, length=8, loop=92, reso=80, pluck=70, pdecay=200, pfrom="Step A", ptone=70, scale="Min Pent", root="A",
     restart="Key", seed=23, grit=35, bite=60, mix=60, src2="Wave A", width=20, drive=35, dmix=14, rmix=5, sub=45, subfrom="Rate A", subgate=100)
prog("Marble Run", clocka="1/16", clockb="1/16 T", clockh="1/8", ratea=3, rateb=4.1, runga=30, rungb=30, peak1=440, peak2=660, rung1=62, rung2=58,
     spread=42, length=5, loop=70, reso=90, pluck=0, scale="Maj Pent", root="G", scaleto="Peaks", drift=0, grit=0, edge=40, restart="Key", seed=11,
     width=75, dmix=24, dtime="1/8 D", rmix=30)
prog("Tick Tock Tongue", clocka="1/16", clockb="1/8 T", clockh="Step B", ratea=180, rateb=61, runga=60, rungb=52, holda=40, peak1=800, peak2=2100,
     rung1=52, rung2=58, spread=44, length=6, loop=60, reso=72, pluck=100, pdecay=70, pfrom="Bits A+B", ptone=30, restart="Key", seed=31,
     width=60, dmix=16, rmix=12, swing=30)
prog("Dub Plumbing", clocka="1/8", clockb="1/4", clockh="1/2", ratea=41, rateb=62, runga=36, rungb=30, holda=0, peak1=160, peak2=480, rung1=50,
     rung2=66, spread=40, length=8, loop=80, reso=84, pluck=90, pdecay=260, pfrom="Bit B", ptone=50, scale="Minor", root="E", restart="Key", seed=5,
     dmix=46, dtime="1/8 D", dfb=66, dtone=40, rmix=26, sub=60, subfrom="Rate A", width=60, drift=6)
prog("Clockwork Larynx", clocka="1/16", clockb="1/8", clockh="1/16", ratea=98, rateb=147, runga=0, rungb=0, holda=0, peak1=450, peak2=1200, rung1=66,
     rung2=60, spread=30, length=7, loop=88, reso=62, pluck=40, pdecay=300, pfrom="Step A", scale="Minor", root="G", scaleto="Rates", restart="Key",
     seed=42, smooth=14, grit=20, bite=40, width=35, chorus=25, rmix=12)
prog("Bone Conga", clocka="1/16", clockb="1/8", clockh="1/8", ratea=0.4, rateb=0.7, runga=0, rungb=0, peak1=180, peak2=330, rung1=48, rung2=52,
     spread=40, length=8, loop=90, reso=76, mix=0, src2="Rungs", pluck=80, pdecay=240, pfrom="Bits A+B", ptone=30, grit=55, bite=50, restart="Key",
     seed=17, width=60, rmix=14, dmix=6, scale="Off", drift=5)
prog("Hat Factory", clocka="1/16", clockb="1/8", clockh="1/16", ratea=3100, rateb=4700, runga=30, rungb=26, crossa=50, peak1=5200, peak2=8800, rung1=26,
     rung2=24, spread=20, length=8, loop=88, reso=45, mix=45, src2="Noise", pluck=100, pdecay=55, pfrom="Bits A+B", ptone=0, restart="Key", seed=9,
     width=50, dmix=8, rmix=6, low=-9, trackrate=40, trackpeak=40)
prog("Kick And Mutter", clocka="1/16", clockb="1/4", clockh="1/8", ratea=48, rateb=73, runga=62, rungb=30, holda=20, peak1=90, peak2=700, rung1=30,
     rung2=66, spread=30, length=8, loop=92, reso=74, pluck=95, pdecay=130, pfrom="Bits A+B", ptone=60, restart="Key", seed=3, bite=55, drive=30,
     sub=70, subfrom="Peak 1", subgate=100, subshape=35, width=40, dmix=8, rmix=4)
# ---- bass ----
prog("Throat Bass", clocka="1/8", clockb="1/4", clockh="1/8", ratea=55, rateb=0.2, runga=30, rungb=0, holda=0, peak1=220, peak2=640, rung1=54, rung2=54,
     spread=36, length=8, loop=94, reso=60, scale="Min Pent", root="A", restart="Key", seed=14, bite=45, grit=25, sub=62, subfrom="Rate A", subgate=0,
     width=15, drift=3, **DRY)
prog("Swamp Sub", ratea=0.8, rateb=2.2, runga=50, rungb=50, peak1=110, peak2=300, rung1=44, rung2=60, spread=30, reso=84, sub=66, subfrom="Peak 1",
     subgate=0, subshape=30, scale="Minor", root="E", scaleto="Peaks", smooth=45, grit=45, width=40, rmix=14, dmix=10, release=600)
prog("Loose Belt", clocka="1/16", clockb="1/8", ratea=41.2, rateb=61.7, runga=0, rungb=0, holda=0, crossa=30, peak1=140, peak2=420, rung1=62, rung2=70, spread=0,
     length=6, loop=90, reso=70, scale="Fifths", root="E", restart="Key", seed=28, bite=70, drive=40, pluck=50, pdecay=180, sub=50, subfrom="Rate A",
     width=10, drift=8, **DRY)
# ---- wide and slow ----
prog("Fog Machine", ratea=0.09, rateb=0.16, runga=44, rungb=40, holda=30, peak1=220, peak2=660, rung1=40, rung2=44, spread=40, reso=90, mix=30,
     src2="Noise", smooth=420, scale="Fifths", root="D", scaleto="Peaks", swarm="Three", differ=20, width=60, attack=1500, release=4000, rmix=60,
     rsize=88, dmix=16, chorus=25, howl=30)
prog("Whale Exchange", ratea=0.25, rateb=0.4, runga=55, rungb=50, holda=30, peak1=130, peak2=410, rung1=60, rung2=55, spread=44, reso=96, howl=62, mix=60,
     smooth=300, grit=18, swarm="Two", differ=40, width=60, attack=900, release=3500, rmix=62, rsize=92, dmix=20, dtime="1/2", dfb=50)
prog("Aurora Leak", ratea=0.5, rateb=1.3, runga=40, rungb=44, holda=20, peak1=660, peak2=1320, rung1=50, rung2=50, spread=50, reso=97, smooth=8,
     scale="Major", root="D", scaleto="Peaks", swarm="Three", differ=0, width=90, edge=80, drift=0, grit=0, attack=400, release=4000, rmix=58, rsize=90, dmix=34,
     dtime="1/4 D", dfb=60, dtone=50)
prog("Tape Ghosts", ratea=140, rateb=0.33, runga=20, rungb=60, holda=44, peak1=420, peak2=950, rung1=44, rung2=40, spread=40, reso=78, smooth=240, mix=50,
     src2="Wave A", scale="Harm Min", root="A", scaleto="Rates", swarm="Two", differ=25, width=70, attack=600, release=2500, chorus=55, rmix=50, rsize=80, dmix=28, drift=60)
# ---- trouble ----
prog("Howling Pipe", ratea=2.7, rateb=6.1, runga=58, rungb=-52, holda=30, peak1=350, peak2=990, rung1=58, rung2=52, spread=44, reso=88, howl=85, mix=45, src2="Crackle",
     grit=30, width=22, dmix=20, rmix=28)
prog("Ring Riot", ratea=260, rateb=391, runga=74, rungb=70, holda=46, crossa=35, crossb=45, peak1=700, peak2=2600, rung1=62, rung2=66, spread=50, reso=60, mix=35, src2="A x B",
     clocka="1/16", clockb="1/16 T", clockh="1/8", length=7, loop=50, width=60, bite=55, drive=30, dmix=10, rmix=8)
prog("Static Poet", ratea=12, rateb=1.6, runga=70, rungb=70, holda=60, peak1=1100, peak2=1900, rung1=70, rung2=74, spread=60, reso=80, mix=25, src2="Crackle", edge=50,
     width=80, swarm="Two", differ=60, rmix=30, dmix=24, dtime="1/16", dfb=60)
prog("Total Nonsense", ratea=38, rateb=27, runga=94, rungb=-92, holda=80, crossa=60, crossb=60, peak1=600, peak2=1700, rung1=88, rung2=-84, spread=76, reso=74, grit=70, bite=60,
     steps="Wide", swarm="Two", differ=80, width=70, dmix=12, rmix=14)
prog("Bare Box", ratea=2, rateb=3.1, runga=0, rungb=0, holda=0, rung1=0, rung2=0, spread=0, reso=80, grit=0, bite=20, drift=0, width=0, attack=1, release=60, velocity=0, **DRY)
