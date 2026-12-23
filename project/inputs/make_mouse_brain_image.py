# make_mouse_brain_image.py <CerebroNexus-data> <out.jpg> : H&E picture of the same section
import sys
from PIL import Image

im = Image.open(sys.argv[1] + "/visium-mouse_brain/source/Anterior_1/spatial/tissue_hires_image.png").convert(
    "RGB"
)
im.save(sys.argv[2], quality=92)
