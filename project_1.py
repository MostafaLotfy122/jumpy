import pygame
import random
import os
from pygame import mixer 
from spritesheet import SpriteSheet
from enemy import Enemy

# Initialize pygame
mixer.init()
pygame.init()

# Game window dimensions
SCREEN_WIDTH = 400
SCREEN_HEIGHT = 600

# Create game window 
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
pygame.display.set_caption('jumpy')

# Set frame rate 
clock = pygame.time.Clock()
FPS = 60

# Load music and sounds 
pygame.mixer.music.load('assets/music.mp3')
pygame.mixer.music.set_volume(0.6)
pygame.mixer.music.play(-1, 0.0)
jump_fx = pygame.mixer.Sound('assets/jump.mp3')
jump_fx.set_volume(0.5)
death_fx = pygame.mixer.Sound('assets/death.mp3')
death_fx.set_volume(0.5)

# Game variables 
SCROLL_THRESH = 200
GRAVITY = 1
MAX_PLATFORMS = 10
scroll = 0
bg_scroll = 0
game_over = False
score = 0
fade_counter = 0
MOVING_PLATFORM_SCORE = 1000 

# High score
if os.path.exists('score.txt'):
    with open('score.txt', 'r') as file:
        high_score = int(file.read())
else:
    high_score = 0

# Define colors 
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
PANEL = (153, 217, 234)
RED = (255, 0, 0)
YELLOW = (255, 255, 0)

# Define font
font_small = pygame.font.SysFont('Lucida Sans', 20)
font_big = pygame.font.SysFont('Lucida Sans', 24)
font_huge = pygame.font.SysFont('Lucida Sans', 48, bold=True)

# Load image 
bg_image = pygame.image.load('assets/background.png').convert_alpha()
jumpy_image = pygame.image.load('assets/frog1.png').convert()
platform_image = pygame.image.load('assets/wood.png').convert()
# Bird spritesheet
bird_sheet_img = pygame.image.load('assets/bird.png').convert_alpha()
bird_sheet = SpriteSheet(bird_sheet_img)

# Background of the jumpy image transparent 
jumpy_image.set_colorkey((255, 255, 255))
platform_image.set_colorkey((255, 255, 255))

# Function for outputting text onto the screen with optional outline
def draw_text(text, font, text_col, x, y, outline=False):
    if outline:
        # Draw black outline first
        offsets = [(-1, -1), (-1, 1), (1, -1), (1, 1)]
        for dx, dy in offsets:
            outline_img = font.render(text, True, BLACK)
            screen.blit(outline_img, (x + dx, y + dy))
    
    img = font.render(text, True, text_col)
    screen.blit(img, (x, y))

# Function for drawing info panel
def draw_panel():
    pygame.draw.rect(screen, PANEL, (0, 0, SCREEN_WIDTH, 30))
    pygame.draw.line(screen, WHITE, (0, 30), (SCREEN_WIDTH, 30), 2)
    draw_text('SCORE: ' + str(score), font_small, WHITE, 0, 0)

# Function for drawing the background
def draw_bg(bg_scroll):
    screen.blit(bg_image, (0, 0 + scroll))
    screen.blit(bg_image, (0, -600 + scroll))

# Player class
class Player():
    def __init__(self, x, y):
        self.image = pygame.transform.scale(jumpy_image, (65, 65))
        self.width = 35
        self.height = 50
        self.rect = pygame.Rect(0, 0, self.width, self.height)
        self.rect.center = (x, y)
        self.vel_y = 0
        self.flip = False

    def move(self):
        # Reset variables
        scroll = 0
        dx = 0
        dy = 0 

        # Process keypresses
        key = pygame.key.get_pressed()
        if key[pygame.K_a] or key[pygame.K_LEFT]:
            dx -= 10
            self.flip = True
        if key[pygame.K_d] or key[pygame.K_RIGHT]:
            dx += 10
            self.flip = False

        # Gravity 
        self.vel_y += GRAVITY
        dy += self.vel_y

        # Ensure player does not move out of the screen 
        if self.rect.left + dx < 0:
            dx -= self.rect.left
        if self.rect.right + dx > SCREEN_WIDTH:
            dx = SCREEN_WIDTH - self.rect.right

        # Check collision with platforms 
        for platform in platform_group:
           if platform.rect.colliderect(self.rect.x, self.rect.y + dy, self.width, self.height):
               # Check if above platform 
               if self.rect.bottom < platform.rect.centery:
                   if self.vel_y > 0:
                       self.rect.bottom = platform.rect.top 
                       dy = 0
                       self.vel_y = -20
                       jump_fx.play()

        # Scroll only when the player is moving UP
        if self.rect.top <= SCROLL_THRESH and self.vel_y < 0:
            scroll = -dy

        # Update rect position 
        self.rect.x += dx
        self.rect.y += dy + scroll

        # Update mask
        self.mask = pygame.mask.from_surface(self.image)

        return scroll

    def draw(self):
        screen.blit(pygame.transform.flip(self.image, self.flip, False), (self.rect.x - 12, self.rect.y - 5))

class Platform(pygame.sprite.Sprite):
    def __init__(self, x, y, width, moving):
        pygame.sprite.Sprite.__init__(self)
        self.image = pygame.transform.scale(platform_image, (width, 40))
        self.moving = moving
        self.move_counter = random.randint(0, 50)
        self.direction = random.choice([-1, 1])
        self.speed = random.randint(1, 2)
        self.rect = self.image.get_rect()
        self.rect.x = x
        self.rect.y = y

    def update(self, scroll):
        # Moving platform side to side if it is a moving platform
        if self.moving == True:
            self.move_counter += 1
            self.rect.x += self.direction * self.speed

        # Change platform direction if it has moved fully
        if self.move_counter >= 100 or self.rect.left < 0 or self.rect.right > SCREEN_WIDTH:
            self.direction *= -1
            self.move_counter = 0

        # Update platform's vertical position
        self.rect.y += scroll

        # Check if platform has gone off the screen
        if self.rect.top > SCREEN_HEIGHT:
            self.kill()

