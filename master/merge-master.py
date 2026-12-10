#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把 words/master/sources/ 下所有来源的词库合并、去重，生成一份"母词库"
words/master/master.json。以后任何练习直接读这一份即可，不用再翻各个源。

用法：
    python scripts/merge-master.py

加入新词库（升级/合并）：
    1. xlsx 放 words/master/sources/lilinji/（表头：单词/英音/美音/释义）
    2. 富字段 json 放 words/master/sources/word-atlas/（词键字段见下）
    3. 单词\\t释义 的 txt 放 words/ 根目录（游戏现有词库，自动纳入）
    4. 重跑本脚本

合并规则：
    - 去重键 = 小写单词
    - word-atlas 的富字段（音标/例句/CEFR/主题/音频）优先
    - 其余来源补音标、中文释义、教材归属（bank + unit）
    - src 记录每个词来自哪些源，方便追溯
"""
import io, os, re, json, html, zipfile, glob
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = os.path.join(ROOT, 'words', 'master')
SRC = os.path.join(MASTER, 'sources')
OUT = os.path.join(MASTER, 'master.json')


# ---------- 工具 ----------
def norm_ipa(s):
    s = (s or '').strip()
    if not s:
        return ''
    if s.startswith('[') and s.endswith(']'):
        s = '/' + s[1:-1] + '/'
    return s


def pos_and_zh(raw):
    """lilinji 释义 'n. 国家，国土\\nadj. 乡下' -> (['n.','adj.'], ['国家，国土','乡下'])"""
    pos, zh = [], []
    for line in (raw or '').split('\n'):
        line = line.strip()
        if not line:
            continue
        m = re.match(r'^([a-z]+\.)\s*(.*)$', line)
        if m:
            pos.append(m.group(1))
            if m.group(2).strip():
                zh.append(m.group(2).strip())
        else:
            zh.append(line)
    return pos, zh


def push_unique(lst, val):
    if val and val not in lst:
        lst.append(val)


def blank():
    """统一 schema：所有词都带全套字段，缺的留空，以后补齐不用改结构。
    word-atlas 的全部字段都保留（含 fam/syn/ant/note/id），其他来源慢慢补。"""
    return {
        'w': '', 'uk': '', 'us': '', 'pos': [], 'zh': [], 'en': [],
        'ex': [], 'col': [], 'fam': [], 'syn': [], 'ant': [],
        'cefr': '', 'topic': '', 'tip': '', 'note': '', 'id': '',
        'audio': {}, 'img': '', 'thumb': '', 'books': [], 'src': [],
    }


# ---------- 各源解析 ----------
def parse_xlsx(path):
    """读一个 lilinji 风格 xlsx，返回 [(单词, 英音, 美音, 释义)]"""
    z = zipfile.ZipFile(path)
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        s = z.read('xl/sharedStrings.xml').decode('utf8')
        for si in re.findall(r'<si>(.*?)</si>', s, re.S):
            shared.append(html.unescape(''.join(re.findall(r'<t[^>]*>(.*?)</t>', si, re.S))))
    sheet = 'xl/worksheets/sheet1.xml'
    if sheet not in z.namelist():
        return []
    x = z.read(sheet).decode('utf8')
    rows = []
    for r in re.findall(r'<row[^>]*>(.*?)</row>', x, re.S):
        cells = {}
        for c in re.findall(r'<c r="([A-Z]+)\d+"([^>]*)>(.*?)</c>', r, re.S):
            col, attrs, body = c
            t = re.search(r't="([^"]+)"', attrs)
            typ = t.group(1) if t else ''
            val = ''
            if typ == 'inlineStr':
                val = ''.join(re.findall(r'<t[^>]*>(.*?)</t>', body, re.S))
            else:
                m = re.search(r'<v>(.*?)</v>', body, re.S)
                if m:
                    val = m.group(1)
                    if typ == 's':
                        idx = int(val)
                        val = shared[idx] if idx < len(shared) else ''
            cells[col] = html.unescape(val).strip()
        rows.append(cells)
    return [(c.get('A', ''), c.get('B', ''), c.get('C', ''), c.get('D', '')) for c in rows]


def bank_from_file(fn):
    """bsd-7a.xlsx -> bsd-7a；gb1.xlsx -> pep-gb1（旧命名归一）"""
    base = os.path.splitext(os.path.basename(fn))[0]
    if re.fullmatch(r'gb\d', base) or re.fullmatch(r'xb\d', base):
        return 'pep-' + base
    return base


def parse_builtin_txt(words_dir):
    """游戏现有 24 册词库：单词\\t释义 + # unit: 分节"""
    out = []
    for path in sorted(glob.glob(os.path.join(words_dir, '*.txt'))):
        bank = os.path.splitext(os.path.basename(path))[0]
        unit = ''
        for line in io.open(path, encoding='utf8'):
            line = line.rstrip('\n')
            m = re.match(r'^#\s*unit:\s*(.+)$', line.strip(), re.I)
            if m:
                unit = m.group(1).strip()
                continue
            if not line.strip() or line.strip().startswith('#'):
                continue
            parts = line.split('\t', 1)
            w = parts[0].strip()
            zh = parts[1].strip() if len(parts) > 1 else ''
            if w:
                out.append((w, zh, bank, unit))
    return out


