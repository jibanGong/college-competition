from ast import Num
import os
import cv2

path = 'D:\mofang\mofang-2nd (2)\mofang-2nd\datame'

global img
global point1, point2
global num
num = 126
cap = cv2.VideoCapture(2, cv2.CAP_DSHOW)


# 鼠标响应函数
def Rectangular_box(event, x, y, flags, param):
    global num
    global img, point1, point2
    img2 = img.copy()
    if event == cv2.EVENT_LBUTTONDOWN:  # 左键点击
        point1 = (x, y)
        cv2.circle(img2, point1, 10, (0, 255, 0), 5)
        cv2.imshow('img', img2)
    elif event == cv2.EVENT_MOUSEMOVE and (flags & cv2.EVENT_FLAG_LBUTTON):  # 按住左键拖曳
        cv2.rectangle(img2, point1, (x, y), (255, 0, 0), 5)
        cv2.imshow('img', img2)
    elif event == cv2.EVENT_LBUTTONUP:  # 左键释放
        point2 = (x, y)
        cv2.rectangle(img2, point1, point2, (0, 255, 255), 4)
        cv2.imshow('img', img2)
        min_x = min(point1[0], point2[0])
        min_y = min(point1[1], point2[1])
        width = abs(point1[0] - point2[0])
        height = abs(point1[1] - point2[1])
        cut_img = img[min_y:min_y + height, min_x:min_x + width]
        num = num + 1
        k = cv2.waitKey(0)
        cv2.imwrite(path+'O_'+str(num) + '.bmp' , cut_img)
        print('SAVE AS _', num)


def main():
    global img

    while (1):
        for i in range(5):
            ret, img = cap.read()
        # img=cv2.resize(img,None,fx=0.4,fy=0.4)
        cv2.namedWindow('image')
        cv2.setMouseCallback('image', Rectangular_box)
        cv2.imshow('image', img)
        cv2.waitKey(0)


if __name__ == '__main__':
    main()