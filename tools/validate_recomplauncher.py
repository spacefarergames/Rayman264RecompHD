"""Validate the project profile against a downloaded RecompLauncher JSON schema."""
import argparse
import json
from pathlib import Path
import jsonschema

ROOT = Path(__file__).resolve().parents[1]

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--schema', type=Path, required=True)
    parser.add_argument('--release', type=Path)
    args = parser.parse_args()
    manifest = json.loads((ROOT/'recomplauncher.json').read_text(encoding='utf-8'))
    jsonschema.validate(manifest, json.loads(args.schema.read_text(encoding='utf-8')))
    assert manifest['repo'] == 'spacefarergames/Rayman264RecompHD'
    assert '--game={input:game}' in manifest['start']['args']
    for config in manifest['config']:
        assert all(place['path'].startswith('{data}/') and '..' not in place['path'].split('/')
                   for place in config['file'])
    assert manifest['saves'] == ['{data}/saves']
    if args.release:
        assert json.loads((args.release/'recomplauncher.json').read_text()) == manifest
        assert any((args.release/name).is_file() for name in manifest['start']['program'])
        assert not (args.release/'recompdata').exists(), 'Player data must not be a release payload'
        assert not (args.release/'graphics.json').exists(), 'Ship defaults without replacing player settings'
    print('RecompLauncher schema, direct-launch and data-path checks PASS')
