"""Install user-local Papirus folders using the active palette, defaulting to Sage."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import palette

if __name__ == '__main__':
    if not palette.PAPIRUS.is_dir():
        sys.exit('Install papirus-icon-theme first.')
    home = Path.home()
    changed = palette.install(home, palette.current(home), folders_only=True)
    print(f'Updated {len(changed)} folder icons. Custom artwork was left alone.')
