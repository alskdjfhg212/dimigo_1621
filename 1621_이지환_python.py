import pygame
import random
import sys

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 900, 650
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SHOT!")

clock = pygame.time.Clock()

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GRAY = (230, 230, 230)


# 이미지 파일을 로드
def load_img(name, size=None):
    path = f"https://raw.githubusercontent.com/alskdjfhg212/dimigo_1621/tree/main/images/{name}"
    try:
        img = pygame.image.load(path).convert_alpha()
        if size:
            img = pygame.transform.scale(img, size)
        return img
    except pygame.error as e:
        return pygame.Surface(size if size else (100, 100))


background_img = load_img("baegyeong.png", (WIDTH, HEIGHT))

player_idle = load_img("player.png", (250, 250))
enemy_idle = load_img("sangdae.png", (250, 250))

player_attack = load_img("balsa.png", (150, 150))
player_defend = load_img("bangpae.png", (150, 150))
player_reload = load_img("jangjeon.png", (150, 150))

enemy_attack = load_img("jeokbalsa.png", (150, 150))
enemy_defend = load_img("jeokbangpae.png", (150, 150))
enemy_reload = load_img("jeokjangjeon.png", (150, 150))

img_bullet = load_img("chongalgesu.png", (40, 40))
img_heart = load_img("pigaesu.png", (40, 40))

try:
    # 효과음 로드
    sound_shoot = pygame.mixer.Sound("audios/chong.mp3")
    sound_reload = pygame.mixer.Sound("audios/jangjeon.mp3")
    sound_block = pygame.mixer.Sound("audios/bangeo.mp3")
    sound_win = pygame.mixer.Sound("audios/win.mp3")
    sound_lose = pygame.mixer.Sound("audios/defeat.mp3")

    # 배경음악 로드
    pygame.mixer.music.load("audios/bgm.mp3")
except pygame.error as e:
    print(f"사운드 파일 로드 오류: {e}")
    sound_shoot = sound_reload = sound_block = sound_win = sound_lose = None

player_hp = 3
enemy_hp = 3
player_bullet = 0
enemy_bullet = 0

game_state = "idle"
player_action = None
enemy_action = None
enemy_turn_count = 0
can_click = True

font = pygame.font.SysFont("malgungothic", 36)
title_font = pygame.font.SysFont("malgungothic", 80, bold=True)
instruction_font = pygame.font.SysFont("malgungothic", 30)


# 게임 상태 변수를 초기 상태로 리셋
def reset_game_state():
    global player_hp, enemy_hp, player_bullet, enemy_bullet, game_state, player_action, enemy_action, enemy_turn_count, can_click

    player_hp = 3
    enemy_hp = 3
    player_bullet = 0
    enemy_bullet = 0

    game_state = "idle"
    player_action = None
    enemy_action = None
    enemy_turn_count = 0
    can_click = True


