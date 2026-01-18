import serial
import time

def send_message_via_serial(port, baudrate, message):
    """
    通过串口发送消息。
    
    :param port: 串口名称，例如 'COM3' 或 '/dev/ttyUSB0'
    :param baudrate: 波特率，例如 9600
    :param message: 要发送的消息字符串
    """
    # 尝试打开串口
    with serial.Serial(port, baudrate, timeout=1) as ser:
        print(f"串口 {port} 已打开，波特率 {baudrate}")
        
        # 发送消息
        ser.write(message.encode())  # 将字符串编码为字节然后发送
        print(f"消息已发送: {message}")
        
        # 等待一小段时间，确保消息发送完成
        time.sleep(1)
        
        # 打印从串口接收到的任何响应
        response = ser.read(ser.in_waiting)
        if response:
            print(f"接收到的响应: {response.decode()}")

# 使用示例
if __name__ == "__main__":
    # 串口名称和波特率根据你的设备和需求进行设置
    port_name = 'COM11'  # 或者 '/dev/ttyUSB0' 等
    baud_rate = 115200
    message_to_send = "B2U1D3B1D2R1D1B3L2F1L3U2B3D1R3U1R3D3R3"
    message_to_send = str(message_to_send)
    #message_to_send = str(len(message_to_send)) + message_to_send # 这里假设我们想要将长度作为前缀

    send_message_via_serial(port_name, baud_rate, message_to_send)