import cv2
from matplotlib import pyplot as plt
import joblib
import numpy as np
import os
import sys
class colorpre:#SVM的识别部分，挪到这里来了
    def __init__(self):#底下这个是模型地址，根据电脑修改
        self.model_path = 'D:\mofang\mofang-2nd (2)\mofang-2nd\data3\svm_cube_ex1.model'
        print(f"Model path: {self.model_path}")

        # 检查文件是否存在
        if os.path.exists(self.model_path):
            print(f"File '{self.model_path}' exists.")
        else:
            print(f"File '{self.model_path}' does not exist.")

        self.clf = joblib.load(self.model_path)
    def color_classifier_svm_single(self,img):
        img=cv2.resize(img,(25,25))
        imgs=self.img2vector(img)
        res=self.clf.predict(imgs)
        plt.title(str(res[0]))
        return res[0]
    def img2vector(self,img): 
        img_arr = np.array(img) 
        img_normlization = img_arr/255 
        img_arr2 = np.reshape(img_normlization, (1,-1)) 
        return img_arr2
class cubesort:
    def __init__(self):
        #在这里改对应的坐标，确认坐标请使用./tool里面的point.py进行打点确认
        self.up=[(439,356),(365,357),(307,356),(440,312),(373,315),(294,318),(452,257),(370,266),(286,268),(452,199),(368,200),(285,202),(441,147),(367,149),(295,156),(432,112),(355,117),(294,116)]
        self.down=[(278,76),(360,79),(429,79),(267,122),(363,126),(440,129),(257,191),(360,195),(455,188),(425,379),(343,377),(276,374),(441,331),(350,330),(256,324),(457,269),(358,269),(257,265)]
        self.left=[(384,66),(416,150),(466,219),(288,120),(341,200),(398,271),(216,179),(264,252),(336,343)]
        self.right=[(310,244),(365,197),(410,146),(354,302),(413,258),(467,214),(403,367),(479,302),(523,270)]
    def colorscan(self,img,num):#up=0,left=3,right=1,down=2
        if img is None:
            1
        
        imgcp=img.copy()
        seq=[]

        #9/18 & up down left right
        if num == 2:
            i=18
            pt_G=self.up 
        if num == 3:
            i=9
            pt_G=self.left
        if num == 0:
            i=9
            pt_G=self.right
        if num == 1:
            i=18
            pt_G=self.down
        color_pre = colorpre()   
        for j in range(i):
            cv2.circle(img,pt_G[j],6,(255,255,0),1)
            cropped=imgcp[pt_G[j][1]-5:pt_G[j][1]+5,pt_G[j][0]-5:pt_G[j][0]+5]
            ct=colorpre.color_classifier_svm_single(color_pre,cropped)
            seq.append(ct)
        return seq

    def translate_camshot(self,k_list):
        #位置转换
        
        #U R F D L B
        #0 9 18 27 36 45
        #prototype 
        #   U F|| L | R || D B

        #1->U R|| L | F || D B
        #2->U R|| L | D || F B
        #3->u r f d l b
        #full lenth:6*9=54        
        k_list[0][9:18],k_list[2][0:9]=k_list[2][0:9],k_list[0][9:18] # F 和 R 进行交换
        k_list[2][0:9],k_list[3][0:9]=k_list[3][0:9],k_list[2][0:9] # F 和 D 进行交换
        k_list[1][0:9],k_list[3][0:9]=k_list[3][0:9],k_list[1][0:9] # L 和 F 进行交换
        #MIDDLE COLOR MEANS THE COLOR "6"
        #4 13 22 31 40 49
        #U  R  F  D  L  B
        colorsets=[]
        colorsets.append(k_list[0][4]) # up_point
        colorsets.append(k_list[0][13]) # front_point  --> right_point
        colorsets.append(k_list[1][4]) # left_point --> front_point
        colorsets.append(k_list[2][4]) # right_point  --> front_point  --> down_point
        colorsets.append(k_list[3][4]) # down_point  --> front_point  --> left_point
        colorsets.append(k_list[3][13]) # back_point
        print(colorsets)
        #if middle color has common color -> scan failed
        b=set(colorsets)
        if(len(colorsets)!= len(b)):
            return -1

        #COLOR -> URFDLB EXCHANGE
        lst=[]
        for i in range(len(k_list)):
            for j in range(len(k_list[i])):
                kk=k_list[i][j]
                if(kk==colorsets[0]):
                    lst.append('U')
                    continue 
                if(kk==colorsets[1]):
                    lst.append('R')   
                    continue 
                if(kk==colorsets[2]):
                    lst.append('F')
                    continue
                if(kk==colorsets[3]):
                    lst.append('D') 
                    continue
                if(kk==colorsets[4]):
                    lst.append('L')
                    continue
                if(kk==colorsets[5]):
                    lst.append('B')
                    continue
        if(lst.count('U')!=9 or lst.count('F')!=9 or lst.count('R')!=9 or lst.count('L')!=9  or lst.count('D')!=9 or lst.count('B')!=9 ):
            return -1
        lsts="".join(lst)
        return lsts       
    def translate_for_uart(self,k):
         #' '->1 "'"->2 "2"->3
         #' '->90 "'"->-90 2->180
        k=k.replace("2",'3')
        k=k.replace("'",'2')
        k_list=list(k)
        ln=len(k)
        for i in range(ln):
            if(k_list[i]==' ' and k_list[i-1]!='1' and k_list[i-1]!='3' and k_list[i-1]!='2'):
                k_list.insert(i,'1')
        for i in range(len(k_list)):
            if(i>=len(k_list)):
                break
            if(k_list[i]==' '):
                k_list.pop(i)
                i=i-1
        if(k_list[len(k_list)-3]!='1' and k_list[len(k_list)-3]!='2' and k_list[len(k_list)-3]!='3' and k_list[len(k_list)-2]!='1' and k_list[len(k_list)-2]!='2' and k_list[len(k_list)-2]!='3' ):
            k_list.insert(len(k_list)-2,'1')        
        if(k_list[len(k_list)-1]!='1' and k_list[len(k_list)-1]!='2' and k_list[len(k_list)-1]!='3' ):
            k_list.append('1') 

        for i in range(len(k_list) - 2):  # 使用ln - 1作为结束条件，因为我们要访问i+1
        # 检查当前字符是否为'U', 'R', 'F', 'D', 'L', 'B'中的一个
        # 并且检查下一个字符是否不是'1', '2', '3'中的一个
            if (k_list[i] in ('U', 'R', 'F', 'D', 'L', 'B') and k_list[i+1] not in ('1', '2', '3')):
            #在k_list[i]后面追加'1'
                k_list.insert(i+1, '1')
        k=''.join(k_list)
        return k  
   
        
        
        

    def translate_for_CUBE_uart(self,k):
        #90->1 180->2 -90(270)->3
        #target: 90->1 -90->2 180->3
        k=k.replace("3","'")
        k=k.replace("2","3")
        k=k.replace("'","2")
        k_list=list(k)
        
        for i in range(5):
            k_list.pop(len(k_list)-1)
        
        for i in range(len(k)):
            if(i>=len(k_list)):
                break
            if(k_list[i]==' '):
                k_list.pop(i)
                i=i-1
        k=''.join(k_list)      
        return k  
        

    
 
    
    