from quotient import *
import shutil
approved=out/'approved'
approved.mkdir(exist_ok=True)
for key in sys.argv[1:]:
    if key=='sun':
        (out/'sun-approved').touch()
        continue
    a,b=map(int,key.split('-'))
    assert key==f'{a:04}-{b:04}'
    meta=json.loads((out/'parts'/(key+'.json')).read_text())
    assert meta['grade']=='source-2-422' and meta['source'][0]==str(film) and not meta['fallback']
    assert (folder/(key+'.png')).exists()
    assert all(count(out/'parts'/(key+'-'+fmt+'.mp4'))==b-a for fmt in ('422','420'))
    (approved/key).touch()
    if (out/'stash'/key).exists():
        pending=out/('reviewed-'+key)
        (out/'stash'/key).rename(pending)
        shutil.rmtree(pending)
    print('Accepted',key)
