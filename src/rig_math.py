import numpy as np
def mat(rot,piv,pos=(0,0,0),scale=(1,1,1)):
    a,b,c=np.radians(np.array(rot)*[-1,1,-1])
    ca,cb,cc=np.cos([a,b,c]);sa,sb,sc=np.sin([a,b,c])
    R=np.array([[cc,-sc,0],[sc,cc,0],[0,0,1]])@np.array([[cb,0,sb],[0,1,0],[-sb,0,cb]])@np.array([[1,0,0],[0,ca,-sa],[0,sa,ca]])
    R=R*scale
    M=np.eye(4);M[:3,:3]=R;M[:3,3]=np.array(pos)+piv-R@piv
    return M
