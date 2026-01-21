import os
from PIL import Image, ImageDraw, ImageFont
import matplotlib.pyplot as plt
import re

def combine_tiles(directory = '.', zoom_level=1):
    output_path="combined_zoom_%d.png"%zoom_level
    pattern = re.compile(r"tile-(\d+)-(\d+)-(\d+)\.png")
    tiles = []

    # Scan and collect matching tiles
    for filename in os.listdir(directory):
        match = pattern.match(filename)
        if match:
            x, y, z = map(int, match.groups())
            if z == zoom_level:
                tiles.append((x, y, os.path.join(directory, filename)))

    if not tiles:
        print("No tiles found for zoom level", zoom_level)
        return

    # Determine grid size
    max_x = max(tile[0] for tile in tiles)
    max_y = max(tile[1] for tile in tiles)
    print(max_x+1, max_y+1)
    # Open one tile to get tile size
    sample_tile = Image.open(tiles[0][2])
    tile_width, tile_height = sample_tile.size

    # Create the final image
    final_image = Image.new("RGB", ((max_x + 1) * tile_width, (max_y + 1) * tile_height))

    try:
        font = ImageFont.truetype("arial.ttf", 14)
    except IOError:
        font = ImageFont.load_default()
        
    # Paste each tile into the correct location
    for x, y, path in tiles:
        tile_img = Image.open(path)
        draw = ImageDraw.Draw(tile_img)
        #draw.text((5, 5), path[path.rfind('\\')+1:-4], fill="red", font=font, stroke_width=1, stroke_fill="black")
        final_image.paste(tile_img, (x * tile_width, y * tile_height))

    # Save the final image
    final_image.save(output_path)
    print(f"Saved combined image to {output_path}")

    # Show the result
    plt.imshow(final_image)
    plt.axis("off")
    plt.title(f"Zoom Level {zoom_level}")
    plt.show()

# Example usage
combine_tiles(zoom_level=4)