# Player instance
jumpy = Player(SCREEN_WIDTH // 2, SCREEN_HEIGHT - 150)

# Create sprite groups 
platform_group = pygame.sprite.Group()
enemy_group = pygame.sprite.Group()

# Create starting platform
platform = Platform(SCREEN_WIDTH // 2 - 50, SCREEN_HEIGHT - 50, 100, False)
platform_group.add(platform)

# Store the last frame before game over
last_game_frame = None

# Game loop 
run = True
while run:
    clock.tick(FPS)
    
    if not game_over:
        scroll = jumpy.move()
        
        # Draw background
        bg_scroll += scroll
        if bg_scroll >= 600:
            bg_scroll = 0
        draw_bg(bg_scroll)
        
        # Generate platforms
        if len(platform_group) < MAX_PLATFORMS:
            p_w = random.randint(40, 60)
            p_x = random.randint(0, SCREEN_WIDTH - p_w)
            p_y = platform.rect.y - random.randint(80, 120)
            p_type = random.randint(1, 2)
            
            # Moving platforms appear after score > 1000
            if p_type == 1 and score > MOVING_PLATFORM_SCORE:
                p_moving = True
            else:
                p_moving = False

            platform = Platform(p_x, p_y, p_w, p_moving)
            platform_group.add(platform)

        # Update platforms
        platform_group.update(scroll)

        # Generate enemies
        if len(enemy_group) == 0:
            enemy = Enemy(SCREEN_WIDTH, 100, bird_sheet, 1.5)
            enemy_group.add(enemy)

        # Update enemies
        enemy_group.update(scroll, SCREEN_WIDTH)

        # Update score
        if scroll > 0:
            score += scroll
        
        # Draw line at previous high score
        pygame.draw.line(screen, WHITE, (0, score - high_score + SCROLL_THRESH), 
                        (SCREEN_WIDTH, score - high_score + SCROLL_THRESH), 3)
        draw_text('HIGH SCORE', font_small, WHITE, SCREEN_WIDTH - 130, score - high_score + SCROLL_THRESH)
        
        # Draw moving platform indicator when approaching threshold
        if score > MOVING_PLATFORM_SCORE - 200 and score <= MOVING_PLATFORM_SCORE:
            # Warning text when close to moving platforms
            draw_text('MOVING PLATFORMS SOON!', font_small, YELLOW, 
                     SCREEN_WIDTH//2 - 100, 50, outline=True)
        
        # Draw sprites 
        platform_group.draw(screen)
        enemy_group.draw(screen)
        jumpy.draw()
        
        # Draw panel
        draw_panel()

        # Save the current frame before game over
        last_game_frame = screen.copy()

        # Check game over
        if jumpy.rect.top > SCREEN_HEIGHT:
            game_over = True
            death_fx.play()
        
        # Check for collision with enemies 
        if pygame.sprite.spritecollide(jumpy, enemy_group, False):
            if pygame.sprite.spritecollide(jumpy, enemy_group, False, pygame.sprite.collide_mask):
                game_over = True
                death_fx.play()
    
    # GAME OVER SCREEN
    else:
        # Draw the last game frame as background
        if last_game_frame:
            screen.blit(last_game_frame, (0, 0))
        
        # Draw semi-transparent overlay (lighter so game is visible)
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 100))  # Black with 40% opacity (lighter)
        screen.blit(overlay, (0, 0))
        
        # Draw game over text with outlines for better visibility
        draw_text('GAME OVER!', font_huge, RED, SCREEN_WIDTH//2 - 140, SCREEN_HEIGHT//2 - 80, outline=True)
        draw_text(f'SCORE: {score}', font_big, YELLOW, SCREEN_WIDTH//2 - 70, SCREEN_HEIGHT//2 - 10, outline=True)
        draw_text('HIGH SCORE: ' + str(high_score), font_big, WHITE, SCREEN_WIDTH//2 - 90, SCREEN_HEIGHT//2 + 30, outline=True)
        draw_text('PRESS SPACE TO PLAY AGAIN', font_small, WHITE, SCREEN_WIDTH//2 - 150, SCREEN_HEIGHT//2 + 80, outline=True)
        
        # Update high score
        if score > high_score:
            high_score = score
            with open('score.txt', 'w') as file:
                file.write(str(high_score))

        key = pygame.key.get_pressed()
        if key[pygame.K_SPACE]:
            # Reset variables
            game_over = False
            score = 0
            scroll = 0
            fade_counter = 0
            last_game_frame = None
            
            # Reposition jumpy
            jumpy.rect.center = (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 150)
            
            # Reset enemies 
            enemy_group.empty()
            
            # Reset platforms
            platform_group.empty()
            
            # Create starting platform
            platform = Platform(SCREEN_WIDTH // 2 - 50, SCREEN_HEIGHT - 50, 100, False)
            platform_group.add(platform)

    # Event handler
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            # Update high score
            if score > high_score:
                high_score = score
                with open('score.txt', 'w') as file:
                    file.write(str(high_score))
            run = False

    # Update display window 
    pygame.display.update()

pygame.quit()