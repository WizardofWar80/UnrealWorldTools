import pygame
import sys
import csv
from pathlib import Path
import numpy as np

FULL_IMAGE = 0
zoom_level = 3

TILES_PATH = 'e:\\SteamLibrary\\steamapps\\common\\UnRealWorld\\FREYA\\tiles\\'
IMAGE_PATH = 'e:\\SteamLibrary\\steamapps\\common\\UnRealWorld\\FREYA\\combined_zoom_%d.png'%zoom_level
fow_path = 'e:\\SteamLibrary\\steamapps\\common\\UnRealWorld\\FREYA\\fog_of_war.csv'

tile_size = 32
coordinate_offsets =(242,287)

zoom_scale = [0,1,2,4,8,16]
# Zoom level 5:
# 108 x 80
# 25 x 25 map tiles

# 108 * 512 = 55296
# 80 * 512 = 40960
# 25 map coordinates per img_tile
# 108 * 25 = 2700 X-coordinates
# 80 * 25 = 2000 Y-coordinates

# Zoom level 2:
# 13 x 10
# 13 x 10 map tiles

# 13 * 512 = 6656
# 10 * 512 = 5120
# 25 map coordinates per img_tile
# 108 * 25 = 2700 X-coordinates
# 80 * 25 = 2000 Y-coordinates

# Zoom level 1:
# 6 x 5

# Zoom level 2:
# 13 x 10

# Zoom level 3:
# 27 x 20

# Zoom level 4:
# 54 x 40

# Zoom level 5:
# 108 x 80

def WorldCoord2TileNumber(x_world, y_world):
  x = x_world/512*zoom_scale[zoom_level]
  y = y_world/512*zoom_scale[zoom_level]

  return x,y

def TileNumber2WorldCoord2(x_tile, y_tile):
  x = x_tile*512/zoom_scale[zoom_level]
  y = y_tile*512/zoom_scale[zoom_level]

  return x,y

WINDOW_WIDTH = 400
WINDOW_HEIGHT = 300

TARGET_POINT = (1927+coordinate_offsets[0], 1148+coordinate_offsets[1])
CIRCLE_RADIUS = 10
CIRCLE_COLOR = (255, 0, 0)

PAN_BUTTON = 3  # right mouse button

# find the right tile_image:
tile_x_frac, tile_y_frac = WorldCoord2TileNumber(TARGET_POINT[0], TARGET_POINT[1])

tile_anchor = (0,0)
world_anchor = (0,0)

if not FULL_IMAGE:
  tile_x = int(tile_x_frac)
  tile_y = int(tile_y_frac)

  x_perc = tile_x_frac - tile_x
  y_perc = tile_y_frac - tile_y

  print ('tile-%d-%d-%d.png'%(tile_x,tile_y,zoom_level))

  neighbor = []
  if x_perc <= 0.5:
    x_neighbor = tile_x-1
  else:
    x_neighbor = tile_x+1
  if y_perc <= 0.5:
    y_neighbor = tile_y-1
  else:
    y_neighbor = tile_y+1

  tile_files = {}
  tile_files['topleft']  = 'tile-%d-%d-%d.png'%(min(tile_x, x_neighbor),min(tile_y, y_neighbor),zoom_level)
  tile_files['topright'] = 'tile-%d-%d-%d.png'%(max(tile_x, x_neighbor),min(tile_y, y_neighbor),zoom_level)
  tile_files['botleft']  = 'tile-%d-%d-%d.png'%(min(tile_x, x_neighbor),max(tile_y, y_neighbor),zoom_level)
  tile_files['botright'] = 'tile-%d-%d-%d.png'%(max(tile_x, x_neighbor),max(tile_y, y_neighbor),zoom_level)

  tile_anchor = [min(tile_x, x_neighbor), min(tile_y, y_neighbor)]
  wa_x, wa_y = TileNumber2WorldCoord2(tile_anchor[0], tile_anchor[1])
  world_anchor = (wa_x, wa_y)

# -------------------------------------------------
# Init
# -------------------------------------------------
pygame.init()
screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Large Image Camera View")

clock = pygame.time.Clock()

# -------------------------------------------------
# Load image
# -------------------------------------------------
factor = zoom_scale[zoom_level]

if FULL_IMAGE:
  image = pygame.image.load(IMAGE_PATH).convert_alpha()
  img_w, img_h = image.get_size()
else:
  img_w, img_h = (2*512, 2*512)
  combined_surf = pygame.Surface((img_w, img_h), pygame.SRCALPHA)
  tile_surfaces = {}
  for key, filename in tile_files.items():
      tile_surfaces[key] = pygame.image.load(TILES_PATH+filename).convert_alpha()

