
import json
import math
import random
from collections import deque
from pathlib import Path
import pygame as pg

# ---------- El reglages ----------
# N = 3adad el cases fi kol janeb mta3 el grille (24 x 24). CELL = taille mta3 case wahda bel pixel.
# BOARD = taille el grille kemla bel pixel. W, H = taille el fenetre.
# OX, OY = win tebda el grille fel fenetre (el marge men isar w men fou9, fou9 famma el score).
N, CELL = 24, 24
BOARD = N * CELL
W, H = 640, 810
OX, OY = (W - BOARD) // 2, 150
# El alwen (format RGB). BG = fond, PANEL = fond el boites, GRID = khtout el grille, MUTED = gris lel ktiba sghira.
# GREEN = el lou3ab, PINK = el rival (IA), BLUE = makla 3adiya, GOLD = makla bonus.
BG, PANEL, WHITE = (7, 11, 22), (17, 25, 42), (231, 242, 255)
MUTED, GRID = (130, 150, 180), (23, 33, 50)
GREEN, PINK, BLUE, GOLD = (65, 255, 180), (255, 64, 130), (65, 199, 255), (255, 215, 100)
# DIRS = el 4 ittijehat (dx, dy): fou9, limin, louta, isar. MODES = el 3 modes mta3 el jeu.
# SCORE_FILE = fichier win nhfdhou afdhal scores (fi dossier mta3 el user). TARGET = 2500 point bech tarbah fi mode RIVAL.
DIRS = [(0,-1), (1,0), (0,1), (-1,0)]
MODES = ['CLASSIC', 'RIVAL ARENA', 'NIGHTMARE']
SCORE_FILE = Path.home() / '.neon_snake_scores.json'
TARGET = 2500

# 5 fonctions sghar mosa3din, nesta3mlouhom fi kol blasa:
# add = tzid zouz cases (position + ittijeh). inside = el case dakhel el grille wala la?
# distance = el masafa binet zouz cases (Manhattan, ya3ni |dx| + |dy|).
# opposite = zouz ittijehat 3aks b3adhhom (ya3ni demi-tour). center = wasat el case bel pixel.
def add(a,b): return a[0]+b[0], a[1]+b[1]
def inside(a): return 0 <= a[0] < N and 0 <= a[1] < N
def distance(a,b): return abs(a[0]-b[0])+abs(a[1]-b[1])
def opposite(a,b): return a[0]==-b[0] and a[1]==-b[1]
def center(a): return OX+a[0]*CELL+CELL//2, OY+a[1]*CELL+CELL//2

# Ta9ra el afdhal scores men fichier. Ken el fichier ma mawjoudch wala kharban, trajja3 0 lel kol mode.
def load_scores():
    try:
        data=json.loads(SCORE_FILE.read_text())
        return {m:max(0,int(data.get(m,0))) for m in MODES}
    except (OSError, ValueError, TypeError, AttributeError):
        return dict.fromkeys(MODES,0)

