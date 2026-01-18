import socket
import time

import cv2
#import twophase.solver as sv # type: ignore
import kociemba
import serial
#from PyCameraList.camera_device import list_video_devices # type: ignore
from serial.tools import list_ports

from color_function import cubesort, colorpre

import os
os.environ["OPENCV_VIDEOIO_MSMF_ENABLE_HW_TRANSFORMS"] = "0"

def list_viedo_devices():
    index = 0
    devices = []
    while True:
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
        if not cap.read()[0]:
            break
        else:
            devices.append(index)
        cap.release()
        index += 1
    return devices

# 创建一个TCP/IP套接字
client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)

# serial initial auto
# try:
#     plist = list_ports.comports()
#     for p in plist:
#         print(p)
#     ports = [p.name for p in plist]
#     strports = "".join(ports)
#     # 如果串口打开不成功改一下这里的波特率 然后  第 一 次 才能成功= =（我也不知道是什么玄学问题但是就这样）/update 6.27
#     # 可能的原因是因为没有开机就插上拓展坞就会出现这个问题= =/update 6.30
#     ser = serial.Serial(strports, 19200, timeout=1)
#     if (ser.isOpen() == True):
#         print("串口打开成功")
# except Exception as exc:
#     print("串口打开异常", exc)

try:
    plist = list_ports.comports()
    for p in plist:
        print(p)
    ports = [p.device for p in plist]  # 获取所有串口的名称
    if ports:  # 检查是否有串口设备
        ser = serial.Serial(ports[0], 115200, timeout=1)  # 使用第一个串口
        if ser.isOpen():
            print("串口打开成功")
    else:
        print("未找到串口设备")
except Exception as exc:
    print("串口打开异常", exc)

# camera initial auto
capu = cv2.VideoCapture(2, cv2.CAP_ANY)  # up camera
capl = cv2.VideoCapture(3, cv2.CAP_ANY)  # left camera
capr = cv2.VideoCapture(0, cv2.CAP_ANY)  # right camera
capd = cv2.VideoCapture(1, cv2.CAP_ANY)  # down camera
#  白平衡的调节
capu.set(cv2.CAP_PROP_AUTO_WB, 0)
capl.set(cv2.CAP_PROP_AUTO_WB, 0)
capr.set(cv2.CAP_PROP_AUTO_WB, 1)
capd.set(cv2.CAP_PROP_AUTO_WB, 0)
# 对比度的调节
capu.set(cv2.CAP_PROP_CONTRAST, 100)
capl.set(cv2.CAP_PROP_CONTRAST, 85)
capr.set(cv2.CAP_PROP_CONTRAST, 90)
capd.set(cv2.CAP_PROP_CONTRAST, 100)
#亮度的调节
capl.set(cv2.CAP_PROP_BRIGHTNESS, 20)
capr.set(cv2.CAP_PROP_BRIGHTNESS, 20)
capu.set(cv2.CAP_PROP_BRIGHTNESS, 100)
capd.set(cv2.CAP_PROP_BRIGHTNESS, 60)
#饱和度的调节
capu.set(cv2.CAP_PROP_SATURATION, 80)
capl.set(cv2.CAP_PROP_SATURATION, 90)
capr.set(cv2.CAP_PROP_SATURATION, 80)
capd.set(cv2.CAP_PROP_SATURATION, 100)
# 设置红色通道增益
capd.set(cv2.CAP_PROP_WHITE_BALANCE_RED_V, 80)
capu.set(cv2.CAP_PROP_WHITE_BALANCE_RED_V, 80)
capl.set(cv2.CAP_PROP_WHITE_BALANCE_RED_V, 90)
#capr.set(cv2.CAP_PROP_WHITE_BALANCE_RED_V, 80)
# 设置蓝色通道增益
capd.set(cv2.CAP_PROP_WHITE_BALANCE_BLUE_U, -80)
capu.set(cv2.CAP_PROP_WHITE_BALANCE_BLUE_U, -80)
capl.set(cv2.CAP_PROP_WHITE_BALANCE_BLUE_U, -80)
#capr.set(cv2.CAP_PROP_WHITE_BALANCE_BLUE_U, -80)



cameras = list_viedo_devices()
#
#print(dict(cameras))
cameras_dict = {index: f"Camera {index}" for index in cameras}
print(cameras_dict)
# i=0
# for i in range(len(cameras)):
#     if cameras[i][1]=='CAMRIGHT':
#         cap=cv2.VideoCapture(cameras[i][0],cv2.CAP_DSHOW)#up camera
#     if cameras[i][1]=='LRCP 720P':
#         capl=cv2.VideoCapture(cameras[i][0],cv2.CAP_DSHOW)#left camera
#     if cameras[i][1]=='CAMLEFT':    
#         capr=cv2.VideoCapture(cameras[i][0],cv2.CAP_DSHOW)#right camera
#     if cameras[i][1]=='CAMDOWN':    
#         capd=cv2.VideoCapture(cameras[i][0],cv2.CAP_DSHOW)#down camera



#main loop
if __name__ == "__main__":
    for i in range(10):  # 防止开机读到奇怪的东西
        ret, photo1 = capu.read()
        ret, photo2 = capl.read()
        ret, photo3 = capr.read()
        ret, photo4 = capd.read()
    # cube defination
    COLOR = colorpre()
    CUBE = cubesort()
    color_serial = []
    while 1:
        # main circle
        ret, photo1 = capu.read()
        ret, photo2 = capl.read()
        ret, photo3 = capr.read()
        ret, photo4 = capd.read()
        color_serial.append(CUBE.colorscan(photo1, 2))  # up=2,left=3,right=0,down=1
        color_serial.append(CUBE.colorscan(photo2, 3))
        color_serial.append(CUBE.colorscan(photo3, 0))
        color_serial.append(CUBE.colorscan(photo4, 1))
        print(color_serial)
        sequence = CUBE.translate_camshot(color_serial)
        cv2.imshow("img1", photo1)
        cv2.imshow("img3", photo3)
        cv2.imshow("img2", photo2)
        cv2.imshow("img4", photo4)
        cv2.waitKey(1)
        if sequence == -1:
            print("FAILED, RETRYING")
            color_serial.clear()
        else:

            t1 = time.time()
            
            #seqq = sv.solve(sequence, 19, 2)  # 90->1 180->2 -90->3
            #print(seqq)
            #dat2 = CUBE.translate_for_CUBE_uart(seqq)
            seq=kociemba.solve(sequence)
            print(seq)
            dat = CUBE.translate_for_uart(seq)
            print(dat)
            # print(dat)
            # 确保 dat2 是字符串类型
            dat = str(dat)
            #dat = str(len(dat)) + dat # 这里假设我们想要将长度作为前缀
            # ser.write(dat)
            ser.write(str(dat).encode("utf-8"))
                    
            # dat2=CUBE.translate_for_uart("D2 L2 B2 D2 B2 R D2 B2 R2 U' L' B' D2 U2 L' B' F D' F")
            # dat2=chr(len(dat2))+dat2
            # ser.write(str(dat2).encode("utf-8"))
            exit(0)
 