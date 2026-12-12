"""Shared typography and output location for the Toronto print proofs."""
from pathlib import Path
from functools import lru_cache
from PIL import ImageFont

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'proofs'
PAPER='#eeeae0'
INK='#242e32'
MUTED='#53666a'
DARK='#14232f'
SKY='#9ed0d0'
GOLD='#f5c27d'
LINE='#b9b9aa'

@lru_cache(None)
def font(size, style='body'):
    choices={
        'title':('/System/Library/Fonts/Supplemental/Baskerville.ttc',0),
        'body':('/System/Library/Fonts/Avenir Next.ttc',7),
        'bold':('/System/Library/Fonts/Avenir Next.ttc',2),
        'mono':('/System/Library/Fonts/Monaco.ttf',0),
    }
    name, index=choices[style]
    try: return ImageFont.truetype(name,size,index=index)
    except OSError: return ImageFont.load_default(size=size)
