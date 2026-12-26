"""Small Kitty prompts using the current KamikazeOS terminal palette."""
import getpass
import json
import os
import tempfile
import time
import warnings

def clean(value):
    return ''.join(ch for ch in str(value) if ch.isprintable())

def header(title):
    print('\033[2J\033[H\n  \033[1;36mK /   K A M I K A Z E    \033[0m'+clean(title))
    print('  \033[90m'+'─'*50+'\033[0m\n')

def ask(label,default=''):
    hint='  \033[36m['+clean(default)+']\033[0m' if default else ''
    return input('  '+label+hint+'  \033[1;36m❯ \033[0m').strip() or default

def hidden(label,default=''):
    with warnings.catch_warnings():
        warnings.simplefilter('error',getpass.GetPassWarning)
        try:
            hint=' [saved]' if default else ''
            return getpass.getpass('  '+label+hint+' (hidden) ❯ ').strip() or default
        except getpass.GetPassWarning:raise ValueError('A private terminal is required.') from None

def secret():
    with warnings.catch_warnings():
        warnings.simplefilter('error',getpass.GetPassWarning)
        try:return getpass.getpass('  Token secret  ❯ ').strip()
        except getpass.GetPassWarning:raise ValueError('A private terminal is required.') from None

def write(path,data):
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as f:
        json.dump(data,f,indent=2)
    os.replace(f.name,path)

def run(fn):
    try:
        try:
            result=fn()
            if result:
                print('\n  \033[1;32m✓\033[0m  '+clean(result),flush=True)
                time.sleep(.8)
        except (ValueError,OSError) as exc:
            print('\n  \033[1;31m!\033[0m  '+clean(exc or '')[:180])
            input('  Enter to close ')
            return 1
    except (KeyboardInterrupt,EOFError):
        print('\n  Cancelled.')
    return 0
