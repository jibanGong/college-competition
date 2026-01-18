import cv2
import os

# 指定包含照片的文件夹路径
folder_path = 'D:\mofang\mofang-2nd (2)\mofang-2nd\datame'  # 请将此路径替换为你的文件夹路径

# 遍历文件夹中的所有文件
for filename in os.listdir(folder_path):
    # 检查文件扩展名是否为.bmp
    if filename.lower().endswith('.bmp'):
        # 构造完整的文件路径
        file_path = os.path.join(folder_path, filename)
        
        # 读取图片
        image = cv2.imread(file_path, cv2.IMREAD_UNCHANGED)
        
        # 检查图片是否正确读取
        if image is not None:
            # 定义新的尺寸 25x25
            new_size = (25, 25)
            
            # 调整图片分辨率
            resized_image = cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)
            
            # 构造保存的文件名，保持原始文件名但替换扩展名
            save_filename = filename[:-4] + '_25x25.bmp'  # 去掉原扩展名并添加新扩展名
            save_path = os.path.join(folder_path, save_filename)
            
            # 保存图片
            cv2.imwrite(save_path, resized_image)
            print(f'Image saved as {save_path}')
        else:
            print(f'Error: The image at {file_path} could not be read or is not supported.')
    else:
        print(f'Skipped non-bmp file: {filename}')

print("Image processing complete.")