from fractions import Fraction as F
import json, math
t_reference = F(1) + F(1) + F(1, 3)
z_reference = F(8, 3) * (1 - F(1, 8))
assert t_reference == z_reference == F(7, 3)
assert F(5, 2) - t_reference == F(1, 6) < F(1, 4)
assert 2 / (1 + F(1, 2)) - 1 == F(1, 3) != F(1, 2)
pairs = [(ze, z) for ze in [10, 100, 1000, 10000, 100000] for z in range(1, min(9000, ze))]
above = [(ze,z) for ze,z in pairs if (1+ze)*math.exp(-math.log((1+ze)/(1+z)))-1 > z]
assert above
print(json.dumps({"tau_in_normal_time":str(t_reference),"tau_in_redshift":str(z_reference),"linear_chord_tau_error":"1/6","conditional_bound":"1/4","rounded_join_above_count":len(above),"pairs":len(pairs),"first_misclassified_pair":above[0]},indent=2))
