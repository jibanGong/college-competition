import os
import cv2
import numpy as np
path='D:\mofang\mofang-2nd (2)\mofang-2nd\datame\my_O'
v=107
for file in os.listdir(path):
    fp=os.path.join(path, file)
    img=cv2.imread(fp,cv2.IMREAD_ANYCOLOR)
    img=cv2.resize(img,(25,25))
    cv2.imwrite(path+'O_'+'%d.bmp'%(v),img)
    v=v+1