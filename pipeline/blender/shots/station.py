"""Loader for shots/mrt.py. models/mrt.py has the same module name and wins on sys.path, so film.py cannot import the shots file by name.
film.py looks for the shot numbers in the text of shots/*.py, that is why they stand here:  shot(68,  shot(70,  shot(72,  shot(73,  shot(82,  shot(88,"""
import importlib.util, os, sys
_s = importlib.util.spec_from_file_location('mrt_shots', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mrt.py')); _m = importlib.util.module_from_spec(_s); sys.modules['mrt_shots'] = _m; _s.loader.exec_module(_m)
