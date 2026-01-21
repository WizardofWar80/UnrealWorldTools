import pygame
import sys
import csv
from pathlib import Path
import numpy as np

FULL_IMAGE = 0
zoom_level = 4
FOG = 1

TILES_PATH = 'e:\\SteamLibrary\\steamapps\\common\\UnRealWorld\\FREYA\\tiles\\'
IMAGE_PATH = 'e:\\SteamLibrary\\steamapps\\common\\UnRealWorld\\FREYA\\combined_zoom_%d.png'%zoom_level
fow_path = 'e:\\SteamLibrary\\steamapps\\common\\UnRealWorld\\FREYA\\fog_of_war.csv'

map_tiles = [2730, 2048]

tiles_sizes = [[0,0],[1.125,1.25], [2.25,2.5],[4.5,5],[9,10],[18,20]]

# Zoom level 5:
# tile size: 18x20
# 108 x 80
# 25 x 25 map tiles

# 108 * 512 = 55296
# 80 * 512 = 40960
# whole map: 55296 x 40960
# 25 map coordinates per img_tile
# 108 * 25 = 3072 X-coordinates
# 80 * 25 = 2048 Y-coordinates

# Zoom level 4:
# 54 x 40 images
# tile size: 9x10
# whole map: 27648 x 20480 pixels

# Zoom level 3:
# 27 x 20 images
# tile size: 4.5 x 5
# whole map: 13824 x 10240 pixels

# Zoom level 2:
# 13 x 10 images
# tile size: 2.25 x 2.5
# whole map: 6656 x 5120 pixels
# it should be 6912, but the right side of the map is missing
# 2958 tiles wide


# Zoom level 1:
# 6 x 5 images
# tile size: 1.125 x 1.25
# whole map: 3071 x 2560 pixels
# it should be 3456, but the right side of the map is missing
# 2730 tiles wide
# 2048 tiles tall

def WorldCoord2ImgPixel(x_world, y_world, zoom):
  pixel_x = x_world * tiles_sizes[zoom][0]
  pixel_y = y_world * tiles_sizes[zoom][1]

  return (pixel_x, pixel_y)

def WorldCoord2Chunk(world_x, world_y, zoom):
  chunk_x = world_x * tiles_sizes[zoom][0] / 512
  chunk_y = world_y * tiles_sizes[zoom][1] / 512

  return chunk_x, chunk_y

def Chunk2WorldCoord(chunk_x, chunk_y, zoom):
  world_x = chunk_x * 512 / tiles_sizes[zoom][0]
  world_y = chunk_y * 512 / tiles_sizes[zoom][1]

  return world_x, world_y

def Chunk2ImgPixel(chunk_x, chunk_y, zoom):
  pixel_x = chunk_x*512
  pixel_y = chunk_y*512

  return pixel_x, pixel_y

settlements = [ [1904,1140],
                [1905,1139],
                [1906,1138],
                [1907,1137],
                [1908,1136],
                [1909,1135],
                [1910,1134],
                [1911,1133],
                [1912,1132],
                [1913,1131],
                [1914,1130],
                [1915,1129],
                [1916,1128],
                [1909,1155],
               ]
# a=0
# settlements = [ [a+0,a+0],
#                 [a+1,a+1],
#                 [a+2,a+2],
#                 [a+3,a+3],
#                 [a+4,a+4],
#                 [a+5,a+5],
#                 [a+6,a+6],
#                 [a+7,a+7],
#                 [a+8,a+8],
#                 [a+9,a+9],
#                 [a+10,a+10]

#                ]


WINDOW_WIDTH = 550
WINDOW_HEIGHT = 500

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 1000

TARGET_COORD = (1902, 1124)
#TARGET_COORD = (a+20, a+20)
CIRCLE_RADIUS = 10
CIRCLE_COLOR = (255, 0, 0)

PAN_BUTTON = 3  # right mouse button

# find the right tile_image:
chunk_x_frac, chunk_y_frac = WorldCoord2Chunk(TARGET_COORD[0], TARGET_COORD[1], zoom_level)

chunk_anchor = (0,0)
world_anchor = (0,0)

chunk_x = int(chunk_x_frac)
chunk_y = int(chunk_y_frac)

x_perc = chunk_x_frac - chunk_x
y_perc = chunk_y_frac - chunk_y

