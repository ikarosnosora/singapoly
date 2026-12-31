"""The same box with the lid tipped back, to check neck, lining and turned-in edges."""
import gamebox
from gamebox import *
def build(): return gamebox.build(1.)
REVIEW = dict(views=((-24, 28), (30, 34), (150, 22), (0, 60)), close=[(-30, 38, .24, (.06, .06, .10)), (24, 30, .24, (.94, .30, .12))], night=False)


def tray_paper(base):
    """The red shoulder is folded, fully inked stock. Keep the occlusion
    under the liner but carry the ink over the bend without white scuffs."""
    from models.kopitiam_table import Surface
    m = next(m for m in base.data.materials if m.name == 'carton-tray')
    s = Surface(m)
    # kit.mat's original ink plus ambient occlusion, before edge abrasion.
    ink = next(o for n in s.nodes if n.type=='MIX' and n.data_type=='RGBA'
               for o in n.outputs if o.enabled)
    grain = s.new('ShaderNodeVectorMath')
    grain.operation = 'MULTIPLY'
    s.wire(s.xyz, grain.inputs[0])
    grain.inputs[1].default_value = (.54, 1.26, 1.)
    fibres = s.noise(21., 1.4, grain.outputs[0])
    calender = s.noise(.96, 1.5)
    s.colour(s.thin(ink, s.ramp(fibres,.22,.78,1.11,1.16)), '#82403B')
    board = s.tooth(calender, .010)
    s.feed(s.bs['Normal'], s.tooth(fibres, .0012, board))
    s.feed(s.bs['Coat Normal'], board)
    s.feed(s.bs['Roughness'], s.ramp(fibres,.18,.82,.41,.46))
    s.feed(s.bs['Coat Roughness'], s.ramp(calender,.19,.81,.25,.33))
    s.feed(s.bs['Coat Weight'], .25)
