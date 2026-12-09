import unreal, traceback, os, json
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd())
LOG = ROOT + '/unreal/py_log.txt'
def log(*a):
    with open(LOG, 'a') as f: f.write(' '.join(str(x) for x in a) + '\n')
def run(fn, quit=True):
    try:
        fn(); log('OK', fn.__name__)
    except Exception:
        log('FAIL', fn.__name__); log(traceback.format_exc())
    if quit:
        unreal.SystemLibrary.quit_editor()
