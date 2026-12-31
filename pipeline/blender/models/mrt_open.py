"""The station with train doors and platform doors open."""
import mrt
from mrt import *
def build(): return mrt.build(1.)
REVIEW = dict(views=((-10, 10), (26, 16)), close=[(-8, 7, .34, (.38, .45, .48)), (30, 14, .32, (.74, .45, .46))])
