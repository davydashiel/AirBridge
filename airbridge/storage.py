import os
import re
from pathlib import Path


def safe_name(raw):
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f\u202a-\u202e\u2066-\u2069]', '_', raw)
    name = name.strip(' .')[:100].rstrip(' .') or 'file'
    if re.fullmatch(r'CON|PRN|AUX|NUL|CLOCK\$|CONIN\$|CONOUT\$|(?:COM|LPT)[0-9¹²³]',
                    name.split('.')[0].rstrip(), re.I):
        name = '_' + name
    return name


def publish(part, folder, name):
    # Same-directory move or link publishes complete bytes without replacing existing files.
    for i in range(10000):
        path = Path(name)
        target = folder / (name if not i else f'{path.stem} ({i}){path.suffix}')
        try:
            if os.name == 'nt':
                part.rename(target)
            else:
                target.hardlink_to(part)
            return target
        except FileExistsError:
            continue
    raise OSError('Too many duplicate names')


