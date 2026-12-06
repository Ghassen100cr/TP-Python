#jeux simple 3le5er

import random
import sys

import pygame

# Nbadou pygame (lazem marra wahda fel awel)
pygame.init()

# ---------- El reglages ----------
# CELL = taille mta3 case wahda bel pixel. COLS w ROWS = 3adad el colonnes w el lignes mta3 el grille
CELL = 20
COLS, ROWS = 25, 20
# Nsna3ou el fenetre (largeur = colonnes x taille case, hauteur = lignes x taille case), w nحott titre
screen = pygame.display.set_mode((COLS * CELL, ROWS * CELL))
pygame.display.set_caption("Snake")
# clock bech nتحكmou fi sor3at el jeu, w font lel ktiba (el score)
clock = pygame.time.Clock()
font = pygame.font.SysFont("arial", 24)

# El serpent = liste mta3 cases (colonne, ligne). El case el awla (index 0) hiya el RASS, w el akhra hiya el QUEUE
snake = [(12, 10), (11, 10), (10, 10)]
# El ittijeh (dx, dy): (1, 0) = lel limin. Kol khatwa nzidou dx lel colonne w dy lel ligne
direction = (1, 0)
# El makla fi case 3chwa2iya, el score yebda 0, w game_over = False ya3ni el jeu mazel yemchi
food = (random.randrange(COLS), random.randrange(ROWS))
score = 0
game_over = False

while True:

    # Njibou kol el evenements (touches, 9fal el fenetre...) elli sarou men el tour elli fet
    for event in pygame.event.get():
        # Ken el user dhghat 3al croix, nسكrou pygame w el programme
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        # Ken dhghat touche, nشoufou anehi wahda
        if event.type == pygame.KEYDOWN:
            # Kol fleche tbaddel el ittijeh. Chart "direction != ..." ymna3 el demi-tour
            # (mathalan ken el serpent yemchi lel louta, maynjemch yرja3 lel fou9 direct)
            if event.key == pygame.K_UP and direction != (0, 1):
                direction = (0, -1)
            if event.key == pygame.K_DOWN and direction != (0, -1):
                direction = (0, 1)
            if event.key == pygame.K_LEFT and direction != (1, 0):
                direction = (-1, 0)
            if event.key == pygame.K_RIGHT and direction != (-1, 0):
                direction = (1, 0)
            # ESPACE ba3d game over: nraj3ou kol chay kif kenou fel awel w n3wdou el jeu
            if event.key == pygame.K_SPACE and game_over:
                snake = [(12, 10), (11, 10), (10, 10)]
                direction = (1, 0)
                score = 0
                game_over = False

    #nejmou zeda na3mlou calsse jeux wahidha
    # Ken el jeu mazel yemchi (mouch game over), nqaddmou el serpent
    if not game_over:
        # El rass jdida = el rass el 9dima + el ittijeh. snake[0][0] houa el colonne, snake[0][1] houa el ligne
        head = (snake[0][0] + direction[0], snake[0][1] + direction[1])

        # Nchoufou ken el rass touchet el mur (kharja men el grille) wala jesm el serpent (head in snake).
        # Ken iwa, khsert: game_over ywelli True
        if head[0] < 0 or head[0] >= COLS or head[1] < 0 or head[1] >= ROWS or head in snake:
            game_over = True
        # Sinon, el serpent yetqaddem
        else:
            # Nزidou el rass jdida fel awel mta3 el liste
            snake.insert(0, head)
            # Ken el rass wsolet lel makla: score +1, w makla jdida fi blasa okhra.
            # Ma n3mlouch pop(), donc el queue tb9a w el serpent yekber b case
            if head == food:
                score += 1
                food = (random.randrange(COLS), random.randrange(ROWS))
            # Ken ma klinech, nna7iw el queue (akher case), donc el serpent yb9a nafs el toul
            else:
                snake.pop()

    # ===== 3. Narsmou =====
    # N3abbiw el ecran kol b lawn el fond, w narsmou el makla (mostatil ahmar) fi blasatha
    # (x pixel = colonne * CELL, y pixel = ligne * CELL)
    screen.fill((20, 20, 40))
    pygame.draw.rect(screen, (255, 80, 120), (food[0] * CELL, food[1] * CELL, CELL, CELL))
    # Narsmou kol 9ott3a mta3 el serpent mostatil akhdhar. "CELL - 1" ya3ti fraj sghir binet el 9ott3at
    for x, y in snake:
        pygame.draw.rect(screen, (0, 220, 150), (x * CELL, y * CELL, CELL - 1, CELL - 1))
    # Nektbou el score fou9 isar, w ken game over nektbou message fel wasat
    screen.blit(font.render(f"Score: {score}", True, (255, 255, 255)), (10, 5))
    if game_over:
        screen.blit(font.render("Game over - press SPACE", True, (255, 255, 255)), (130, 200))

    # flip() tbayyen 3al ecran kol elli rasmnah. tick(10) ya3ni 10 khatwat fel thenia (hedhi sor3at el serpent)
    pygame.display.flip()
    clock.tick(10)
