"""Deterministic checks for the detailed weekly edition; no network or publishing."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET

REVIEW_ITEMS = {'priority', 'weekly_specificity', 'reader_consequence',
                'facts_and_scope', 'visual_meaning', 'language'}


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def check(xml_path, records, mapping, protected=None, review=None, delivery=False):
    errors, warnings = [], []

    def error(code, location, fix):
        errors.append(dict(code=code, location=location, fix=fix))

    def warn(code, location, fix):
        warnings.append(dict(code=code, location=location, fix=fix))

    try:
        root = ET.fromstring('<root>' + Path(xml_path).read_text(encoding='utf-8') + '</root>')
    except (ET.ParseError, OSError) as exc:
        return dict(status='failed', errors=[dict(code='XML', location=str(xml_path),
                    fix=str(exc))], warnings=[])
    text = ''.join(root.itertext())
    if len(list(root.iter('title'))) != 1:
        error('TITLE', 'document', '保留且只保留一个title。')
    sections, current, headings = {}, '(首屏)', []
    sections[current] = []
    for node in root:
        if node.tag == 'h1':
            current = ''.join(node.itertext()).strip()
            headings.append(current)
            sections.setdefault(current, [])
        sections[current].append(node)
    if len(set(headings)) != len(headings):
        error('DUPLICATE_HEADING', 'h1', '为重复章节使用唯一标题。')
    if not headings:
        error('NO_SECTION', 'document', '使用h1标识主要章节。')
    previous = 0
    for node in root:
        if re.fullmatch(r'h[1-6]', node.tag):
            level = int(node.tag[1])
            if level > previous + 1:
                error('HEADING_LEVEL', ''.join(node.itertext()), '不要跳过标题层级。')
            previous = level

    section_urls, all_urls = {}, set()
    for section, nodes in sections.items():
        urls = set()
        for node in nodes:
            for a in node.iter('a'):
                href, anchor = a.get('href', '').strip(), ''.join(a.itertext()).strip()
                parsed = urlsplit(href)
                if parsed.scheme not in ('http', 'https') or not parsed.netloc:
                    error('LINK_URL', section, f'补全有效http(s)来源：{href!r}')
                if not anchor or re.fullmatch(r'(链接|来源)\s*\d+|https?://\S+', anchor):
                    error('LINK_ANCHOR', section, '锚文本改为对应事件、产品、数据或观点短语。')
                urls.add(unquote(href))
        section_urls[section] = urls
        all_urls.update(urls)

    for key in sorted(set(records) - set(mapping)):
        error('MISSING_RECORD', key, '为原条目添加正文去向，不以合并为由漏项。')
    for key in sorted(set(mapping) - set(records)):
        error('UNKNOWN_RECORD', key, '删除无底稿的映射，或先补充有来源的事实记录。')
    for key, record in records.items():
        if key not in mapping:
            continue
        entry = mapping[key]
        section = entry.get('section')
        if section not in sections:
            error('RECORD_SECTION', key, '映射到实际存在的h1章节。')
        if record.get('signal') not in ('🔴', '🟡') or entry.get('signal') != record.get('signal'):
            error('RECORD_SIGNAL', key, '保留底稿逐项影响等级；合并后的等级另行展示。')
        if not entry.get('treatment'):
            error('RECORD_TREATMENT', key, '记录主文或补充等编辑待遇。')
        urls = [record.get('url', ''), *record.get('extraUrls', [])]
        for url in urls:
            if not url or unquote(url) not in all_urls:
                error('MISSING_SOURCE', key, f'把来源挂到相应主张：{url}')
        if record.get('url') and unquote(record['url']) not in section_urls.get(section, set()):
            error('SOURCE_SECTION', key, '将该条主来源放进映射章节，不能仅在别处出现。')

    for phrase in ('详情链接', '原飞书文档', '🔴 高影响', '🟡 中影响', '<!-- news-id:',
                   '周末补充', '补读', '补充源', '飞书补充'):
        if phrase in text or phrase in Path(xml_path).read_text(encoding='utf-8'):
            error('EDITORIAL_LEAK', phrase, '删除编辑与汇总过程痕迹；来源改为正文短语超链接。')
    for section, nodes in sections.items():
        for node in nodes:
            if node.tag not in ('p', 'ul', 'ol', 'callout'):
                continue
            content = ''.join(node.itertext())
            for phrase in ('值得关注', '这也提醒我们', '进入新阶段', '本质上', '反馈开始参与'):
                if phrase in content:
                    warn('LANGUAGE_REVIEW', section, f'检查“{phrase}”是否增加意思；勿机械替换。')
            if len(content) > 650 and node.tag == 'p':
                warn('LONG_PARAGRAPH', section, '该自然段超650字，检查手机阅读；不是硬性字数配额。')

    images = list(root.iter('img'))
    for image in images:
        src = image.get('src') or image.get('path', '')
        caption = image.get('caption', '').strip()
        if not src:
            error('IMAGE_SRC', 'img', '补充图片路径或已上传资源token。')
            continue
        if not caption:
            warn('IMAGE_CAPTION', src, '补充说明读者应看什么；是否准确须人工判断。')
        if src.startswith(('http://', 'https://')):
            warn('REMOTE_IMAGE', src, '远程可达性与云端渲染需交付回查。')
        elif image.get('path') or src.startswith(('/', './', '../')):
            if src.startswith('@'):
                path = Path(src[1:]).resolve()
            else:
                path = Path(src) if Path(src).is_absolute() else Path(xml_path).parent / src
            if not path.is_file():
                error('IMAGE_MISSING', src, '修复本地图片路径。')
            elif path.suffix.lower() == '.png':
                header = path.read_bytes()[:24]
                if header[:8] != b'\x89PNG\r\n\x1a\n' or len(header) < 24:
                    error('IMAGE_PNG', src, '提供有效PNG文件。')
                else:
                    width, height = struct.unpack('>II', header[16:24])
                    if not height or ('概念图' in caption and abs(width / height - 16 / 9) > 0.04):
                        error('IMAGE_RATIO', src, '封面与趋势图使用16:9；其他事实图需单独人工处理。')
        else:
            warn('IMAGE_TOKEN', src, '云端资源需通过文档回读核对；本地检查不证明已渲染。')
    for path, expected in (protected or {}).items():
        file = Path(path)
        if not file.is_file() or hashlib.sha256(file.read_bytes()).hexdigest() != expected:
            error('PROTECTED_CHANGED', path, '停止交付并说明越界变更；不要自动回滚用户修改。')

    review_ok = True
    for item in REVIEW_ITEMS:
        entry = (review or {}).get(item, {})
        if entry.get('decision') != 'pass' or not str(entry.get('evidence', '')).strip():
            review_ok = False
            if delivery:
                error('REVIEW_REQUIRED', item, '人工阅读后记录结论及具体段落依据；不得自动填pass。')
    status = 'failed' if errors else ('passed' if review_ok else 'mechanical_pass_review_pending')
    return dict(status=status, errors=errors, warnings=warnings,
                metrics=dict(records=len(records), links=len(list(root.iter('a'))), images=len(images)),
                limitations=['不核验来源内容、事实真伪、解释质量或图片语义。',
                             '映射及URL存在不证明主张被来源支持。',
                             '本地通过不替代云端文字、链接、图片回查。'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('xml', 'records', 'map'):
        parser.add_argument('--' + name, required=True)
    for name in ('protected', 'review', 'out'):
        parser.add_argument('--' + name)
    parser.add_argument('--delivery', action='store_true')
    args = parser.parse_args()
    result = check(args.xml, read_json(args.records), read_json(args.map),
                   read_json(args.protected) if args.protected else None,
                   read_json(args.review) if args.review else None, args.delivery)
    output = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(output + '\n', encoding='utf-8')
    print(output)
    return 1 if result['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
