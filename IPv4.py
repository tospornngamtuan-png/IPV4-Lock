import pystray
from PIL import Image, ImageDraw
import subprocess
import threading
import time
import tkinter as tk
from tkinter import messagebox
import json
import os

# ชื่อการเชื่อมต่อเน็ตเวิร์ก
INTERFACE_NAME = "Ethernet"
CONFIG_FILE = "ip_config.json"

is_running = True
icon = None

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {"ip": "", "mask": "", "gw": "", "dns1": "", "dns2": ""}

def save_config_file(data):
    try:
        with open(CONFIG_FILE, "w") as f:
            json.dump(data, f)
    except Exception:
        pass

def set_static_ip(ip, mask, gw, dns1, dns2):
    try:
        if not all([ip, mask, gw]):
            return False
            
        cmd_ip = f'netsh interface ipv4 set address name="{INTERFACE_NAME}" static {ip} {mask} {gw}'
        subprocess.run(cmd_ip, shell=True)
        
        if dns1:
            cmd_dns_p = f'netsh interface ipv4 set dnsservers name="{INTERFACE_NAME}" static {dns1} primary'
            subprocess.run(cmd_dns_p, shell=True)
            
        if dns2:
            cmd_dns_s = f'netsh interface ipv4 add dnsservers name="{INTERFACE_NAME}" {dns2} index=2'
            subprocess.run(cmd_dns_s, shell=True)
            
        return True
    except Exception:
        return False

def check_ip_loop(get_config_func):
    global is_running
    while is_running:
        try:
            ip, mask, gw, dns1, dns2 = get_config_func()
            if not ip.strip():
                time.sleep(5)
                continue
                
            cmd_check = f'netsh interface ipv4 show addresses "{INTERFACE_NAME}"'
            result = subprocess.run(cmd_check, capture_output=True, text=True, shell=True)
            
            if ip not in result.stdout:
                set_static_ip(ip, mask, gw, dns1, dns2)
        except Exception:
            pass
        time.sleep(10)

# สร้างไอคอนจำลองสำหรับ Tray
def create_image():
    image = Image.new('RGB', (64, 64), color=(30, 144, 255))
    dc = ImageDraw.Draw(image)
    dc.rectangle((16, 16, 48, 48), fill=(255, 255, 255))
    return image

class IPGuardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("IP Guard System")
        self.root.geometry("380x370")
        self.root.protocol('WM_DELETE_WINDOW', self.hide_window)

        tk.Label(root, text="ตั้งค่า IPv4 และ DNS สำหรับล็อกระบบ", font=("Arial", 12, "bold")).pack(pady=10)

        # โหลดค่าเดิมที่เคยบันทึกไว้
        self.config = load_config()

        # ฟอร์มกรอกข้อมูล
        frame = tk.Frame(root)
        frame.pack(pady=5)

        tk.Label(frame, text="IP Address:").grid(row=0, column=0, sticky="w", padx=5, pady=4)
        self.ent_ip = tk.Entry(frame, width=22)
        self.ent_ip.insert(0, self.config.get("ip", ""))
        self.ent_ip.grid(row=0, column=1, padx=5, pady=4)

        tk.Label(frame, text="Subnet Mask:").grid(row=1, column=0, sticky="w", padx=5, pady=4)
        self.ent_mask = tk.Entry(frame, width=22)
        self.ent_mask.insert(0, self.config.get("mask", ""))
        self.ent_mask.grid(row=1, column=1, padx=5, pady=4)

        tk.Label(frame, text="Gateway:").grid(row=2, column=0, sticky="w", padx=5, pady=4)
        self.ent_gw = tk.Entry(frame, width=22)
        self.ent_gw.insert(0, self.config.get("gw", ""))
        self.ent_gw.grid(row=2, column=1, padx=5, pady=4)

        tk.Label(frame, text="Preferred DNS:").grid(row=3, column=0, sticky="w", padx=5, pady=4)
        self.ent_dns1 = tk.Entry(frame, width=22)
        self.ent_dns1.insert(0, self.config.get("dns1", ""))
        self.ent_dns1.grid(row=3, column=1, padx=5, pady=4)

        tk.Label(frame, text="Alternate DNS:").grid(row=4, column=0, sticky="w", padx=5, pady=4)
        self.ent_dns2 = tk.Entry(frame, width=22)
        self.ent_dns2.insert(0, self.config.get("dns2", ""))
        self.ent_dns2.grid(row=4, column=1, padx=5, pady=4)

        # ปุ่มบันทึก
        btn_save = tk.Button(root, text="บันทึกและเริ่มป้องกัน", bg="green", fg="white", font=("Arial", 10, "bold"), command=self.save_config)
        btn_save.pack(pady=15)

        # เริ่มต้น Background Thread เช็ค IP และ DNS
        self.thread = threading.Thread(target=check_ip_loop, args=(lambda: (self.ent_ip.get(), self.ent_mask.get(), self.ent_gw.get(), self.ent_dns1.get(), self.ent_dns2.get()),), daemon=True)
        self.thread.start()

        # ซ่อนหน้าต่างทันทีเมื่อเปิดโปรแกรม เพื่อให้ลง Tray เบื้องหลัง
        self.root.after(100, self.hide_window)

    def save_config(self):
        ip = self.ent_ip.get().strip()
        mask = self.ent_mask.get().strip()
        gw = self.ent_gw.get().strip()
        dns1 = self.ent_dns1.get().strip()
        dns2 = self.ent_dns2.get().strip()
        
        if not ip or not mask or not gw:
            messagebox.showwarning("แจ้งเตือน", "กรุณากรอก IP Address, Subnet Mask และ Gateway ให้ครบถ้วน")
            return

        # บันทึกลงไฟล์ JSON เพื่อให้จำค่าได้ตลอดไป
        data = {"ip": ip, "mask": mask, "gw": gw, "dns1": dns1, "dns2": dns2}
        save_config_file(data)

        if set_static_ip(ip, mask, gw, dns1, dns2):
            messagebox.showinfo("สำเร็จ", "บันทึกและเปลี่ยนค่า IP / DNS เรียบร้อยแล้ว")
        else:
            messagebox.showerror("ผิดพลาด", "ไม่สามารถตั้งค่าได้ กรุณารันด้วยสิทธิ์ Administrator")

    def hide_window(self):
        self.root.withdraw()
        global icon
        if not icon:
            menu = pystray.Menu(
                pystray.MenuItem('เปิดโปรแกรม', self.show_window),
                pystray.MenuItem('ออก', self.quit_window)
            )
            icon = pystray.Icon("IPGuard", create_image(), "IP Guard Active", menu)
            threading.Thread(target=icon.run, daemon=True).start()

    def show_window(self, icon_obj=None, item=None):
        if icon:
            icon.stop()
            globals()['icon'] = None
        self.root.after(0, self.root.deiconify)

    def quit_window(self, icon_obj=None, item=None):
        global is_running
        is_running = False
        if icon:
            icon.stop()
        self.root.quit()

if __name__ == "__main__":
    root = tk.Tk()
    app = IPGuardApp(root)
    root.mainloop()