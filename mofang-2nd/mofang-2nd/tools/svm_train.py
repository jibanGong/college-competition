import numpy as np
import os
import time
from sklearn import svm # type: ignore
from sklearn.model_selection import GridSearchCV
import joblib
import cv2
import time



# 将图像转换为向量
def img2vector(imgFile):
    img = cv2.imread(imgFile,1)
    img_arr = np.array(img) 
    # 对图像进行归一化
    img_normlization = img_arr/255 
    # 1 * 1875 向量
    img_arr2 = np.reshape(img_normlization, (1,-1)) 
    return img_arr2

# 按文件路径拆分并取最后一个元素，即图像文件名
def get_img_name_str(imgPath):
 
    return imgPath.split(os.path.sep)[-1]

def get_file_list(path):
 
    file_list=[]
    # 获取path路径下的所有文件名
    for file_name in os.listdir(path): 
        fin_path = os.path.join(path, file_name)
        if (fin_path.endswith('.bmp')):
            file_list.append(fin_path)
 
    return file_list

def read_and_convert(imgFileList):
 
    dataLabel = [] # 存放类标签
    #计算图像个数
    dataNum = len(imgFileList) 
    # dataNum * 1875 的矩阵
    dataMat = np.zeros((dataNum, 1875)) 
    for i in range(dataNum):
        imgNameStr = imgFileList[i]
        # 得到 颜色_编号.jpg
        imgName = get_img_name_str(imgNameStr)
        # print(imgName)
        # 得到 类标签(颜色) 如  B_5.jpg
        classTag = imgName.split(".")[0].split("_")[0] 
        dataLabel.append(classTag)
        dataMat[i,:] = img2vector(imgNameStr)
 
    return dataMat, dataLabel
def read_all_data(file_path):
 
    cName = ['R','G', 'Y', 'W', 'O', 'B']    
    # 得到一个图像文件名列表flist   
    i = 0      
    for c in cName:        
 
        train_data_path = os.path.join(file_path, c)   
        # 获取文件夹下的所有图片路径列表    
        flist_ = get_file_list(train_data_path) 
 
        if i == 0:   
            dataMat, dataLabel = read_and_convert(flist_)
        else:
            dataMat_, dataLabel_ = read_and_convert(flist_)
            # 按轴axis0连接array组成一个新的array
            dataMat = np.concatenate((dataMat, dataMat_), axis=0)
            dataLabel = np.concatenate((dataLabel, dataLabel_), axis=0)  
        print(dataMat.shape)
        print(len(dataLabel))
        i +=1
 
    return dataMat, dataLabel
def create_svm(dataMat, dataLabel, path):    
    # 使用 GridSearchCV 来找到最优的 SVM 参数
    param_grid = {
        'C': [0.1, 1, 10],
        'gamma': ['scale', 0.01, 0.1, 1],
        'kernel': ['rbf', 'linear']
    }
    clf = svm.SVC(decision_function_shape='ovr')  # 对多类问题使用 OvR 策略
    grid_search = GridSearchCV(clf, param_grid, cv=5, verbose=0)
    grid_search.fit(dataMat, dataLabel)
    # 从 grid_search 对象获取最佳参数
    best_params = grid_search.best_params_
    print("Best parameters found: ", best_params)
    
    # 使用找到的最佳参数创建一个新的 SVC 对象
    best_clf = grid_search.best_estimator_
    joblib.dump(best_clf, path)
    return best_clf


if __name__ == '__main__':  
 
    st = time.time() 
    path = 'D:\mofang\mofang-2nd (2)\mofang-2nd\data3'
    dataMat, dataLabel = read_all_data(path)       
    model_path = os.path.join(path,'svm_cube_ex1.model')
    create_svm(dataMat, dataLabel, model_path)    
    et = time.time()    
    print("Training spent {:.4f}s.".format((et - st)))