print ('tile-%d-%d-%d.png'%(chunk_x,chunk_y, zoom_level))
if not FULL_IMAGE:

  neighbor = []
  if x_perc <= 0.5:
    x_neighbor = chunk_x-1
  else:
    x_neighbor = chunk_x+1
  if y_perc <= 0.5:
    y_neighbor = chunk_y-1
  else:
    y_neighbor = chunk_y+1

  tile_files = {}
  tile_files['topleft']  = 'tile-%d-%d-%d.png'%(min(chunk_x, x_neighbor),min(chunk_y, y_neighbor),zoom_level)
  tile_files['topright'] = 'tile-%d-%d-%d.png'%(max(chunk_x, x_neighbor),min(chunk_y, y_neighbor),zoom_level)
  tile_files['botleft']  = 'tile-%d-%d-%d.png'%(min(chunk_x, x_neighbor),max(chunk_y, y_neighbor),zoom_level)
  tile_files['botright'] = 'tile-%d-%d-%d.png'%(max(chunk_x, x_neighbor),max(chunk_y, y_neighbor),zoom_level)

  chunk_anchor = [min(chunk_x, x_neighbor), min(chunk_y, y_neighbor)]
  wa_x, wa_y = Chunk2WorldCoord(chunk_anchor[0], chunk_anchor[1], zoom_level)
  world_anchor = ((wa_x), (wa_y))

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

if FULL_IMAGE:
  image = pygame.image.load(IMAGE_PATH).convert_alpha()
  img_w, img_h = image.get_size()
else:
  img_w, img_h = (2*512, 2*512)
  combined_surf = pygame.Surface((img_w, img_h), pygame.SRCALPHA)
  chunk_surfaces = {}
  for key, filename in tile_files.items():
    chunk_surfaces[key] = pygame.image.load(TILES_PATH+filename).convert_alpha()

if FOG:
  fow = set()
  if Path(fow_path).exists():
    with open(fow_path) as cf:
      reader = csv.reader(cf)
      next(reader)

      for x, y in reader:
        x_coord = int(x)
        y_coord = int(y)
        # x_coord is 1900, tile_x on zoom level 3 is 16
        #fog_tile_x, fog_tile_y = WorldCoord2TileNumber(x_coord, y_coord)
        local_x_coord = x_coord-world_anchor[0]
        local_y_coord = y_coord-world_anchor[1]
        #if (fog_tile_x >= min(tile_x, x_neighbor) and fog_tile_x < max(tile_x, x_neighbor) ):
        #  if (fog_tile_y >= min(tile_y, y_neighbor) and fog_tile_y < max(tile_y, y_neighbor) ):
        if (local_x_coord >= 0) and (local_x_coord < 2*512/tiles_sizes[zoom_level][0]):
          if (local_y_coord >= 0) and (local_y_coord < 2*512/tiles_sizes[zoom_level][1]):
            fow.add((local_x_coord, local_y_coord))


  fog = np.full((img_h, img_w), 255, dtype=np.uint8)

  radius = int(10 * tiles_sizes[zoom_level][0])
  radius_sq = radius * radius

  for gx, gy in fow:
      cx = int((gx) * tiles_sizes[zoom_level][0])
      cy = int((gy) * tiles_sizes[zoom_level][1])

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
TARGET_COORD_zoom = (tiles_sizes[zoom_level][0]*(TARGET_COORD[0] - world_anchor[0]), tiles_sizes[zoom_level][1]*(TARGET_COORD[1]- world_anchor[1]))

camera_x = TARGET_COORD_zoom[0] - WINDOW_WIDTH // 2
camera_y = TARGET_COORD_zoom[1] - WINDOW_HEIGHT // 2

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
      for [x,y] in settlements:
        screen_x = tiles_sizes[zoom_level][0] * (x) - camera_x
        screen_y = tiles_sizes[zoom_level][1] * (y) - camera_y
        pygame.draw.rect(
              screen,
              CIRCLE_COLOR,
              (int(screen_x), int(screen_y), tiles_sizes[zoom_level][0], tiles_sizes[zoom_level][1]),
              2)
        # World -> screen transform
        screen_x = TARGET_COORD_zoom[0] - camera_x
        screen_y = TARGET_COORD_zoom[1] - camera_y

        if 0 <= screen_x <= WINDOW_WIDTH and 0 <= screen_y <= WINDOW_HEIGHT:
            pygame.draw.circle(
                screen,
                CIRCLE_COLOR,
                (int(screen_x), int(screen_y)),
                CIRCLE_RADIUS,
                2
            )
    else:
      combined_surf.blit(chunk_surfaces['topleft'], (0, 0))
      combined_surf.blit(chunk_surfaces['topright'], (512, 0))
      combined_surf.blit(chunk_surfaces['botleft'], (0, 512))
      combined_surf.blit(chunk_surfaces['botright'], (512, 512))
      for [x,y] in settlements:
        screen_x = tiles_sizes[zoom_level][0] * (x-world_anchor[0])
        screen_y = tiles_sizes[zoom_level][1] * (y-world_anchor[1])
        pygame.draw.rect(
              combined_surf,
              CIRCLE_COLOR,
              (int(screen_x), int(screen_y), tiles_sizes[zoom_level][0], tiles_sizes[zoom_level][1]),
              1)
      screen.blit(combined_surf, (0, 0), src_rect)
    if (FOG):
      screen.blit(fog_surf, (0, 0), src_rect)



    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()