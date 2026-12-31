"""The airliner on its own (geometry lives in airport.plane): plane-body, plane-gear, plane-fan-L/R under one empty called plane."""
from airport import *
def build(): e, parts = plane(); return parts + [e]
REVIEW = dict(views=((-35, 14), (40, 26), (155, 18), (90, 4)), close=[(-24, 10, .42, (.42, .12, .52)), (-32, 6, .34, (.22, .38, .28))])
