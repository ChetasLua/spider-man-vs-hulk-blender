from pathlib import Path
def apply(scene,ctx):
    from dial import apply as change
    return change(scene,ctx,Path('analysis/pupil')/(ctx['take']+'.json'))
