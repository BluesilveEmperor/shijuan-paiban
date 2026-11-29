#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""build.py — 试卷编译入口（Python 版，替代 build_zhuanti_zhoukan.bat / run_build.bat）

两种模式：

1) 模板模式（专题/周测多版本）：
   python scripts/build.py --work <输出目录> --name <文件名前缀> --type <zhuanti|zhoukan> [--version all|student|teacher|onepage]
   例：python scripts/build.py --work . --name week5_math --type zhoukan
   行为：编译 templates/<prefix>_<version>.tex，把 PDF 拷成 <work>/<name>_<version>.pdf

2) 母本模式（任意含 .tex 的文件夹）：
   python scripts/build.py                      # 编译当前目录全部 *.tex
   python scripts/build.py a.tex b.tex          # 只编指定文件
   python scripts/build.py --times 3            # 连编次数（默认 2；有目录/交叉引用时用 3）
   python scripts/build.py --no-bar             # 关进度条
   python scripts/build.py --keep-build         # 保留 _build/ 与 .log 排查

工程细节（与母本 build.py 一致）：
    * xelatex 自动探测：PATH → 各盘 TeX Live → MiKTeX → Linux/macOS，不假设固定盘符/年份
    * 中间产物统一写到 _build/（-output-directory），不污染源目录；PDF 回拷
    * 每个 .tex 连编 N 次（lastpage 页码、目录、交叉引用才准）
    * 统计 log 中 "!" 错误行与 Overfull \\hbox 条数，失败打印前几条并保留 log
    * rich / tqdm 彩色进度条，均未安装则纯文本（输出重定向时自动关闭）
    * 全部成功退出码 0，有失败 1