# 게임 시작 화면을 표시하고 클릭을 기다림
def start_screen():
    waiting_for_start = True

    title_txt = title_font.render("SHOT!", True, RED)
    title_rect = title_txt.get_rect(center=(WIDTH // 2, HEIGHT // 3))

    instruction_txt = instruction_font.render("마우스를 클릭하여 게임 시작", True, WHITE)
    instruction_rect = instruction_txt.get_rect(center=(WIDTH // 2, HEIGHT // 3 + 100))

    while waiting_for_start:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            # 클릭 시 배경음악 재생 후 게임 시작
            if event.type == pygame.MOUSEBUTTONDOWN:
                if pygame.mixer.music.get_busy() == False:
                    pygame.mixer.music.play(-1)  # -1은 무한 반복
                waiting_for_start = False

        screen.fill(BLACK)
        screen.blit(title_txt, title_rect)
        screen.blit(instruction_txt, instruction_rect)

        pygame.display.flip()
        clock.tick(60)


# 행동 선택 버튼을 화면에 그림
def draw_button(text, x, y):
    rect = pygame.Rect(x, y, 150, 55)
    color = GRAY if can_click else (150, 150, 150)
    pygame.draw.rect(screen, color, rect, border_radius=5)
    pygame.draw.rect(screen, BLACK, rect, 3, border_radius=5)
    txt = font.render(text, True, BLACK)
    text_x = x + (150 - txt.get_width()) // 2
    text_y = y + (55 - txt.get_height()) // 2
    screen.blit(txt, (text_x, text_y))
    return rect


# 현재 게임 상태에 따라 모든 요소를 화면에 그림
def draw_screen():
    screen.blit(background_img, (0, 0))

    if game_state == "acting":
        if player_action == "attack":
            screen.blit(player_attack, (110, 330))
        elif player_action == "defend":
            screen.blit(player_defend, (110, 330))
        elif player_action == "reload":
            screen.blit(player_reload, (110, 330))
    else:
        screen.blit(player_idle, (80, 300))

    if game_state == "acting":
        if enemy_action == "attack":
            screen.blit(enemy_attack, (580, 330))
        elif enemy_action == "defend":
            screen.blit(enemy_defend, (580, 330))
        elif enemy_action == "reload":
            screen.blit(enemy_reload, (580, 330))
    else:
        screen.blit(enemy_idle, (580, 300))

    for i in range(player_hp):
        screen.blit(img_heart, (40 + i * 50, 30))
    for i in range(enemy_hp):
        screen.blit(img_heart, (720 + i * 50, 30))

    for i in range(player_bullet):
        screen.blit(img_bullet, (40 + i * 35, 120))
    for i in range(enemy_bullet):
        screen.blit(img_bullet, (720 + i * 35, 120))

    if game_state == "idle":
        global btn_attack, btn_defend, btn_reload
        btn_attack = draw_button("공격", 200, 550)
        btn_defend = draw_button("방어", 380, 550)
        btn_reload = draw_button("장전", 560, 550)


# 현재 상황을 분석하여 적의 행동(공격/방어/장전)을 결정
def enemy_choose_action():
    global enemy_bullet, enemy_turn_count, player_bullet

    # 첫 턴은 무조건 장전
    if enemy_turn_count == 0:
        enemy_turn_count += 1
        return "reload"

    # 플레이어와 적 모두 총알이 0일 경우, 무조건 장전
    if player_bullet == 0 and enemy_bullet == 0:
        return "reload"

    possible_actions = ["attack", "defend", "reload"]
    # [공격, 방어, 장전] 행동에 대한 가중치. 가중치가 높을수록 선택될 확률이 높음.
    weights = [0, 0, 0]

    # --- 전략적 가중치 부여 시작 ---

    # 1. 적 총알이 0개일 때: 공격은 불가능.
    if enemy_bullet == 0:
        if player_bullet > 0:
            # 상대가 위협적: 방어(60)를 우선하면서 장전(40) 시도.
            weights = [0, 60, 40]
        else:
            # 상대도 총알 0: 장전(80)으로 이득을 최대화. 방어(20)는 혹시 모를 상황 대비.
            weights = [0, 20, 80]

            # 2. 적 총알이 2개 이상일 때: 장전은 하지 않음. 공격으로 이득 극대화.
    elif enemy_bullet >= 2:
        if player_bullet == 0:
            # 상대가 무방비: 공격(80)으로 승리 노림.
            weights = [80, 20, 0]
        else:
            # 상대가 총알 있음: 공격(50) 또는 방어(50)로 균형 잡음.
            weights = [50, 50, 0]

    # 3. 적 총알이 1개일 때: 균형 잡힌 상태
    else:  # enemy_bullet == 1
        if player_bullet == 0:
            # 상대가 무방비: 공격(60)으로 1점 얻기 시도, 장전(20)으로 다음 턴 준비.
            weights = [60, 20, 20]
        else:
            # 상대가 총알 있음: 방어(50)로 생존 우선, 공격(35)으로 카운터 가능.
            weights = [35, 50, 15]

            # 가중치에 따라 행동 선택
    return random.choices(possible_actions, weights=weights, k=1)[0]


# 플레이어와 적의 행동을 기반으로 HP와 총알을 계산하여 턴을 처리
def process_turn():
    global player_hp, enemy_hp
    global player_bullet, enemy_bullet
    global game_state

    if player_action == "attack":
        player_bullet -= 1

    if enemy_action == "attack":
        enemy_bullet -= 1

    if player_action == "attack" and enemy_action != "defend":
        enemy_hp -= 1

    if enemy_action == "attack" and player_action != "defend":
        player_hp -= 1

    if player_action == "reload":
        player_bullet += 1

    if enemy_action == "reload":
        enemy_bullet += 1

    game_state = "idle"


reset_game_state()
start_screen()

running = True
btn_attack = btn_defend = btn_reload = None

while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # 클릭 처리: can_click이 True이고 대기 상태일 때만 입력 허용
        if event.type == pygame.MOUSEBUTTONDOWN and game_state == "idle" and can_click:
            mx, my = event.pos
            action_taken = False

            if btn_attack.collidepoint(mx, my):
                if player_bullet > 0:
                    player_action = "attack"
                    action_taken = True
                    if sound_shoot:
                        sound_shoot.play()
                else:
                    print("총알 없음!")

            elif btn_defend.collidepoint(mx, my):
                player_action = "defend"
                action_taken = True

            elif btn_reload.collidepoint(mx, my):
                player_action = "reload"
                action_taken = True
                if sound_reload:
                    sound_reload.play()

            if action_taken:
                game_state = "acting"
                can_click = False

                enemy_action = enemy_choose_action()

                if enemy_action == "attack" and sound_shoot:
                    sound_shoot.play()
                elif enemy_action == "reload" and sound_reload:
                    sound_reload.play()

                is_block = (player_action == "defend" and enemy_action == "attack") or \
                           (enemy_action == "defend" and player_action == "attack")

                if is_block and sound_block:
                    sound_block.play()

                draw_screen()
                pygame.display.update()

                # 행동 연출 대기 시간 (0.65초)
                pygame.time.delay(650)

                process_turn()

                # 다음 턴 입력 대기 시간 추가 (0.4초)
                pygame.time.delay(400)
                can_click = True

    # 패배 판정
    if player_hp <= 0:
        pygame.mixer.music.stop()  # 배경음악 멈춤
        screen.fill(BLACK)
        txt = font.render("패배했습니다!", True, RED)
        screen.blit(txt, (350, 300))

        restart_txt = instruction_font.render("다시 시작하려면 클릭하세요", True, WHITE)
        screen.blit(restart_txt, restart_txt.get_rect(center=(WIDTH // 2, 370)))

        pygame.display.update()
        if sound_lose:
            sound_lose.play()

        # 클릭을 기다림
        waiting_for_click = True
        while waiting_for_click:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    waiting_for_click = False
                    running = False
                    break
                if event.type == pygame.MOUSEBUTTONDOWN:
                    reset_game_state()
                    pygame.mixer.music.play(-1)
                    waiting_for_click = False
                    break
            clock.tick(60)
        continue

    # 승리 판정
    if enemy_hp <= 0:
        pygame.mixer.music.stop()  # 배경음악 멈춤
        screen.fill(BLACK)
        txt = font.render("승리했습니다!", True, (0, 255, 0))
        screen.blit(txt, (350, 300))

        restart_txt = instruction_font.render("다시 시작하려면 클릭하세요", True, WHITE)
        screen.blit(restart_txt, restart_txt.get_rect(center=(WIDTH // 2, 370)))

        pygame.display.update()
        if sound_win:
            sound_win.play()

        # 클릭을 기다림
        waiting_for_click = True
        while waiting_for_click:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    waiting_for_click = False
                    running = False
                    break
                if event.type == pygame.MOUSEBUTTONDOWN:
                    reset_game_state()
                    pygame.mixer.music.play(-1)
                    waiting_for_click = False
                    break
            clock.tick(60)
        continue

    draw_screen()
    pygame.display.update()
    clock.tick(60)

pygame.quit()