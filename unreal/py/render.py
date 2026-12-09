import unreal, sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from common import *
J = json.load(open(ROOT + '/unreal/py/job.json'))
keep = {}
def main():
    sub = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    q = sub.get_queue()
    for j in list(q.get_jobs()): q.delete_job(j)
    job = q.allocate_new_job(unreal.MoviePipelineExecutorJob)
    job.sequence = unreal.SoftObjectPath('/Game/Den/' + J['seq']); job.map = unreal.SoftObjectPath('/Game/Den/DenMap'); job.job_name = J['seq']
    cfg = job.get_configuration()
    out = cfg.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    out.output_directory = unreal.DirectoryPath(J['out'] if os.path.isabs(J['out']) else os.path.join(ROOT, J['out'])); out.output_resolution = unreal.IntPoint(J['w'], J['h'])
    out.file_name_format = '{sequence_name}_{frame_number}'; out.zero_pad_frame_numbers = 4; out.override_existing_output = True
    if 'range' in J:
        out.use_custom_playback_range = True; out.custom_start_frame = J['range'][0]; out.custom_end_frame = J['range'][1]
    if J.get('pt'):
        cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPass_PathTracer)
    else:
        cfg.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    cfg.find_or_add_setting_by_class(unreal.MoviePipelineImageSequenceOutput_PNG)
    aa = cfg.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    aa.spatial_sample_count = J.get('spatial', 4); aa.temporal_sample_count = J.get('temporal', 1)
    if J.get('aa_none'):
        aa.override_anti_aliasing = True; aa.anti_aliasing_method = unreal.AntiAliasingMethod.AAM_NONE
    aa.engine_warm_up_count = J.get('warm', 48); aa.render_warm_up_count = J.get('warm', 48); aa.render_warm_up_frames = True
    cv = cfg.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
    for k, v in J.get('cvars', {}).items():
        try: cv.add_or_update_console_variable(k, float(v))
        except Exception as e: log('cvar fail', k, e)
    ex = sub.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    def done(executor, success):
        log('RENDER_FINISHED', success); unreal.SystemLibrary.quit_editor()
    ex.on_executor_finished_delegate.add_callable_unique(done)
    keep['ex'] = ex; keep['cb'] = done
run(main, quit=False)
