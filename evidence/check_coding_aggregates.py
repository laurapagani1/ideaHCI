"""Recalculate Cohen kappa from published counts; not episode-level recoding."""
from fractions import Fraction
rows=[
 ('initial',(7,8,0),(12,2,1),6),
 ('revised',(15,0,0),(14,0,1),14),
 ('strict post-hoc',(8,7,0),(9,5,1),8),
]
for label,a,b,matches in rows:
 n=sum(a);assert n==sum(b)==15
 expected=Fraction(sum(x*y for x,y in zip(a,b)),n*n)
 observed=Fraction(matches,n)
 kappa=(observed-expected)/(1-expected)
 print(f'{label}: observed={float(observed):.4f}, expected={float(expected):.4f}, kappa={float(kappa):.4f}')