fow = set()
if Path(fow_path).exists():
  with open(fow_path) as cf:
    reader = csv.reader(cf)
    next(reader)

    for x, y in reader:
      x_coord = int(x)+coordinate_offsets[0]
      y_coord = int(y)+coordinate_offsets[1]
      # x_coord is 1900, tile_x on zoom level 3 is 16
      #fog_tile_x, fog_tile_y = WorldCoord2TileNumber(x_coord, y_coord)
      local_x_coord = x_coord-world_anchor[0]
      local_y_coord = y_coord-world_anchor[1]
      #if (fog_tile_x >= min(tile_x, x_neighbor) and fog_tile_x < max(tile_x, x_neighbor) ):
      #  if (fog_tile_y >= min(tile_y, y_neighbor) and fog_tile_y < max(tile_y, y_neighbor) ):
      if (local_x_coord >= 0) and (local_x_coord < 2*tile_size*factor):
        if (local_y_coord >= 0) and (local_y_coord < 2*tile_size*factor):
          fow.add((local_x_coord, local_y_coord))


fog = np.full((img_h, img_w), 255, dtype=np.uint8)

radius = 20 * factor
radius_sq = radius * radius

for gx, gy in fow:
    cx = int((gx) * factor)
    cy = int((gy) * factor)

    x0 = max(0, cx - radius)
    x1 = min(img_w, cx + radius + 1)
    y0 = max(0, cy - radius)
    y1 = min(img_h, cy + radius + 1)

    yy, xx = np.ogrid[y0:y1, x0:x1]

    mask = (xx - cx) ** 2 + (yy - cy) ** 2 <= radius_sq
    fog[y0:y1, x0:x1][mask] = 0

fog_surf = pygame.Surface((img_w, img_h), pygame.SRCALPHA)

fog_surf.fill((0, 0, 0, 255))  # fully hidden

alpha_array = pygame.surfarray.pixels_alpha(fog_surf)
alpha_array[:] = fog.T
del alpha_array

# -------------------------------------------------
# Camera state
# -------------------------------------------------
TARGET_POINT_zoom = (factor*(TARGET_POINT[0] - world_anchor[0]), factor*(TARGET_POINT[1]- world_anchor[1]))

camera_x = TARGET_POINT_zoom[0] - WINDOW_WIDTH // 2
camera_y = TARGET_POINT_zoom[1] - WINDOW_HEIGHT // 2

dragging = False
last_mouse = (0, 0)

def clamp_camera():
    global camera_x, camera_y
    camera_x = max(0, min(camera_x, img_w - WINDOW_WIDTH))
    camera_y = max(0, min(camera_y, img_h - WINDOW_HEIGHT))

clamp_camera()

# -------------------------------------------------
# Main loop
# -------------------------------------------------
running = True
while running:
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == PAN_BUTTON:
                dragging = True
                last_mouse = event.pos

        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == PAN_BUTTON:
                dragging = False

        elif event.type == pygame.MOUSEMOTION and dragging:
            mx, my = event.pos
            lx, ly = last_mouse

            camera_x += lx - mx
            camera_y += ly - my

            clamp_camera()
            last_mouse = event.pos

    # -------------------------------------------------
    # Create camera rectangle
    # -------------------------------------------------
    src_rect = pygame.Rect(
        int(camera_x),
        int(camera_y),
        WINDOW_WIDTH,
        WINDOW_HEIGHT
    )

    # Clamp rectangle safely
    src_rect.clamp_ip(pygame.Rect(0, 0, img_w, img_h))

    # -------------------------------------------------
    # Draw
    # -------------------------------------------------
    screen.fill((0, 0, 0))

    # Blit visible area
    if FULL_IMAGE:
      screen.blit(image, (0, 0), src_rect)
    else:
      combined_surf.blit(tile_surfaces['topleft'], (0, 0))
      combined_surf.blit(tile_surfaces['topright'], (512, 0))
      combined_surf.blit(tile_surfaces['botleft'], (0, 512))
      combined_surf.blit(tile_surfaces['botright'], (512, 512))
      screen.blit(combined_surf, (0, 0), src_rect)
    screen.blit(fog_surf, (0, 0), src_rect)

    # World -> screen transform
    screen_x = TARGET_POINT_zoom[0] - camera_x
    screen_y = TARGET_POINT_zoom[1] - camera_y

    if 0 <= screen_x <= WINDOW_WIDTH and 0 <= screen_y <= WINDOW_HEIGHT:
        pygame.draw.circle(
            screen,
            CIRCLE_COLOR,
            (int(screen_x), int(screen_y)),
            CIRCLE_RADIUS,
            2
        )

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()