"""Join colorized text without cursor movement or partial line wrapping."""
import re
import sys
import unicodedata

def width(line):
    plain = re.sub(r'\x1b\[[0-9;:]*m', '', line)
    return sum(0 if unicodedata.combining(ch) else 2 if unicodedata.east_asian_width(ch) in 'WF' else 1 for ch in plain)

def layout(sprite, stats, columns):
    art, info = sprite.splitlines(), stats.splitlines()
    left = max(map(width,art),default=0)
    if left+4+max(map(width,info),default=0) >= columns:
        return sprite+'\033[0m\n'+stats
    height = max(len(art),len(info))
    info = ['']*((height-len(info))//2)+info
    lines=[]
    for i in range(height):
        row = art[i] if i<len(art) else ''
        detail = info[i] if i<len(info) else ''
        lines.append(row+'\033[0m'+' '*(left+4-width(row))+detail)
    return '\n'.join(lines)

if __name__=='__main__':
    sprite,stats=sys.stdin.read().split('\0',1)
    print(layout(sprite,stats,int(sys.argv[1])))