# Class Arena = 3a9l el jeu: fiha el donnees w el logique (el rasm mouch houni, houa fi class View louta).
class Arena:
    # Constructeur: yjib el afdhal scores, el mode el awel = 1 (RIVAL ARENA), w yebda fel menu.
    def __init__(self):
        self.best=load_scores(); self.mode=1; self.reset('menu')

    # reset: traja3 el partie lel awel. state = hal el jeu: menu, playing, paused wala over.
    # El lou3ab (player) yebda b 3 cases fi isar. El rival (IA) b 3 cases fi limin (ken mouch mode CLASSIC).
    def reset(self,state='playing'):
        self.state=state; self.player=[(6,12),(5,12),(4,12)]
        self.rival=[] if self.mode==0 else [(17,12),(18,12),(19,12)]
        # direction = ittijeh el lou3ab, ai_direction = ittijeh el rival.
        # turns = liste intidhar (max 2 touches) bech ma tetdha3ch dhghta sri3a.
        self.direction=(1,0); self.ai_direction=(-1,0); self.turns=deque(maxlen=2)
        # walls = les murs (set), food = el makla, bonus = makla dhahabiya nadra elli tekhtefi ba3d wa9t (bonus_until).
        self.walls=set(); self.food=None; self.bonus=None; self.bonus_until=0
        # El scores w el compteurs: score = score mta3i, enemy_score = score el rival,
        # eaten = 3adad el makla elli klitha, level = el niveau, combo = el multiplicateur.
        self.score=self.enemy_score=self.eaten=0; self.level=self.combo=1
        # El chronos: time = wa9t el partie, last_eat = wa9t akher makla, p_tick w a_tick = 3addadat lel khatwa mta3 el lou3ab w el rival.
        self.time=0.; self.last_eat=-100.; self.p_tick=self.a_tick=0.
        # boost_until / boost_ready = wa9t el boost. particles = effet ki ta7kel, popups = el ktiba (+100) elli tetla3 fou9.
        self.boost_until=self.boost_ready=0.; self.particles=[]; self.popups=[]
        self.result=''; self.won=False
        # Fi mode NIGHTMARE nhott 20 mur men lowel. Baad nhott awel makla fi case fargha.
        if self.mode==2:
            for _ in range(20): self.add_wall()
        self.food=self.free()

    # occupied: trajja3 kol cases elli mehjouza (serpents, murs, makla, bonus).
    def occupied(self):
        return set(self.player+self.rival) | self.walls | {self.food,self.bonus}

    # free: tokhtar case fargha 3chwa2iyan (elli mouch mehjouza). Ken ma famma hatta case trajja3 None.
    def free(self):
        blocked=self.occupied()
        cells=[(x,y) for x in range(N) for y in range(N) if (x,y) not in blocked]
        return random.choice(cells) if cells else None

    # add_wall: tzid mur fi case fargha, lazem ykoun b3id 3al lou3ab (akther men 4 cases) w 3al rival (akther men 3).
    def add_wall(self):
        for _ in range(50):
            a=self.free()
            if a is not None and distance(a,self.player[0])>4 and (not self.rival or distance(a,self.rival[0])>3):
                self.walls.add(a); return

    # turn: ki dhghat fleche, nzidou el ittijeh lel liste turns. Nrfdhou el demi-tour w nel7ou 3la 2 touches max.
    def turn(self,v):
        if self.state!='playing': return
        last=self.turns[-1] if self.turns else self.direction
        if len(self.turns)<2 and v!=last and not opposite(v,last): self.turns.append(v)

    # boost: ysra3 el lou3ab lel 1.25 thenia, w ma tnajemch t3awedha ken ba3d 5 thawni.
    def boost(self):
        if self.state=='playing' and self.time>=self.boost_ready:
            self.boost_until=self.time+1.25; self.boost_ready=self.time+5

    # record: ken el score el 7ali a9wa men afdhal score mta3 el mode, nbaddlou w nektbou fi fichier.
    def record(self):
        m=MODES[self.mode]
        if self.score>self.best[m]:
            self.best[m]=self.score
            try: SCORE_FILE.write_text(json.dumps(self.best))
            except OSError: pass

    # finish: twa9ef el partie (state = over). won = rbe7na wala khsarna, reason = el sabab elli ybayyen fi el ecran.
    def finish(self,won,reason):
        self.state='over'; self.result=reason; self.won=won; self.record()

    # burst: infijar particules fi case (18 particule b ittijeh w sor3a 3chwa2iya). Ken famma label (+100) yetla3 fou9.
    def burst(self,a,color,label=''):
        x,y=center(a)
        for _ in range(18):
            ang=random.random()*math.tau; speed=random.uniform(30,115)
            self.particles.append([x,y,math.cos(ang)*speed,math.sin(ang)*speed,.55,color])
        if label: self.popups.append([x,y,.85,color,label])

    # player_step: khatwa wahda mta3 el lou3ab (tetnada kol marra ywasel wa9t el khatwa).
    def player_step(self):
        # 1) Nakhdhou ittijeh jdid men el liste ken famma, w nehsbou el case jdida mta3 el rass.
        # normal = klina makla 3adiya, rare = klina bonus, grow = klina chay (donc ykabber).
        if self.turns: self.direction=self.turns.popleft()
        a=add(self.player[0],self.direction)
        normal,rare=a==self.food,a==self.bonus; grow=normal or rare
        body=self.player if grow else self.player[:-1]
        # 2) Collision: ken el rass kharja men el grille, wala 3la jesmou, wala 3la mur, wala 3la el rival = khsert.
        # (ken ma klinech el queue tetna7a, donc nesta3mlou body bla queue).
        if not inside(a) or a in body or a in self.walls or a in self.rival:
            self.finish(False,'Collision! The arena wins this round.'); return
        # 3) Nzidou el rass jdida fel awel. Ken ma klinech chay nna7iw el queue w nokhrjou men el fonction.
        self.player.insert(0,a)
        if not grow: self.player.pop(); return
        # 4) Klina chay: el combo yzid ken klina fi a9al men 5.2 thawni men akher makla, sinon yraja3 1.
        # Points = 100 (wala 300 lel bonus) x combo. Nzidouhom lel score w ntal3ou infijar.
        self.combo=min(5,self.combo+1) if self.time-self.last_eat<5.2 else 1
        self.last_eat=self.time; points=(300 if rare else 100)*self.combo
        self.score+=points; self.eaten+=1; self.burst(a,GOLD if rare else GREEN,f'+{points}')
        if rare: self.bonus=None
        if normal: self.food=None; self.food=self.free()
        # El level yzid kol 4 makla. Kol level jdid yzid mur (3 murs fi NIGHTMARE, w mour wahed men level 3 fi el modes lokhra).
        new_level=1+self.eaten//4
        if new_level>self.level:
            self.level=new_level
            for _ in range(3 if self.mode==2 else int(self.level>2)): self.add_wall()
        # Kol 4 makla yetla3 bonus lel 7 thawni. Baad nsajlou el score w nchoufou el rbe7:
        # ken el grille 3amra rbe7na, w fi mode RIVAL ken wsel score 2500 rbe7na.
        if self.eaten%4==0 and self.bonus is None:
            self.bonus=self.free(); self.bonus_until=self.time+7
        self.record()
        if self.food is None: self.finish(True,'Arena cleared!')
        elif self.mode==1 and self.score>=TARGET: self.finish(True,'You defeated the AI rival!')

    # respawn: ken el rival mat nraj3ouh fi blasa jdida b3ida 3al lou3ab (akther men 6 cases), b toul 3 w fi ittijeh s7i7.
    def respawn(self):
        self.rival=[]
        for _ in range(100):
            a=self.free()
            if a is None or distance(a,self.player[0])<6: continue
            blocked=self.occupied()
            for v in DIRS:
                b=add(a,(-v[0],-v[1])); c=add(b,(-v[0],-v[1]))
                if inside(b) and inside(c) and b not in blocked and c not in blocked:
                    self.rival=[a,b,c]; self.ai_direction=v; return

    # ai_step: khatwa wahda mta3 el rival . Hedha el 3a9l mta3 el 3adou.
    def ai_step(self):
        # Ken CLASSIC ma famma rival. Ken el rival ma 3andouch jesm n3awdou nsna3ouh.
        # target = el hadaf: el makla, wala el bonus ken a9rab menha b zouz cases.
        if self.mode==0: return
        if not self.rival: self.respawn(); return
        head=self.rival[0]
        target=self.food
        if target is None: return
        if self.bonus and distance(head,self.bonus)<distance(head,target)+2: target=self.bonus
        # blocked = el cases elli ma ynajemch el rival ydkhel liha: murs, jesm el lou3ab, w jesmou houa.
        blocked=self.walls | set(self.player) | set(self.rival[:-1])
        # BFS (recherche en largeur): nebdaw men el makla w nemchiw lel cases el fargha el jarya,
        # kol case ta5ou el masafa l el makla. Hedha ya3ti a9sar tari9 b dhabt.
        # Reverse BFS builds shortest-path distances to food in a single pass.
        distances={target:0}; q=deque([target])
        while q:
            a=q.popleft()
            for v in DIRS:
                b=add(a,v)
                if inside(b) and b not in blocked and b not in distances:
                    distances[b]=distances[a]+1; q.append(b)
        # Lel 4 ittijehat nsajlou khayarat: nrfdhou el demi-tour w el cases el memnou3a.
        # cost = masafa l el makla + chwaya hadhdh (bech el IA ma tkounch perfect: fi NIGHTMARE a9al hadhdh = a9wa).
        options=[]
        for v in DIRS:
            a=add(head,v)
            if opposite(v,self.ai_direction) or not inside(a) or a in blocked: continue
            if a==self.rival[-1] and a in (self.food,self.bonus): continue
            cost=distances.get(a,100+distance(a,target))
            cost+=random.random()*(.3 if self.mode==2 else 2.3)
            # Ken el lou3ab 9rib barcha, nzidou cost (el IA tkhaf menou chwaya). W ken el case impasse (khrouj wahed bark) nzidou cost okhra.
            if distance(a,self.player[0])==1: cost+=3
            # Prefer cells with escape routes when otherwise tied.
            exits=sum(inside(add(a,w)) and add(a,w) not in blocked for w in DIRS)
            cost+=2 if exits<=1 and a!=target else 0
            options.append((cost,v,a))
        # Ken ma famma hatta khayar, el rival ymout w yraj3ou men jdid. Sinon nokhtarou el ittijeh elli 3andou a9al cost.
        if not options:
            self.burst(head,PINK); self.respawn(); return
        _,self.ai_direction,a=min(options)
        # Nzidou el rass jdida mta3 el rival. Ken ma kalch makla nna7iw el queue. Ken kal: enemy_score yzid,
        # makla jdida, w nchoufou ken el rival rbe7 (el grille 3amra wala 2500 point) w el lou3ab khsar.
        self.rival.insert(0,a)
        normal,rare=a==self.food,a==self.bonus
        if not (normal or rare): self.rival.pop(); return
        points=300 if rare else 100; self.enemy_score+=points; self.burst(a,PINK,f'+{points}')
        if rare: self.bonus=None
        if normal: self.food=None; self.food=self.free()
        if self.food is None: self.finish(False,'No free cells remain.')
        elif self.mode==1 and self.enemy_score>=TARGET: self.finish(False,'The rival reached 2,500 points first.')

    # update: tetnada kol image. dt = el wa9t elli fet men el image elli 9balha (bel thenia). Nzidouh lel chronos.
    def update(self,dt):
        if self.state!='playing': return
        self.time+=dt; self.p_tick+=dt; self.a_tick+=dt
        # Ken fet 5.2 thawni men akher makla el combo yraja3 1. Ken wa9t el bonus kmal yetna7a.
        if self.time-self.last_eat>=5.2: self.combo=1
        if self.bonus and self.time>=self.bonus_until: self.bonus=None
        # speed = kol 9addech thenia el lou3ab yetharrek case (kol ma ysghar = asra3). Yn9es kol level, w asra3 fi NIGHTMARE.
        # El boost nedhrbou el speed f 0.57 (ya3ni asra3).
        speed=max(.065,(.123 if self.mode==2 else .172)-(self.level-1)*.012)
        if self.time<self.boost_until: speed*=.57
        # Ken wsel el wa9t, el lou3ab yetqaddem khatwa. Nafs el haja lel rival, b sor3a mokhtalfa chwaya.
        if self.p_tick>=speed: self.p_tick-=speed; self.player_step()
        speed_ai=max(.070,(.115 if self.mode==2 else .160)-(self.level-1)*.008)
        if self.state=='playing' and self.a_tick>=speed_ai:
            self.a_tick-=speed_ai; self.ai_step()
        # N7arrkou el particules w el popups, w nna7iw elli wa9tehom fat.
        for a in self.particles: a[0]+=a[2]*dt; a[1]+=a[3]*dt; a[4]-=dt
        self.particles=[a for a in self.particles if a[4]>0]
        for a in self.popups: a[1]-=35*dt; a[2]-=dt
        self.popups=[a for a in self.popups if a[2]>0]

