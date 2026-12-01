#imports
#pygame
import pygame
from sympy import false
from config_paths import asset_file
#world generation
import world_generation_settings
#character creator
import character_creator
import world_load_settings

#variables
#main game running variable
running = True

#color constants

STEEL = (55, 59, 64)
BLACK = (0,0,0)
RED = (255, 0, 0)
LIGHT_RED = (255, 102, 102)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
BLUE = (0, 0, 255)
CHARCOAL = (30, 30, 35)

#start screen
pygame.init()

#set screen to full screen and get size
screen = pygame.display.set_mode((0,0),pygame.NOFRAME)
screen_width, screen_height = screen.get_size()
ui_scale = min(screen_width / 1920, screen_height / 1080)

#set up display screen
#fontsizes
title_font = pygame.font.SysFont("arial", max(1, round(192 * ui_scale)), bold=True)
button_font = pygame.font.SysFont("arial", max(1, round(64 * ui_scale)))
character_button_font = pygame.font.SysFont("arial", max(1, round(36 * ui_scale)))


#create Buttons
btn_w, btn_h = round(280 * ui_scale), round(80 * ui_scale)
#center buttons to the right side of the screen
btn_x = (screen_width - btn_w) - round(100 * ui_scale)

#vertical spaceing of buttons
start_y = round(440 * ui_scale)
load_y = round(630 * ui_scale)
settings_y = round(740 * ui_scale)
quit_y = round(850 * ui_scale)

#create button interactions
start_rect = pygame.Rect(btn_x, start_y, btn_w, btn_h)
load_rect = pygame.Rect(btn_x, load_y, btn_w, btn_h)
settings_rect = pygame.Rect(btn_x, settings_y, btn_w, btn_h)
quit_rect = pygame.Rect(btn_x, quit_y, btn_w, btn_h)

background_image = pygame.image.load(str(asset_file("G-Sugar_Beet.jpg"))).convert()
background_image = pygame.transform.scale(background_image, (screen_width, screen_height))
#size the character button to fit its label with some padding
cc_text_w, cc_text_h = character_button_font.size("Create Character")
cc_w = max(round(280 * ui_scale), cc_text_w + round(40 * ui_scale))
cc_h = max(round(60 * ui_scale), cc_text_h + round(20 * ui_scale))
cc_x = (screen_width - cc_w)//2
cc_y = quit_y + round(80 * ui_scale)
create_character_rect = pygame.Rect(cc_x, cc_y, cc_w, cc_h)

#track hover state of buttons
start_hover = False
load_hover = False
settings_hover = False
quit_hover = False

def draw_start():
    #draw screen
    screen.blit(background_image, (0, 0))

    #draw buttons 
    pygame.draw.rect(screen, DARK_GRAY, start_rect)
    start_text = button_font.render("Start", True, GRAY)
    pygame.draw.rect(screen, DARK_GRAY, load_rect)
    load_text = button_font.render("Load", True, GRAY)
    pygame.draw.rect(screen, DARK_GRAY, settings_rect)
    settings_text = button_font.render("Settings", True, GRAY)
    pygame.draw.rect(screen, RED, quit_rect)
    quit_text = button_font.render("Quit Game", True, GRAY)

    #draw title
    title_surface = title_font.render("CircuitWorks", True, STEEL)
    title_rect = title_surface.get_rect(center = (screen_width //2, round(150 * ui_scale)))
    screen.blit(title_surface, title_rect)

#draw screen
screen.blit(background_image, (0, 0))

#draw buttons 
pygame.draw.rect(screen, DARK_GRAY, start_rect)
start_text = button_font.render("Start", True, GRAY)
pygame.draw.rect(screen, DARK_GRAY, load_rect)
load_text = button_font.render("Load", True, GRAY)
pygame.draw.rect(screen, DARK_GRAY, settings_rect)
settings_text = button_font.render("Settings", True, GRAY)
pygame.draw.rect(screen, RED, quit_rect)
quit_text = button_font.render("Quit Game", True, GRAY)

#draw title
title_surface = title_font.render("CircuitWorks", True, STEEL)
title_rect = title_surface.get_rect(center = (screen_width //2, round(150 * ui_scale)))
screen.blit(title_surface, title_rect)


#mainloop
while running == True:

    #track mouse
    mouse_pos = pygame.mouse.get_pos()

    #listens for input
    for event in pygame.event.get():
        #if click x end loop
        if event.type == pygame.QUIT:
            running = False

        #if click any button
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                #if click start button
                if start_rect.collidepoint(mouse_pos):
                    world_generation_settings.start(screen)
                    draw_start()

                if load_rect.collidepoint(mouse_pos):
                    world_load_settings.start(screen)
                    draw_start()

                #if click quit button
                if quit_rect.collidepoint(mouse_pos):
                    running = False

                #if click create character button
                if create_character_rect.collidepoint(mouse_pos):
                    character_creator.start(screen, create_character_rect)
                    draw_start()



    #game logic


    #draw buttons
    #start
    #if hover over start
    if start_rect.collidepoint(mouse_pos):
        # Brighter when hovered
        pygame.draw.rect(screen, BLUE, start_rect)
        # Change text color to White
        start_text = button_font.render("Start", True, WHITE)
        start_hover = True
    #otherwise normal color
    elif start_hover:
        pygame.draw.rect(screen, DARK_GRAY, start_rect)
        start_text = button_font.render("Start", True, GRAY)
        start_hover = False
    screen.blit(start_text, start_text.get_rect(center=start_rect.center))

    #load
    if load_rect.collidepoint(mouse_pos):
        pygame.draw.rect(screen, BLUE, load_rect)
        load_text = button_font.render("Load", True, WHITE)
        load_hover = True
    elif load_hover:
        pygame.draw.rect(screen, DARK_GRAY, load_rect)
        load_text = button_font.render("Load", True, GRAY)
        load_hover = False
    screen.blit(load_text, load_text.get_rect(center=load_rect.center))

    #settings
    if settings_rect.collidepoint(mouse_pos):
        pygame.draw.rect(screen, BLUE, settings_rect)
        settings_text = button_font.render("Settings", True, WHITE)
        settings_hover = True
    elif settings_hover:
        pygame.draw.rect(screen, DARK_GRAY, settings_rect)
        settings_text = button_font.render("Settings", True, GRAY)
        settings_hover = False
    screen.blit(settings_text, settings_text.get_rect(center=settings_rect.center))

    #Quit
    #if hover over quit button
    if quit_rect.collidepoint(mouse_pos):
            # Brighter when hovered
            pygame.draw.rect(screen, LIGHT_RED, quit_rect)
            # Change text color to White
            quit_text = button_font.render("Quit Game", True, WHITE)
            quit_hover = True
            
        #otherwise normal color
    elif quit_hover:
            pygame.draw.rect(screen, RED, quit_rect)
            quit_text = button_font.render("Quit Game", True, GRAY)
            quit_hover = False
            
    screen.blit(quit_text, quit_text.get_rect(center=quit_rect.center))

    #Create Character
    #if hover over create character button
    if create_character_rect.collidepoint(mouse_pos):
        # Brighter when hovered
        pygame.draw.rect(screen, BLUE, create_character_rect)
        create_character_text = character_button_font.render("Create Character", True, WHITE)
    #otherwise normal color
    else:
        pygame.draw.rect(screen, DARK_GRAY, create_character_rect)
        create_character_text = character_button_font.render("Create Character", True, GRAY)
    screen.blit(create_character_text, create_character_text.get_rect(center=create_character_rect.center))



    #update display
    pygame.display.flip()