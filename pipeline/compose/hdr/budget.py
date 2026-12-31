import shutil,subprocess
def capacity(root):
    used=int(subprocess.check_output(['du','-sk',root/'stash']).split()[0])*1024
    return min(25*10**9-used-220_000_000,shutil.disk_usage(root).free-8*2**30)
