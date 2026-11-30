"""Checks the manifests and skills, then writes the release files to dist/: one zip per skill (its folder at the top, as Claude's
skill upload expects), blitframe-skills.zip with every skill, and SHA256SUMS. Prints the version."""
import hashlib
import json
import pathlib
import re
import sys
import zipfile

root = pathlib.Path(__file__).resolve().parent.parent
errors = []

for path in [*root.glob('*.json'), *root.glob('.*-plugin/*.json'), root / '.mcp.json']:
    try:
        json.loads(path.read_text(encoding='utf-8'))
    except ValueError as error:
        errors.append(f'{path.relative_to(root)}: {error}')

versions = {name: json.loads((root / name).read_text(encoding='utf-8')).get('version')
            for name in ('plugin.json', '.codex-plugin/plugin.json', '.cursor-plugin/plugin.json')}
if len(set(versions.values())) != 1 or not re.fullmatch(r'\d+\.\d+\.\d+', str(next(iter(versions.values())))):
    errors.append(f'the manifests must share one x.y.z version: {versions}')

skills = sorted(p for p in (root / 'skills').iterdir() if p.is_dir())
for skill in skills:
    text = (skill / 'SKILL.md').read_text(encoding='utf-8') if (skill / 'SKILL.md').exists() else ''
    head = re.match(r'---\n(.*?)\n---\n', text, re.S)
    fields = dict(line.split(':', 1) for line in head.group(1).splitlines() if ':' in line and not line.startswith(' ')) if head else {}
    name, description = fields.get('name', '').strip(), fields.get('description', '').strip()
    if name != skill.name or not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', name) or len(name) > 64:
        errors.append(f'{skill.name}/SKILL.md: name must be "{skill.name}"')
    if not description or len(description) > 1024:
        errors.append(f'{skill.name}/SKILL.md: description must be 1 to 1024 characters')

if errors:
    sys.exit('\n'.join(errors))

dist = root / 'dist'
dist.mkdir(exist_ok=True)
names = []
with zipfile.ZipFile(dist / 'blitframe-skills.zip', 'w', zipfile.ZIP_DEFLATED) as everything:
    for skill in skills:
        with zipfile.ZipFile(dist / f'{skill.name}.zip', 'w', zipfile.ZIP_DEFLATED) as one:
            for file in sorted(p for p in skill.rglob('*') if p.is_file()):
                arcname = file.relative_to(skill.parent).as_posix()
                one.write(file, arcname)
                everything.write(file, arcname)
        names.append(f'{skill.name}.zip')
names.append('blitframe-skills.zip')
sums = ''.join(f'{hashlib.sha256((dist / n).read_bytes()).hexdigest()}  {n}\n' for n in names)
(dist / 'SHA256SUMS').write_text(sums, encoding='ascii', newline='\n')
print(versions['plugin.json'])
