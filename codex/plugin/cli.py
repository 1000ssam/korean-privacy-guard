"""명령줄로 같은 도구를 부른다.
  python cli.py schema 파일.xlsx
  python cli.py view 파일.xlsx --sheet 2 --link_sheet 1
  python cli.py run 파일.xlsx --code_file 코드.py
  python cli.py write 파일.xlsx --version 판본 --new_column "의견" --items_file 글.json
  python cli.py save_original 파일.xlsx --version 판본 --result 파일_작성본.xlsx"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from stg.service import call

def main():
    for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8')
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('tool', choices=['schema', 'view', 'run', 'write', 'save_original']); p.add_argument('path', nargs='+')
    for k in ('sheet', 'start_row', 'link_sheet', 'timeout'): p.add_argument('--' + k, type=int)
    for k in ('version', 'column', 'new_column', 'append_to', 'result', 'link_path', 'person_column', 'link_person_column', 'code_file', 'items_file'): p.add_argument('--' + k)
    p.add_argument('--columns', help='쉼표로 나눈 열 글자'); p.add_argument('--fill_down', action='store_true', default=None); p.add_argument('--ignore_number', action='store_true', default=None); p.add_argument('--overwrite', action='store_true', default=None)
    a = {k: v for k, v in vars(p.parse_args()).items() if v is not None}; tool, path = a.pop('tool'), a.pop('path')
    if tool == 'run': a['paths'] = path
    else: a['path'] = path[0]
    if 'columns' in a: a['columns'] = a['columns'].split(',')
    for k, t in (('code_file', 'code'), ('items_file', 'items')):
        if k in a:
            s = open(a.pop(k), encoding='utf-8-sig').read(); a[t] = json.loads(s) if t == 'items' else s
    out, bad = call(tool, a); print(json.dumps(out, ensure_ascii=False, indent=1)); sys.exit(1 if bad else 0)

if __name__ == '__main__': main()
