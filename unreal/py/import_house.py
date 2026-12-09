import unreal, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from common import *
open(LOG, 'w').write('')
DEST = '/Game/Den/Import'
def main():
    eal = unreal.EditorAssetLibrary
    task = unreal.AssetImportTask()
    task.filename = ROOT + '/out/unreal/den.glb'; task.destination_path = DEST
    task.automated = True; task.replace_existing = True; task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    assets = eal.list_assets(DEST, recursive=True)
    log('imported assets', len(assets))
    kinds = {}
    for a in assets:
        d = eal.find_asset_data(a); k = str(d.asset_class_path.asset_name); kinds[k] = kinds.get(k, 0) + 1
    log('kinds', kinds)
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ok = les.new_level('/Game/Den/DenMap'); log('new_level', ok)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    axes = {}; n = 0
    for a in assets:
        d = eal.find_asset_data(a)
        if str(d.asset_class_path.asset_name) != 'StaticMesh': continue
        sm = d.get_asset(); name = str(d.asset_name)
        if name.startswith('Axis'):
            b = sm.get_bounds().origin; axes[name] = [b.x, b.y, b.z]; continue
        act = eas.spawn_actor_from_object(sm, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        act.set_actor_label(name); n += 1
        if 'SkyDome' in name:
            try: act.static_mesh_component.set_cast_shadow(False)
            except Exception as e: log('dome shadow', e)
    log('spawned', n); log('axes', json.dumps(axes))
    json.dump(axes, open(ROOT + '/unreal/axes.json', 'w'))
    les.save_current_level(); eal.save_directory('/Game/Den')
run(main)