# Class View = mas2oula 3la el rasm bark. Ta5ou Arena w tarsem el ecran kemel (el logique mouch houni).
class View:
    # Constructeur: tsna3 el fenetre w titre. Fonts b tailles mokhtalfa. glow = surface cheffafa lel effet lamaa.
    # Les rectangles: el boutons el modes, el start, boost, pause, restart (nesta3mlouhom lel souris).
    def __init__(self):
        self.screen=pg.display.set_mode((W,H)); pg.display.set_caption('NEON SNAKE // Rival Arena')
        self.fonts={n:pg.font.SysFont('arial',n,bold=b) for n,b in [(12,True),(15,True),(18,True),(22,True),(30,True),(36,True),(55,True)]}
        self.glow=pg.Surface((W,H),pg.SRCALPHA)
        self.mode_rects=[pg.Rect(32+i*194,107,188,30) for i in range(3)]
        self.start_rect=pg.Rect(190,480,260,50)
        self.boost_rect=pg.Rect(454,748,154,40)
        self.pause_rect=pg.Rect(32,748,130,40)
        self.restart_rect=pg.Rect(170,748,130,40)

    # text: tektb ktiba fi blasa (x, y). centered=True ya3ni el (x, y) houa wasat el ktiba.
    def text(self,s,x,y,size=18,color=WHITE,centered=False):
        surf=self.fonts[size].render(str(s),True,color)
        self.screen.blit(surf,surf.get_rect(center=(x,y)) if centered else (x,y))

    # button: tarsem bouton b rectangle, el hafa, w ktiba fel wasat. active=True ya3ni akhdhar (mdhaweya).
    def button(self,rect,label,active=False):
        pg.draw.rect(self.screen,(19,53,45) if active else PANEL,rect,border_radius=8)
        pg.draw.rect(self.screen,GREEN if active else (48,62,83),rect,1,border_radius=8)
        self.text(label,*rect.center,15,GREEN if active else WHITE,True)

    # snake: tarsem serpent men el queue lel rass (bech el rass tetrasem akher). Lawn el jesm ykhef chwaya kol ma nb3edou 3al rass.
    # El rass 3andou hafa bayda w 3aynin (zouz noqat) elli yet7arrkou 7asb el ittijeh.
    def snake(self,body,direction,color):
        for i,a in reversed(list(enumerate(body))):
            x,y=center(a); rect=pg.Rect(x-10,y-10,20,20)
            shade=tuple(int(c*max(.45,1-i*.018)) for c in color)
            pg.draw.rect(self.screen,shade,rect,border_radius=6)
            if i==0:
                pg.draw.rect(self.screen,WHITE,rect,1,border_radius=6)
                dx,dy=direction
                for s in (-1,1): pg.draw.circle(self.screen,BG,(x+dx*5+dy*s*4,y+dy*5+dx*s*4),2)

    # orb: tarsem el makla (kora lamaa) fi shekl mo3ayyan. Tkabber w tsghar b sin (nabdh). El bonus (rare) ydour w a9wa.
    # El halo (glow) cheffaf narsmouh 3la surface mta3 el glow w baad n7ottouh fou9 el ecran.
    def orb(self,a,color,t,rare=False):
        if a is None: return
        x,y=center(a); r=(9 if rare else 7)+math.sin(t*7)*1.5
        for j in (16,10): pg.draw.circle(self.glow,(*color,18 if j==16 else 45),(x,y),int(r+j))
        angle=t*2 if rare else math.pi/4
        pts=[(x+math.cos(angle+i*math.pi/2)*r,y+math.sin(angle+i*math.pi/2)*r) for i in range(4)]
        pg.draw.polygon(self.screen,color,pts); pg.draw.circle(self.screen,WHITE,(x,y),2)

    # draw: tarsem el ecran kemel fi kol image. Awel n3abbiw el fond w nfarghou el glow.
    def draw(self,g):
        self.screen.fill(BG); self.glow.fill((0,0,0,0))
        self.text('NEON // SNAKE',32,12,30,GREEN); self.text('RIVAL ARENA',451,24,15,MUTED)
        # El 4 boites mta3 el stats fou9 (SCORE, LENGTH wala RIVAL, LEVEL, BEST). Fi CLASSIC nbaynou el toul, fi el modes lokhra score el rival.
        items=[('SCORE',g.score,GREEN),('LENGTH' if g.mode==0 else 'RIVAL',len(g.player) if g.mode==0 else g.enemy_score,PINK),('LEVEL',f'{g.level:02}',WHITE),('BEST',g.best[MODES[g.mode]],GOLD)]
        for i,(label,value,color) in enumerate(items):
            rect=pg.Rect(32+i*146,48,138,51); pg.draw.rect(self.screen,PANEL,rect,border_radius=7)
            self.text(label,rect.x+9,rect.y+4,12,MUTED); self.text(value,rect.x+9,rect.y+18,22,color)
        # Boutons el modes, baad el grille: fond, khtout (damier), baad el murs (mostatil m3a khat sghir).
        for i,rect in enumerate(self.mode_rects): self.button(rect,MODES[i],g.mode==i)
        pg.draw.rect(self.screen,(9,15,27),(OX,OY,BOARD,BOARD))
        for i in range(N+1):
            pg.draw.line(self.screen,GRID,(OX+i*CELL,OY),(OX+i*CELL,OY+BOARD))
            pg.draw.line(self.screen,GRID,(OX,OY+i*CELL),(OX+BOARD,OY+i*CELL))
        for a in g.walls:
            x,y=center(a); rect=pg.Rect(x-10,y-10,20,20)
            pg.draw.rect(self.screen,(54,64,86),rect,border_radius=4); pg.draw.line(self.screen,MUTED,(x-5,y+5),(x+5,y-5),1)
        # Narsmou el makla w el bonus, baad el rival w el lou3ab. El lou3ab yetbaddel lawnou ki ykoun el boost shghal. Baad n7ottou el glow.
        self.orb(g.food,BLUE,g.time); self.orb(g.bonus,GOLD,g.time,True)
        self.snake(g.rival,g.ai_direction,PINK); self.snake(g.player,g.direction,(165,255,240) if g.time<g.boost_until else GREEN)
        self.screen.blit(self.glow,(0,0))
        # El particules (dawa2er elli tsghar) w el popups (+100), w hafa el grille (twalli khadhra wa9t el boost).
        for x,y,_,__,life,color in g.particles: pg.draw.circle(self.screen,color,(int(x),int(y)),max(1,int(life*5)))
        for x,y,life,color,label in g.popups: self.text(label,int(x),int(y)-12,18,color,True)
        pg.draw.rect(self.screen,GREEN if g.time<g.boost_until else (49,68,90),(OX,OY,BOARD,BOARD),2)
        # El ktiba taht el grille: el combo, barre mta3 progression lel TARGET (fi mode RIVAL bark), w chrono el boost, w el boutons.
        self.text(f'×{g.combo} COMBO',32,728,15,GOLD)
        if g.mode==1:
            pg.draw.rect(self.screen,PANEL,(175,734,250,6),border_radius=3)
            pg.draw.rect(self.screen,GREEN,(175,734,int(125*min(1,g.score/TARGET)),6),border_radius=3)
            width=int(125*min(1,g.enemy_score/TARGET)); pg.draw.rect(self.screen,PINK,(425-width,734,width,6),border_radius=3)
        remaining=max(0,g.boost_ready-g.time)
        self.text(f'BOOST {remaining:.1f}s' if remaining else 'BOOST READY',454,728,15,GREEN)
        self.button(self.pause_rect,'RESUME' if g.state=='paused' else 'PAUSE'); self.button(self.restart_rect,'RESTART')
        self.button(self.boost_rect,'HYPER BOOST',g.state=='playing' and not remaining)
        self.text('WASD / ARROWS     SPACE: BOOST     P: PAUSE',320,800,12,MUTED,True)
        # Ken el jeu mouch shghal (menu, pause, fin) nrsmou ecran ghameq fou9 el grille w titre kbir, w el ktiba 7asb el hal:
        # menu = chra7 el mode, pause = rissala, over = score final w el sabab mta3 el khsara wala el rbe7.
        if g.state!='playing':
            overlay=pg.Surface((BOARD,BOARD),pg.SRCALPHA); overlay.fill((5,9,19,230)); self.screen.blit(overlay,(OX,OY))
            title='HUNT. GROW.' if g.state=='menu' else 'PAUSED' if g.state=='paused' else 'VICTORY!' if g.won else 'GAME OVER'
            self.text(title,320,310,55,GREEN if g.state!='over' or g.won else PINK,True)
            if g.state=='menu':
                self.text('DOMINATE.',320,370,55,WHITE,True)
                desc=['Survive and beat your record.','Race the AI to 2,500 points.','Fast AI. More walls. No mercy.'][g.mode]
                self.text(desc,320,440,18,MUTED,True)
            elif g.state=='paused': self.text('Your current run is paused.',320,410,18,MUTED,True)
            else:
                self.text(f'FINAL SCORE: {g.score:,}',320,380,30,GOLD,True); self.text(g.result,320,435,15,MUTED,True)
            self.button(self.start_rect,'RESUME' if g.state=='paused' else 'ENTER ARENA' if g.state=='menu' else 'PLAY AGAIN',True)
            self.text('Press ENTER to continue',320,552,15,MUTED,True)
        # flip() tbayyen 3la el ecran kol elli rasmnah.
        pg.display.flip()


