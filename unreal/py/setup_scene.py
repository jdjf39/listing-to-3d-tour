import unreal, sys, os, json, math
sys.path.insert(0, os.path.dirname(__file__))
from common import *
MAP = '/Game/Den/DenMap'
cams = json.load(open(ROOT + '/cams.json')); info = json.load(open(ROOT + '/out/unreal/scene.json'))
CFG = json.load(open(ROOT + '/unreal/py/light_cfg.json'))
W, H = 2560, 1707; N = 84; ORDER = ['p14', 'p05', 'p02', 'p11', 'p01', 'p06']
MOVES = {'p14': (0.7, 0.0, 0.0), 'p05': (0.4, 0.0, 0.0), 'p02': (0.0, 0.45, 0.0), 'p11': (0.35, 0.0, 0.0), 'p01': (0.32, 0.0, 0.0), 'p06': (0.25, 0.0, 0.02)}
def U(p): return unreal.Vector(p[0] * 100.0, -p[1] * 100.0, p[2] * 100.0)
def sp(o, **kw):
    for k, v in kw.items():
        try: o.set_editor_property(k, v)
        except Exception as e: log('  prop fail', type(o).__name__, k, str(e)[:120])

def main():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem); les.load_level(MAP)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem); eal = unreal.EditorAssetLibrary
    # wipe anything this script made before (labels start with DEN_)
    for a in eas.get_all_level_actors():
        if a.get_actor_label().startswith('DEN_'): eas.destroy_actor(a)
    def spawn(cls, label, loc=(0, 0, 0), rot=unreal.Rotator(0, 0, 0)):
        a = eas.spawn_actor_from_class(cls, U(loc), rot); a.set_actor_label('DEN_' + label); return a
    # ---- sun, sky, fog
    e, az = info['sun']['elev'], info['sun']['az']
    sun = spawn(unreal.DirectionalLight, 'Sun', (0, 0, 10), unreal.Rotator(roll=0, pitch=-e, yaw=180 - az))
    sc = sun.light_component; sc.set_mobility(unreal.ComponentMobility.MOVABLE)
    sp(sc, intensity=CFG['sun'], light_color=unreal.Color(255, 240, 216, 255), atmosphere_sun_light=True, cast_shadows=True, light_source_angle=1.0)
    if CFG['sky'] > 0:
        spawn(unreal.SkyAtmosphere, 'SkyAtmosphere')
        sky = spawn(unreal.SkyLight, 'SkyLight', (0, 0, 5)); kc = sky.light_component; kc.set_mobility(unreal.ComponentMobility.MOVABLE)
        sp(kc, real_time_capture=True, intensity=CFG['sky'])
        fog = spawn(unreal.ExponentialHeightFog, 'Fog', (0, 0, -3)); sp(fog.component, fog_density=0.004)
    # ---- interior lights from the Blender scene
    for L in info['lights']:
        if L['type'] == 'POINT':
            a = spawn(unreal.PointLight, L['name'], L['loc']); c = a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE)
            sp(c, intensity_units=unreal.LightUnits.LUMENS, intensity=L['energy'] * CFG['point'], attenuation_radius=600.0, source_radius=3.0,
               light_color=unreal.LinearColor(L['color'][0], L['color'][1], L['color'][2], 1).to_rgbe() if False else unreal.Color(255, 205, 150, 255))
        else:
            neon = 'Neon' in L['name']
            rot = unreal.Rotator(roll=0, pitch=-90, yaw=0) if not neon else unreal.Rotator(roll=0, pitch=0, yaw=180)
            a = spawn(unreal.RectLight, L['name'], L['loc'], rot); c = a.light_component; c.set_mobility(unreal.ComponentMobility.MOVABLE)
            k = CFG['can'] if L['name'].startswith('Can') else (CFG['fill'] if L['name'].startswith('Fill') else CFG['can'])
            if k <= 0: continue
            sz = max(L['size'], 0.1) * 100; szy = (L['size_y'] or L['size']) * 100
            sp(c, intensity_units=unreal.LightUnits.LUMENS, intensity=L['energy'] * k, source_width=sz, source_height=max(szy, 10), attenuation_radius=900.0,
               barn_door_angle=88.0, light_color=unreal.Color(255, 244, 230, 255), cast_shadows=not L['name'].startswith('Fill') or True)
    # ---- post process: Lumen quality + look
    ppv = spawn(unreal.PostProcessVolume, 'PPV'); sp(ppv, unbound=True)
    s = ppv.settings
    for k, v in dict(override_lumen_scene_detail=True, lumen_scene_detail=4.0, override_lumen_final_gather_quality=True, lumen_final_gather_quality=4.0,
                     override_lumen_scene_lighting_quality=True, lumen_scene_lighting_quality=4.0, override_lumen_reflection_quality=True, lumen_reflection_quality=4.0,
                     override_bloom_intensity=True, bloom_intensity=0.25, override_vignette_intensity=True, vignette_intensity=0.25,
                     override_film_slope=True, film_slope=0.9, override_film_toe=True, film_toe=0.5,
                     override_lumen_max_reflection_bounces=True, lumen_max_reflection_bounces=3,
                     override_path_tracing_max_bounces=True, path_tracing_max_bounces=10, override_path_tracing_enable_denoiser=True, path_tracing_enable_denoiser=True).items():
        sp(s, **{k: v})
    ppv.set_editor_property('settings', s)
    # ---- cameras
    def make_cam(label, n, sensor_h, shift_k):
        c = cams[n]
        a = spawn(unreal.CineCameraActor, label, c['pos'], unreal.Rotator(roll=0, pitch=0, yaw=-c['psi']))
        cc = a.get_cine_camera_component()
        fb = cc.filmback; sp(fb, sensor_width=36.0, sensor_height=sensor_h)
        sh = (c['yh'] - H / 2) / W * 36.0 * shift_k
        sp(fb, sensor_vertical_offset=sh * CFG.get('shift_sign', 1))
        cc.set_editor_property('filmback', fb)
        sp(cc, current_focal_length=c['f'] / W * 36.0, current_aperture=CFG.get('fstop', 8.0))
        fs = cc.focus_settings; sp(fs, focus_method=unreal.CameraFocusMethod.DISABLE); cc.set_editor_property('focus_settings', fs)
        ps = cc.post_process_settings
        bias = CFG['exp_out'] if n == 'p14' else CFG['exp_in']
        sp(ps, override_auto_exposure_method=True, auto_exposure_method=unreal.AutoExposureMethod.AEM_MANUAL, override_auto_exposure_bias=True, auto_exposure_bias=bias,
           override_auto_exposure_apply_physical_camera_exposure=True, auto_exposure_apply_physical_camera_exposure=False)
        cc.set_editor_property('post_process_settings', ps)
        return a
    at = unreal.AssetToolsHelpers.get_asset_tools()
    def make_seq(name, nframes):
        path = '/Game/Den/' + name
        if eal.does_asset_exist(path): eal.delete_asset(path)
        seq = at.create_asset(name, '/Game/Den', unreal.LevelSequence, unreal.LevelSequenceFactoryNew())
        seq.set_display_rate(unreal.FrameRate(24, 1)); seq.set_playback_start(0); seq.set_playback_end(nframes)
        try: cut = seq.add_track(unreal.MovieSceneCameraCutTrack)
        except Exception: cut = seq.add_master_track(unreal.MovieSceneCameraCutTrack)
        return seq, cut
    def bind(seq, cut, actor, f0, f1, p0, p1):
        b = seq.add_possessable(actor)
        sec = cut.add_section(); sec.set_range(f0, f1)
        try: bid = seq.get_binding_id(b)
        except Exception: bid = unreal.MovieSceneSequenceExtensions.get_binding_id(seq, b)
        sec.set_camera_binding_id(bid)
        tt = b.add_track(unreal.MovieScene3DTransformTrack); ts = tt.add_section(); ts.set_range(f0, f1)
        ch = ts.get_all_channels()
        rot = actor.get_actor_rotation()
        vals0 = [p0.x, p0.y, p0.z, rot.roll, rot.pitch, rot.yaw, 1, 1, 1]; vals1 = [p1.x, p1.y, p1.z, rot.roll, rot.pitch, rot.yaw, 1, 1, 1]
        for i in range(9):
            ch[i].add_key(unreal.FrameNumber(f0), vals0[i])
            if p1 != p0 and i < 3: ch[i].add_key(unreal.FrameNumber(f1 - 1), vals1[i])
    stills, scut = make_seq('DenStills', len(ORDER))
    film, fcut = make_seq('DenFilm', N * len(ORDER))
    for i, n in enumerate(ORDER):
        c = cams[n]
        a = make_cam('Still_' + n, n, 24.0, 1.0); p = a.get_actor_location(); bind(stills, scut, a, i, i + 1, p, p)
        a = make_cam('Film_' + n, n, 20.25, 0.6)
        psi = math.radians(c['psi']); fwd = (math.cos(psi), math.sin(psi)); rgt = (fwd[1], -fwd[0])
        f, r, u = MOVES[n]; d = (fwd[0] * f + rgt[0] * r, fwd[1] * f + rgt[1] * r, u)
        p0 = U([c['pos'][k] - d[k] * 0.15 for k in range(3)]); p1 = U([c['pos'][k] + d[k] * 0.85 for k in range(3)])
        bind(film, fcut, a, i * N, (i + 1) * N, p0, p1)
    les.save_current_level(); eal.save_directory('/Game/Den')
    log('setup done; actors', len(eas.get_all_level_actors()))
run(main)
