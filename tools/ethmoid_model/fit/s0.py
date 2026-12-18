from lib import *
u=load('ualde_fit')
slices([(u,'r')],[35,45,55,62,68,74,80],'z','s0_cor.png',xl=(-35,35),yl=(1550,1615),old=True)
slices([(u,'r')],[0,4,8,12,16],'x','s0_sag.png',xl=(15,105),yl=(1545,1625),old=True)
slices([(u,'r')],[1570,1580,1590,1598,1602],'y','s0_ax.png',xl=(-35,35),yl=(20,100),old=True)
