"""SFC SRW3 bounded hit-resolution model. No game data embedded."""
def rng_step(words,pointer):
    if len(words)!=64 or pointer not in range(0,128,2):raise ValueError('Expected 64 words and an even byte offset 0..126')
    if any(not 0<=v<=65535 for v in words):raise ValueError('Expected u16 words')
    out=list(words);raw=words[((pointer-0x6e)&0x7e)//2]^words[((pointer-0x30)&0x7e)//2]
    out[pointer//2]=raw
    return raw,(pointer+2)&0x7e,out

def resolve(raw_word,adjusted_hit):
    if not 0<=raw_word<=65535 or not 0<=adjusted_hit<=255:raise ValueError('Expected u16 raw RNG and u8 adjusted hit')
    return raw_word%100<adjusted_hit