# main: el fonction el asesiya. Hedhi elli tbda biha el programme.
def main():
    # Nbadou pygame w nsna3ou el View (el rasm), el Arena (el jeu) w el horloge.
    pg.init(); view=View(); game=Arena(); clock=pg.time.Clock()
    # keys: dictionnaire, kol touche (fleches w WASD) lehha ittijeh men DIRS.
    keys={pg.K_UP:DIRS[0],pg.K_w:DIRS[0],pg.K_RIGHT:DIRS[1],pg.K_d:DIRS[1],pg.K_DOWN:DIRS[2],pg.K_s:DIRS[2],pg.K_LEFT:DIRS[3],pg.K_a:DIRS[3]}
    # pause: tbaddel binet playing w paused. start: ken fi pause tkammel, sinon tbda partie jdida.
    def pause():
        if game.state=='playing': game.state='paused'
        elif game.state=='paused': game.state='playing'
    def start():
        if game.state=='paused': pause()
        elif game.state!='playing': game.reset()
    # El boucle principale: tdour 60 marra fel thenia. dt = el wa9t elli fet (max 0.05 bech ma yetkhalbatch el jeu).
    running=True
    while running:
        dt=min(clock.tick(60)/1000,.05)
        # N9raw kol el evenements. 9fal fenetre = nokhrjou. Touches: fleches = ittijeh, ESPACE = boost,
        # P wala ECHAP = pause, ENTREE = start, R = restart, 1/2/3 = nokhtar el mode (fel menu wala fi akher el partie).
        for e in pg.event.get():
            if e.type==pg.QUIT: running=False
            elif e.type==pg.KEYDOWN:
                if e.key in keys: game.turn(keys[e.key])
                elif e.key==pg.K_SPACE: game.boost()
                elif e.key in (pg.K_p,pg.K_ESCAPE): pause()
                elif e.key==pg.K_RETURN: start()
                elif e.key==pg.K_r: game.reset()
                elif e.key in (pg.K_1,pg.K_2,pg.K_3) and game.state in ('menu','over'):
                    game.mode=e.key-pg.K_1; game.reset('menu')
            # Clic bel souris: nokhtar el mode, wala ndhghtou 3la bouton (start, pause, restart, boost).
            elif e.type==pg.MOUSEBUTTONDOWN and e.button==1:
                if game.state in ('menu','over'):
                    for i,rect in enumerate(view.mode_rects):
                        if rect.collidepoint(e.pos): game.mode=i; game.reset('menu'); break
                if view.start_rect.collidepoint(e.pos) and game.state!='playing': start()
                elif view.pause_rect.collidepoint(e.pos): pause()
                elif view.restart_rect.collidepoint(e.pos): game.reset()
                elif view.boost_rect.collidepoint(e.pos): game.boost()
        # Fi kol tour: nbaddlou el jeu b dt (update) baad narsmou (draw). W ki nokhrjou men el boucle nsakrou pygame.
        game.update(dt); view.draw(game)
    pg.quit()

if __name__=='__main__': main()
