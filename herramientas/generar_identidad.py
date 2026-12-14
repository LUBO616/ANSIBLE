#!/usr/bin/env python3
"""Genera una portada vectorial animada mediante formas y tipografía locales."""
from pathlib import Path
import math
from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
ANCHO, ALTO = 1440, 540
FUENTES = [Path('/usr/share/fonts/truetype/dejavu'), Path('C:/Windows/Fonts')]


def fuente(tamano, negrita=False, mono=False):
    nombres = (['DejaVuSansMono.ttf', 'consola.ttf'] if mono else
               ['DejaVuSans-Bold.ttf', 'arialbd.ttf'] if negrita else ['DejaVuSans.ttf', 'arial.ttf'])
    for carpeta in FUENTES:
        for nombre in nombres:
            if (carpeta / nombre).exists():
                return ImageFont.truetype(str(carpeta / nombre), tamano)
    return ImageFont.load_default(size=tamano)


def cuadro(paso):
    im = Image.new('RGB', (ANCHO, ALTO), '#080a0d')
    d = ImageDraw.Draw(im)
    for x in range(0, ANCHO, 36):
        d.line([(x, 0), (x, ALTO)], fill='#101318')
    for y in range(0, ALTO, 36):
        d.line([(0, y), (ANCHO, y)], fill='#101318')
    d.rectangle((0, 0, 8, ALTO), fill='#ee0000')
    d.line((48, 40, 1392, 40), fill='#342026')
    d.text((52, 60), 'LUBO616  /  PORTAFOLIO DE INGENIERÍA', font=fuente(18, mono=True), fill='#ff575d')
    d.text((46, 126), 'ANSIBLE', font=fuente(92, True), fill='#f4f4f5')
    d.text((49, 224), 'LAB 2.0', font=fuente(92, True), fill='#ee0000')
    d.text((54, 352), 'AUTOMATIZAR. VERIFICAR. RECUPERAR.', font=fuente(19, mono=True), fill='#c7c8ce')
    d.line((54, 403, 703, 403), fill='#3a2228')
    etiquetas = [('20 PROYECTOS', 54), ('DEV → QA', 268), ('EVIDENCIA', 482)]
    for texto, x in etiquetas:
        d.rectangle((x, 431, x + 183, 477), fill='#11151b', outline='#2d3038')
        d.text((x+15, 443), texto, font=fuente(16, mono=True), fill='#dcdee4')
    cx, cy = 1090, 268
    for radio in (165, 190, 219):
        d.ellipse((cx-radio, cy-radio, cx+radio, cy+radio), outline='#352027', width=1)
    for k in range(60):
        t = k*math.pi/30
        r = 219
        d.line((cx+r*math.cos(t),cy+r*math.sin(t),cx+(r+5)*math.cos(t),cy+(r+5)*math.sin(t)), fill='#64404a')
    # Cubo de red: formas abstractas sin representar equipos reales.
    vertices=[(cx-105,cy-60),(cx,cy-120),(cx+105,cy-60),(cx+105,cy+60),(cx,cy+120),(cx-105,cy+60),(cx,cy)]
    aristas=[(0,1),(1,2),(2,3),(3,4),(4,5),(5,0),(0,6),(2,6),(4,6)]
    for a,b in aristas:
        d.line((vertices[a],vertices[b]),fill='#e30018',width=2)
    for k,(x,y) in enumerate(vertices):
        brillo = int(110+100*(math.sin(paso*math.tau+k)+1)/2)
        d.ellipse((x-5,y-5,x+5,y+5),fill=(brillo,30,48))
    a=paso*math.tau-math.pi/2
    x=cx+190*math.cos(a); y=cy+190*math.sin(a)
    d.ellipse((x-5,y-5,x+5,y+5),fill='#ff5965')
    d.rounded_rectangle((cx-58,cy-27,cx+58,cy+27),radius=7,fill='#ee0000')
    d.text((cx-36,cy-14),'AAP',font=fuente(25,True),fill='white')
    for texto,x,y in [('CÓDIGO',826,136),('CONTROL',1243,143),('DEV',836,367),('QA',1260,365)]:
        d.rectangle((x-10,y-10,x+96,y+29),fill='#11151b',outline='#453139')
        d.text((x,y),texto,font=fuente(15,mono=True),fill='#d4cbd0')
    d.text((947,488),'EDICIÓN 2026.12',font=fuente(16,mono=True),fill='#9d8b94')
    return im


def main():
    for p in [RAIZ/'recursos/imagenes', RAIZ/'recursos/animaciones']:
        p.mkdir(parents=True,exist_ok=True)
    cuadros=[cuadro(i/48) for i in range(48)]
    cuadros[0].save(RAIZ/'recursos/imagenes/portada.png',optimize=True)
    cuadros[0].save(RAIZ/'recursos/animaciones/portada.gif',save_all=True,append_images=cuadros[1:],duration=125,loop=0,optimize=True)
    print('Portada estática y animación generadas.')


if __name__=='__main__':
    main()
