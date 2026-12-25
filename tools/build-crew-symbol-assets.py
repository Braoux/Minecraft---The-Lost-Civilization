"""Generate four original low-resolution crew role symbols (Pillow).
Local author assets only, no game UI/resource pack, external textures,
font files, network, player data, status badges or role assignment.
"""
import argparse, hashlib
from pathlib import Path
from PIL import Image, ImageDraw

SIZE=32
INK=(34,43,47,255)
DARK=(61,87,86,255)
LIGHT=(197,215,201,255)
METAL=(151,164,151,255)
GOLD=(214,170,92,255)
BRIGHT=(243,219,159,255)
COPPER=(153,104,75,255)
BLUE=(108,160,169,255)
SKY=(191,223,220,255)
CLEAR=(0,0,0,0)

def square(d,coords,fill,outline=None):
    d.rectangle(coords,fill=fill,outline=outline)
def polygon(d,points,fill,outline=None):
    d.polygon(points,fill=fill,outline=outline)

def pilot():
    # A two-grip yoke, unique silhouette with open space and central shaft.
    im=Image.new("RGBA",(SIZE,SIZE),CLEAR);d=ImageDraw.Draw(im)
    polygon(d,[(4,9),(9,9),(11,15),(21,15),(23,9),(28,9),(30,12),(30,17),(25,23),(19,23),(19,28),(13,28),(13,23),(7,23),(2,17),(2,12)],INK)
    polygon(d,[(5,11),(8,11),(10,17),(22,17),(24,11),(27,11),(28,13),(28,17),(24,21),(18,21),(18,26),(14,26),(14,21),(8,21),(4,17),(4,13)],GOLD)
    square(d,(5,12,7,15),BRIGHT);square(d,(25,12,27,15),BRIGHT)
    polygon(d,[(8,20),(12,20),(14,22),(14,26),(17,26),(17,22),(20,20),(24,20),(23,21),(18,21),(18,26),(14,26),(14,21),(8,21)],COPPER)
    square(d,(13,17,18,19),LIGHT,INK)
    square(d,(15,18,16,18),DARK)
    return im

def machines():
    # A toothed mechanical coupling, not a copied gear sprite.
    im=Image.new("RGBA",(SIZE,SIZE),CLEAR);d=ImageDraw.Draw(im)
    pts=[(12,2),(19,2),(19,6),(23,7),(26,4),(30,8),(27,12),(29,15),(32-2,15),(30,22),(26,22),(24,25),(27,28),(22,30),(19,27),(15,28),(15,30),(9,30),(9,26),(5,24),(2,26),(0+1,21),(4,18),(3,14),(1,14),(1,8),(6,8),(8,5),(12,6)]
    polygon(d,pts,INK)
    polygon(d,[(13,4),(17,4),(17,7),(23,9),(26,6),(28,8),(25,12),(27,17),(28,17),(28,20),(25,20),(22,25),(24,27),(22,28),(19,25),(13,27),(13,28),(11,28),(11,25),(5,22),(3,23),(3,21),(6,18),(5,12),(3,12),(3,10),(7,10),(9,7),(13,8)],METAL)
    d.ellipse((6,6,25,25),fill=INK)
    d.ellipse((8,8,23,23),fill=DARK)
    d.ellipse((11,11,20,20),fill=LIGHT,outline=INK)
    square(d,(14,14,17,17),INK)
    # Highlight top-right couple without conveying status.
    polygon(d,[(12,9),(16,8),(20,9),(22,12),(21,13),(19,11),(15,10),(12,11)],LIGHT)
    return im

def navigation():
    # Open sextant-like bearing arc and pointer; no compass heading asserted.
    im=Image.new("RGBA",(SIZE,SIZE),CLEAR);d=ImageDraw.Draw(im)
    polygon(d,[(6,2),(25,2),(30,7),(30,25),(25,30),(6,30),(1,25),(1,7)],INK)
    polygon(d,[(7,4),(24,4),(28,8),(28,24),(24,28),(7,28),(3,24),(3,8)],DARK)
    d.ellipse((6,6,25,25),fill=INK,outline=SKY)
    d.ellipse((8,8,23,23),fill=(43,66,72,255))
    for x,y in [(15,6),(16,6),(15,25),(16,25),(6,15),(6,16),(25,15),(25,16)]:
        d.point((x,y),fill=LIGHT)
    polygon(d,[(21,9),(19,19),(10,23),(13,14)],INK)
    polygon(d,[(21,9),(19,18),(14,16),(13,14)],BRIGHT)
    polygon(d,[(19,18),(10,23),(14,16)],COPPER)
    square(d,(15,15,16,16),INK)
    return im

def operations():
    # An open-plan strapped crate, no implication of content or fullness.
    im=Image.new("RGBA",(SIZE,SIZE),CLEAR);d=ImageDraw.Draw(im)
    polygon(d,[(4,7),(16,2),(28,7),(30,11),(30,24),(16,30),(2,24),(2,11)],INK)
    polygon(d,[(5,8),(16,4),(27,8),(27,10),(16,15),(5,10)],GOLD)
    polygon(d,[(4,13),(15,17),(15,27),(4,23)],COPPER)
    polygon(d,[(17,17),(28,13),(28,23),(17,27)],(111,82,60,255))
    polygon(d,[(7,9),(16,5),(18,6),(9,10),(20,15),(18,16),(7,11)],BRIGHT)
    polygon(d,[(13,5),(16,4),(24,8),(27,10),(24,11),(21,9)],LIGHT)
    polygon(d,[(8,14),(10,15),(10,25),(8,24)],LIGHT)
    polygon(d,[(22,15),(24,14),(24,25),(22,26)],METAL)
    polygon(d,[(14,17),(17,17),(17,27),(16,28),(15,27),(15,17)],INK)
    return im

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fresh_directory',type=Path)
    p=parser.parse_args().fresh_directory.absolute()
    if p.parent.resolve(strict=True)!=p.parent or p.exists() or p.is_symlink():
        raise ValueError('fresh private directory required')
    p.mkdir(mode=0o700)
    for name,make in (("role_pilot",pilot),("role_machines",machines),("role_navigation",navigation),("role_operations",operations)):
        target=p/(name+".png")
        with target.open("xb") as f:make().save(f,format="PNG")
        target.chmod(0o600)
        print(name,hashlib.sha256(target.read_bytes()).hexdigest())

if __name__=="__main__":
    main()