"""
import glob
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEMPLATES = os.path.join(ROOT, 'templates')
VERSIONS = ('student', 'teacher', 'onepage')

try:
    from rich.table import Column
    from rich.console import Console
    from rich.progress import (
        BarColumn, MofNCompleteColumn, Progress, SpinnerColumn,
        TaskProgressColumn, TextColumn, TimeElapsedColumn, TimeRemainingColumn,
    )
except ImportError:
    Progress = None

try:
    from tqdm import tqdm
except ImportError:
    tqdm = None


# --------------------------------------------------------------- 进度条
class _RichBar:
    """pip 同款彩色进度条。"""

    def __init__(self, total=0, disable=False):
        self.console = Console(highlight=False)
        self.progress = Progress(
            SpinnerColumn(style="cyan"),
            TextColumn("{task.description}", style="cyan", markup=False,
                       table_column=Column(no_wrap=True, overflow="ellipsis", max_width=34)),
            BarColumn(bar_width=None),
            TaskProgressColumn(),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            TimeRemainingColumn(),
            console=self.console,
            disable=disable,
        )
        self.task = self.progress.add_task("准备编译", total=total)
        self.progress.start()

    def set_description_str(self, desc):
        self.progress.update(self.task, description=desc)

    def write(self, s, **_k):
        self.console.print(s, markup=False, highlight=False, soft_wrap=True)

    def update(self, n=1):
        self.progress.advance(self.task, n)

    def close(self):
        self.progress.stop()


class _PlainBar:
    def __init__(self, total=0, **_):
        self.total = total

    def set_description_str(self, *_a, **_k):
        pass

    def update(self, n=1):
        pass

    def write(self, s, **_k):
        print(s, flush=True)

    def close(self):
        pass


def make_bar(total, no_bar=False):
    if Progress is not None:
        return _RichBar(total=total, disable=(no_bar or not sys.stdout.isatty()))
    if tqdm is not None:
        return tqdm(total=total, ncols=90, dynamic_ncols=True, file=sys.stdout,
                    disable=(True if no_bar else None), colour="magenta", ascii=" ━",
                    bar_format="{desc}  {percentage:3.0f}%|{bar}| {n_fmt}/{total_fmt} "
                               "[{elapsed}<{remaining}]")
    return None


# --------------------------------------------------------------- 编译引擎
def find_xelatex():
    for name in ("xelatex", "xelatex.exe"):
        p = shutil.which(name)
        if p:
            return p
    for pat in (r"?:\texlive\*\bin\windows\xelatex.exe",
                r"?:\texlive\*\bin\xelatex.exe",
                r"?:\Program Files\MiKTeX\miktex\bin\x64\xelatex.exe",
                r"?:\Program Files*\MiKTeX*\miktex\bin*\xelatex.exe",
                r"/usr/local/texlive/*/bin/*/xelatex",
                r"/usr/bin/xelatex",
                r"/Library/TeX/texbin/xelatex"):
        hits = sorted(glob.glob(pat))
        if hits:
            return hits[-1]
    return None


def analyze_log(log_path):
    """返回 (错误行列表, Overfull 明细列表)。"""
    errors, overfull = [], []
    if not os.path.exists(log_path):
        return errors, overfull
    lines = open(log_path, encoding='utf-8', errors='replace').read().split('\n')
    for i, ln in enumerate(lines):
        if ln.startswith('!'):
            errors.append(ln.rstrip())
        elif ln.startswith('Overfull \\hbox'):
            ctx = ''
            for j in range(i + 1, min(i + 4, len(lines))):
                t = lines[j].strip()
                if t.startswith('|'):
                    ctx = t.lstrip('| ').strip()
                    break
            overfull.append((ln.strip(), ctx))
    return errors, overfull


def pdf_pages(pdf):
    if not os.path.exists(pdf):
        return 0
    try:
        out = subprocess.run(['pdfinfo', '-enc', 'UTF-8', pdf], capture_output=True,
                             text=True, encoding='utf-8', errors='replace').stdout
    except Exception:                                        # noqa: BLE001
        return 0
    m = re.search(r'Pages:\s+(\d+)', out)
    return int(m.group(1)) if m else 0


def compile_one(xelatex, tex, times=2, keep_build=False):
    """编译单个 .tex；返回 dict(ok, pdf, pages, errors, overfull)。"""
    tex = os.path.abspath(tex)
    workdir = os.path.dirname(tex)
    stem = os.path.splitext(os.path.basename(tex))[0]
    build_dir = os.path.join(workdir, '_build')
    os.makedirs(build_dir, exist_ok=True)

    rc = 1
    for _ in range(times):
        proc = subprocess.run(
            [xelatex, '-interaction=nonstopmode', '-halt-on-error',
             '-output-directory=' + os.path.basename(build_dir),
             os.path.basename(tex)],
            cwd=workdir, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        rc = proc.returncode
        if rc != 0:
            break

    errors, overfull = analyze_log(os.path.join(build_dir, stem + '.log'))
    src_pdf = os.path.join(build_dir, stem + '.pdf')
    ok = rc == 0 and os.path.exists(src_pdf)
    pdf = os.path.join(workdir, stem + '.pdf')
    pages = 0
    if ok:
        shutil.copyfile(src_pdf, pdf)
        pages = pdf_pages(pdf)
    if not keep_build and ok and not errors:
        # 只清本次编译产生的中间文件，不动同目录其它 .aux/.log（可能是有意保留的）
        shutil.rmtree(build_dir, ignore_errors=True)
        for ext in ('.aux', '.log', '.out', '.toc'):
            f = os.path.join(workdir, stem + ext)
            if os.path.exists(f):
                try:
                    os.remove(f)
                except OSError:
                    pass
    return {'ok': ok and not errors, 'pdf': pdf if ok else None,
            'pages': pages, 'errors': errors, 'overfull': overfull}


# --------------------------------------------------------------- 模式一：模板
def build_templates(work, name, typ, version, times, keep_build, no_bar):
    if typ not in ('zhuanti', 'zhoukan'):
        print('[ERROR] --type 只能是 zhuanti 或 zhoukan')
        return 1
    versions = list(VERSIONS) if version in (None, 'all') else [version]
    for v in versions:
        if v not in VERSIONS:
            print('[ERROR] --version 只能是 all/student/teacher/onepage')
            return 1
    texs = [os.path.join(TEMPLATES, '%s_%s.tex' % (typ, v)) for v in versions]
    missing = [t for t in texs if not os.path.exists(t)]
    if missing:
        print('[ERROR] 模板不存在：%s' % ', '.join(os.path.basename(m) for m in missing))
        return 1
    os.makedirs(work, exist_ok=True)

    xelatex = find_xelatex()
    if not xelatex:
        print('[ERROR] 未找到 xelatex，请安装 TeX Live 或 MiKTeX 并加入 PATH')
        return 1
    print('[OK] xelatex: %s' % xelatex)
    print('编译 %s（%s，版本 %s）' % (name, typ, ','.join(versions)))

    bad = 0
    bar = make_bar(len(texs), no_bar=no_bar) or _PlainBar(total=len(texs))
    for tex, v in zip(texs, versions):
        bar.set_description_str('编译 %s_%s' % (typ, v))
        r = compile_one(xelatex, tex, times=times, keep_build=keep_build)
        if r['ok']:
            out = os.path.join(work, '%s_%s.pdf' % (name, v))
            shutil.copyfile(r['pdf'], out)
            bar.write('  [OK]   %-24s %3d 页 -> %s' % ('%s_%s' % (typ, v), r['pages'], out))
        else:
            bad += 1
            bar.write('  [FAIL] %s_%s' % (typ, v))
            for e in r['errors'][:4]:
                bar.write('         %s' % e)
            for line, ctx in r['overfull'][:2]:
                bar.write('         %s' % (ctx or line))
        bar.update(1)
    bar.close()
    print('\n完成：%d/%d 成功%s' % (len(texs) - bad, len(texs),
                                  '，%d 个失败' % bad if bad else ''))
    return 0 if bad == 0 else 1


# --------------------------------------------------------------- 模式二：母本
def build_free(texs, times, keep_build, no_bar):
    xelatex = find_xelatex()
    if not xelatex:
        print('[ERROR] 未找到 xelatex，请安装 TeX Live 或 MiKTeX 并加入 PATH')
        return 1
    print('[OK] xelatex: %s' % xelatex)

    bad, failed = 0, []
    bar = make_bar(len(texs), no_bar=no_bar) or _PlainBar(total=len(texs))
    for tex in texs:
        nm = os.path.basename(tex)
        bar.set_description_str('编译 ' + (nm if len(nm) <= 30 else nm[:27] + '…'))
        r = compile_one(xelatex, tex, times=times, keep_build=keep_build)
        if r['ok']:
            bar.write('  [OK]   %-30s %3d 页' % (nm, r['pages']))
        else:
            bad += 1
            failed.append(nm)
            bar.write('  [FAIL] %s' % nm)
            for e in r['errors'][:4]:
                bar.write('         %s' % e)
            for line, ctx in r['overfull'][:2]:
                bar.write('         %s' % (ctx or line))
        bar.update(1)
    bar.close()
    print('\n完成：%d/%d 成功%s' % (len(texs) - bad, len(texs),
                                  '，%d 个失败' % bad if bad else ''))
    if failed:
        print('失败清单：')
        for n in failed:
            print('  -', n)
    return 0 if bad == 0 else 1


def main(argv):
    opts = {'work': None, 'name': None, 'type': None, 'version': None,
            'times': 2, 'keep_build': False, 'no_bar': False}
    files = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ('--work', '--name', '--type', '--version', '--times'):
            if i + 1 >= len(argv):
                print('[ERROR] %s 需要一个参数' % a)
                return 1
            key = a.lstrip('-')
            opts[key] = argv[i + 1] if key != 'times' else int(argv[i + 1])
            i += 2
            continue
        if a == '--keep-build':
            opts['keep_build'] = True
        elif a == '--no-bar':
            opts['no_bar'] = True
        elif a.startswith('--'):
            print('[WARN] 忽略未知参数 %s' % a)
        else:
            files.append(a)
        i += 1

    if opts['work'] or opts['type']:
        if not (opts['work'] and opts['name'] and opts['type']):
            print('[ERROR] 模板模式需要 --work/--name/--type 三个参数')
            return 1
        return build_templates(opts['work'], opts['name'], opts['type'], opts['version'],
                               opts['times'], opts['keep_build'], opts['no_bar'])

    if not files:
        files = sorted(glob.glob(os.path.join(os.getcwd(), '*.tex')))
        if not files:
            print('[WARN] 当前目录没有 .tex 文件')
            return 0
    return build_free(values_exist(files), opts['times'],
                      opts['keep_build'], opts['no_bar'])


def values_exist(files):
    out = []
    for f in files:
        if os.path.exists(f):
            out.append(os.path.abspath(f))
        else:
            print('[WARN] 文件不存在，跳过：%s' % f)
    return out


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