# ---------- 合并 ----------
def main():
    merged = OrderedDict()

    def slot(word):
        key = word.strip().lower()
        if not key:
            return None
        if key not in merged:
            d = blank()
            d['w'] = word.strip()
            merged[key] = d
        return merged[key]

    # 1) word-atlas（富字段 + 音频）
    wa_path = os.path.join(SRC, 'word-atlas', 'word-atlas.json')
    ai_path = os.path.join(SRC, 'word-atlas', 'audio-index.json')
    audio_idx = {}
    if os.path.exists(ai_path):
        audio_idx = json.load(io.open(ai_path, encoding='utf8'))
    if os.path.exists(wa_path):
        atlas = json.load(io.open(wa_path, encoding='utf8'))
        for item in atlas:
            d = slot(item.get('w', ''))
            if not d:
                continue
            d['uk'] = norm_ipa(item.get('uk'))
            d['us'] = norm_ipa(item.get('us'))
            d['cefr'] = item.get('cefr', '') or ''
            d['topic'] = item.get('topic', '') or ''
            d['tip'] = item.get('tip', '') or ''
            for s in item.get('senses', []):
                push_unique(d['pos'], (s.get('pos') or '').strip())
                if s.get('zh'):
                    push_unique(d['zh'], s['zh'].strip())
                if s.get('en'):
                    push_unique(d['en'], s['en'].strip())
            for e in item.get('ex', []):
                if e.get('en'):
                    push_unique(d['ex'], {'en': e['en'].strip(), 'zh': (e.get('zh') or '').strip()})
            for c in item.get('col', []):
                push_unique(d['col'], c)
            for f in item.get('fam', []):
                push_unique(d['fam'], f)
            for s in item.get('syn', []):
                push_unique(d['syn'], s)
            for a in item.get('ant', []):
                push_unique(d['ant'], a)
            d['note'] = item.get('note', '') or ''
            d['id'] = item.get('id', '') or ''
            key = item.get('w', '').lower()
            if key in audio_idx:
                d['audio'] = dict(audio_idx[key])
            # 插图：word-atlas 每词都有 img/thumb 两张 webp，这里只存路径，
            # 拼 meta.audioBase（同一个 jsDelivr 前缀）即得完整 URL，不下载图片
            aid = item.get('id', '') or key
            d['img'] = 'public/atlas/img/%s.webp' % aid
            d['thumb'] = 'public/atlas/thumb/%s.webp' % aid
            d['src'].append('word-atlas')
        print('word-atlas:', len(atlas), '词')

    # 2) lilinji 教材 xlsx（音标 + 教材归属）
    lily_count = 0
    for path in sorted(glob.glob(os.path.join(SRC, 'lilinji', '*.xlsx'))):
        bank = bank_from_file(path)
        for w, uk, us, zh_raw in parse_xlsx(path):
            if w.lower() in ('单词', 'word') or not w:
                continue
            d = slot(w)
            if not d:
                continue
            if not d['uk']:
                d['uk'] = norm_ipa(uk)
            if not d['us']:
                d['us'] = norm_ipa(us)
            pos, zhs = pos_and_zh(zh_raw)
            for p in pos:
                push_unique(d['pos'], p)
            for z in zhs:
                push_unique(d['zh'], z)
            push_unique(d['books'], {'bank': bank, 'unit': ''})
            if 'lilinji' not in d['src']:
                d['src'].append('lilinji')
            lily_count += 1
    print('lilinji xlsx:', lily_count, '行')

    # 3) 游戏现有 24 册（教材归属 + 单元）
    builtin = parse_builtin_txt(os.path.join(ROOT, 'words'))
    for w, zh, bank, unit in builtin:
        d = slot(w)
        if not d:
            continue
        push_unique(d['books'], {'bank': bank, 'unit': unit})
        if zh:
            for z in zh.split('\n'):
                push_unique(d['zh'], z.strip())
        if 'builtin' not in d['src']:
            d['src'].append('builtin')
    print('builtin txt:', len(builtin), '行')

    # 同一册只留一条：把它的多个单元并进 units[]，去掉空单元占位
    for d in merged.values():
        by_bank = OrderedDict()
        for b in d.get('books', []):
            bank, unit = b['bank'], b.get('unit', '')
            by_bank.setdefault(bank, [])
            if unit:
                push_unique(by_bank[bank], unit)
        d['books'] = [{'bank': bank, 'units': units} for bank, units in by_bank.items()]

    # 统一 schema：空字段保留（不删），以后补齐不用改结构；只去掉 w 为空的脏数据
    for key in [k for k, d in merged.items() if not d.get('w')]:
        del merged[key]

    meta = {
        'note': '母词库：两个原始库 + 游戏现有词库合并去重。由 scripts/merge-master.py 生成，别手改。',
        'dedupKey': 'lowercase word',
        'sources': {
            'word-atlas': 'designfuchen/word-atlas (CC BY 4.0)，富字段 + us/uk/ex 音频',
            'lilinji': 'lilinji/English，教材词表（单词/英音/美音/释义）',
            'builtin': 'words/*.txt 游戏现有 24 册',
        },
        'audioBase': 'https://cdn.jsdelivr.net/gh/designfuchen/word-atlas@main/',
        'totalWords': len(merged),
        'withAudio': sum(1 for d in merged.values() if d.get('audio')),
        'withBooks': sum(1 for d in merged.values() if d.get('books')),
    }
    payload = {'meta': meta, 'words': list(merged.values())}
    with io.open(OUT, 'w', encoding='utf8') as f:
        json.dump(payload, f, ensure_ascii=False, separators=(',', ':'))
    size = os.path.getsize(OUT) / 1024.0
    print('输出:', OUT, '|', meta['totalWords'], '词 | 带音频', meta['withAudio'],
          '| 带教材归属', meta['withBooks'], '| %.0f KB' % size)


if __name__ == '__main__':
    main()
