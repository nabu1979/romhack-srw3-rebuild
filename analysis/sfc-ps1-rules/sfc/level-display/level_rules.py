"""Selected SFC level bridge and Amuro growth, reusing the verified ROM model."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from sfc_rules import load_rom,cpu_to_rom,U16,pilot_growth

def display_level(raw_level):
    """Two-column level UI domain; 0 is a synthetic edge, not a playability claim."""
    if not isinstance(raw_level,int) or not 0<=raw_level<=99:raise ValueError('Only unflagged two-digit level domain 0..99 checked')
    return raw_level

def decimal_queue(raw_level):
    digits=str(display_level(raw_level)).encode('ascii')
    return bytes([len(digits)])+digits

def level_glyph_stream(raw_level):
    digits=str(display_level(raw_level)).encode('ascii')
    return bytes([0])*(2-len(digits))+digits

def amuro_stats(d,raw_level):
    display_level(raw_level);off=cpu_to_rom(0x040000|U16(d,0x20006));desc=U16(d,off+0xb)
    fields=[('control',0,0xd,12),('accuracy',1,0xe,9),('attack',2,0xf,6),('reaction',3,0x10,3),('sp',4,0x11,0)]
    return {name:pilot_growth(d,d[off+pos],group,(desc>>shift)&7,raw_level)for name,group,pos,shift in fields}
