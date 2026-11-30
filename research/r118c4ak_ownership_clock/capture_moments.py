"""Successful effective radiative capture/reverse kinetic moments; no failed capture loops."""
import numpy as np
def moments(tab,tr,ratio):
 r=tab.evaluate(radiation_temperature_eV_rescaled=tr,matter_to_radiation_temperature_ratio=ratio)
 eq=tab.evaluate(radiation_temperature_eV_rescaled=tr,matter_to_radiation_temperature_ratio=1.)
 K=tr*ratio*(1.5*r.alpha_m3_s+ratio*r.d_alpha_d_Tm_over_Tr_m3_s)*1e6
 Ke=tr*(1.5*eq.alpha_m3_s+eq.d_alpha_d_Tm_over_Tr_m3_s)*1e6
 aeq=eq.alpha_m3_s*1e6
 assert min(K)>0 and min(Ke)>0
 return K,Ke,Ke/aeq
def stage_kinetic(tab,s,ms,r):
 K,Ke,mean=moments(tab,s.Tr_eV,s.Tm_eV/s.Tr_eV)
 # r is the real population departure integrated with stage test/mass.
 # Use exact source's represented equilibrium reference, not total population subtraction.
 a=np.longdouble
 x=a(s.xHII);sa=a(s.saha_ratio);x1=1-x;xx=a(s.xe)*x
 gain=np.asarray(s.Beta_s_inv,a)*np.asarray(r,a)*np.asarray(mean,a)
 loss=a(ms)*a(s.nH_cgs)*(np.asarray(K,a)*xx-np.asarray(Ke,a)*sa*x1)
 # Split equilibrium-weighted departure and temperature difference.
 st=a(ms)*a(s.nH_cgs)*(np.asarray(Ke,a)*(xx-sa*x1)+(np.asarray(K,a)-np.asarray(Ke,a))*xx)
 assert np.max(abs(st-loss))<=1e-15*max(np.max(abs(st)),np.max(abs(loss)),a(1e-300))
 return float((gain-loss).sum()/a(s.H_s_inv)), np.asarray((gain-loss)/a(s.H_s_inv),float)
