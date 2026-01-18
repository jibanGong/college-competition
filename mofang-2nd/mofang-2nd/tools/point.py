import cv2


cap = cv2.VideoCapture(0, cv2.CAP_ANY)  
cap.set(cv2.CAP_PROP_AUTO_WB, 0)
cap.set(cv2.CAP_PROP_CONTRAST, 70)
cap.set(cv2.CAP_PROP_SATURATION, 80)
cap.set(cv2.CAP_PROP_BRIGHTNESS, 50)
cap.set(cv2.CAP_PROP_WHITE_BALANCE_RED_V, 60)
cap.set(cv2.CAP_PROP_WHITE_BALANCE_BLUE_U, -60)


while True:
    _,img = cap.read()
    cv2.imshow("img",img)
    # if ord("w") == cv2.waitKey(8):
    if ord("w") == cv2.waitKey(8) & 0xff:
        cv2.imwrite("point.jpg",img)
        print("已成功写入")
    key = cv2.waitKey(10)
    if key == 27:
        break
cap.release()
cv2.destroyAllWindows()

cv2.namedWindow('label')
locationData = []


def callback(event,x,y,flags,param):
    global locationData, img, n
    if event == cv2.EVENT_LBUTTONDOWN:
        cv2.line(img,(x,y),(x,y),(255,0,0),1)
        print(str(n)+'next point')
        #locationData.append('(' + str(x) + ',' + str(y) + ')' + ',')
        #locationData.append(f'({x},{y}),')
        locationData.append((x, y))
        n += 1


cv2.setMouseCallback('label',callback)

for i in range(1):
    n=0
    img = cv2.imread('point.jpg')
    print('.')
    while n < 9:
        cv2.imshow("label", img)
        cv2.waitKey(50)
"""
f = open('locationData.txt', 'w')
for point in locationData:
    f.write(f"{point[0]},{point[1]}\n")
# f.writelines(locationData)
"""
# 将坐标保存到文件
with open('locationData.txt', 'w') as f:
    for point in locationData:
        #f.write(f"{point[0]},{point[1]}\n")
        f.write('(' + str(point[0]) + ',' + str(point[1]) + ')' + ',')
f.close()
print("坐标已保存到locationData.txt")

