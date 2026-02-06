import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk, font
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import urllib.parse
import threading
import time
from datetime import datetime
import json
import os

# ================== CONFIGURATION ==================
CONFIG_FILE = "whatsapp_config.json"

# ================== AUTOMATION FUNCTION ==================

def automate():
    # Disable start button during automation
    start_btn.config(state=tk.DISABLED, bg="#4a7a8c")
    status_label.config(text="Status: Running...", fg="#4CAF50")
    
    numbers = phone_box.get("1.0", tk.END).strip().splitlines()
    message = msg_entry.get("1.0", tk.END).strip()
    
    # Load delay from settings
    try:
        delay = int(delay_var.get())
    except:
        delay = 7
        log("⚠ Using default delay: 7 seconds")

    if not numbers or not message:
        messagebox.showerror("Error", "Enter phone numbers and message")
        start_btn.config(state=tk.NORMAL, bg="#4CAF50")
        status_label.config(text="Status: Ready", fg="#757575")
        return

    # Filter out empty lines and comments
    numbers = [n.strip() for n in numbers if n.strip() and not n.startswith('#')]
    
    if not numbers:
        messagebox.showerror("Error", "No valid phone numbers found")
        start_btn.config(state=tk.NORMAL, bg="#4CAF50")
        status_label.config(text="Status: Ready", fg="#757575")
        return

    log(f"Starting automation for {len(numbers)} number(s)...", "info")
    log(f"Delay between messages: {delay} seconds", "info")

    encoded_msg = urllib.parse.quote(message)

    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-logging")
    options.add_argument("--log-level=3")
    options.add_experimental_option("excludeSwitches", ["enable-logging"])
    
    # Optional: Add headless mode option
    if headless_var.get():
        options.add_argument("--headless=new")
        log("Running in headless mode", "warning")

    try:
        driver = webdriver.Chrome(options=options)
    except Exception as e:
        log(f"❌ ChromeDriver error: {str(e)}", "error")
        log("Put chromedriver.exe in script folder or C:\\Windows", "error")
        start_btn.config(state=tk.NORMAL, bg="#4CAF50")
        status_label.config(text="Status: Failed", fg="#F44336")
        return

    wait = WebDriverWait(driver, 60)

    driver.get("https://web.whatsapp.com/")
    log("Waiting for WhatsApp login (scan QR if needed)...", "info")

    try:
        wait.until(
            EC.presence_of_element_located(
                (By.XPATH, '//div[@contenteditable="true"]')
            )
        )
    except:
        log("❌ Login timeout - Please scan QR code within 60 seconds", "error")
        driver.quit()
        start_btn.config(state=tk.NORMAL, bg="#4CAF50")
        status_label.config(text="Status: Timeout", fg="#FF9800")
        return

    log("Login successful ✔", "success")
    log("Stabilizing WhatsApp UI...", "info")
    time.sleep(5)

    successful = 0
    failed = 0
    
    progress_bar['maximum'] = len(numbers)
    progress_bar['value'] = 0
    
    for idx, number in enumerate(numbers, 1):
        try:
            # Update progress
            progress_bar['value'] = idx
            progress_label.config(text=f"Processing: {idx}/{len(numbers)}")
            app.update_idletasks()
            
            log(f"[{idx}/{len(numbers)}] Opening chat for {number}...", "info")

            url = f"https://web.whatsapp.com/send?phone={number}&text={encoded_msg}"
            driver.get(url)

            wait.until(
                EC.presence_of_element_located(
                    (By.XPATH, '//footer//div[@contenteditable="true"]')
                )
            )

            time.sleep(2)
            
            # Try multiple ways to send the message
            try:
                box = driver.find_element(
                    By.XPATH, '//footer//div[@contenteditable="true"]'
                )
                box.send_keys(Keys.ENTER)
            except:
                # Alternative method
                send_btn = driver.find_element(
                    By.XPATH, '//button[@aria-label="Send"]'
                )
                send_btn.click()

            log(f"✅ Message sent to {number}", "success")
            successful += 1
            time.sleep(delay)

        except Exception as e:
            log(f"❌ Failed for {number}: {str(e)}", "error")
            failed += 1
            time.sleep(5)

    driver.quit()
    
    # Update progress bar to complete
    progress_bar['value'] = len(numbers)
    progress_label.config(text="Completed")
    
    log(f"\n{'='*50}", "info")
    log(f"Automation Completed! 🚀", "success")
    log(f"Successful: {successful}", "success")
    log(f"Failed: {failed}", "error" if failed > 0 else "success")
    log(f"{'='*50}", "info")
    
    # Save successful numbers to file
    if successful > 0:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"sent_numbers_{timestamp}.txt"
        with open(filename, 'w') as f:
            for num in numbers[:successful]:
                f.write(num + '\n')
        log(f"Successful numbers saved to: {filename}", "info")
    
    start_btn.config(state=tk.NORMAL, bg="#4CAF50")
    status_label.config(text="Status: Completed", fg="#2196F3")

# ================== THREAD HANDLER ==================

def start_thread():
    threading.Thread(target=automate, daemon=True).start()

def log(text, log_type="normal"):
    timestamp = datetime.now().strftime("%H:%M:%S")
    
    # Set color based on log type
    if log_type == "error":
        color = "#F44336"  # Red
        prefix = "[ERROR] "
    elif log_type == "success":
        color = "#4CAF50"  # Green
        prefix = "[SUCCESS] "
    elif log_type == "warning":
        color = "#FF9800"  # Orange
        prefix = "[WARNING] "
    elif log_type == "info":
        color = "#2196F3"  # Blue
        prefix = "[INFO] "
    else:
        color = "#FFFFFF"  # White
        prefix = ""
    
    log_box.configure(state='normal')
    log_box.insert(tk.END, f"[{timestamp}] {prefix}{text}\n", log_type)
    log_box.tag_config(log_type, foreground=color)
    log_box.see(tk.END)
    log_box.configure(state='disabled')

# ================== UTILITY FUNCTIONS ==================

def save_config():
    config = {
        "delay": delay_var.get(),
        "headless": headless_var.get(),
        "phone_numbers": phone_box.get("1.0", tk.END).strip(),
        "message": msg_entry.get("1.0", tk.END).strip()
    }
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f)
        log("Configuration saved", "success")
    except Exception as e:
        log(f"Failed to save config: {str(e)}", "error")

def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
            
            delay_var.set(config.get("delay", "7"))
            headless_var.set(config.get("headless", False))
            phone_box.delete("1.0", tk.END)
            phone_box.insert("1.0", config.get("phone_numbers", ""))
            msg_entry.delete("1.0", tk.END)
            msg_entry.insert("1.0", config.get("message", ""))
            
            log("Configuration loaded", "success")
        except Exception as e:
            log(f"Failed to load config: {str(e)}", "error")

def clear_log():
    log_box.configure(state='normal')
    log_box.delete("1.0", tk.END)
    log_box.configure(state='disabled')
    log("Log cleared", "info")

def show_instructions():
    instructions = """
=== INSTRUCTIONS ===
1. Enter phone numbers with country code (one per line)
   Example: +1234567890
2. Type your message in the message box
3. Set delay between messages (recommended: 5-10 seconds)
4. Click 'Start Automation'
5. Scan QR code when WhatsApp Web opens

Tips:
• Add '#' at line start to comment out numbers
• Use headless mode for background operation
• Save configuration for future use
• Check logs for detailed progress
    """
    messagebox.showinfo("Instructions", instructions)

# ================== ADVANCED GUI ==================

app = tk.Tk()
app.title("WhatsApp Automation Suite v2.0")
app.geometry("900x750")
app.resizable(True, True)

# Configure style
style = ttk.Style()
style.theme_use('clam')

# Configure colors
bg_color = "#1e1e2e"
fg_color = "#cdd6f4"
accent_color = "#89b4fa"
success_color = "#a6e3a1"
error_color = "#f38ba8"

app.configure(bg=bg_color)

# Custom fonts
title_font = font.Font(family="Segoe UI", size=20, weight="bold")
label_font = font.Font(family="Segoe UI", size=10)
button_font = font.Font(family="Segoe UI", size=11, weight="bold")

# ================== HEADER FRAME ==================
header_frame = tk.Frame(app, bg=bg_color, height=80)
header_frame.pack(fill="x", pady=(0, 10))

tk.Label(
    header_frame,
    text="📱 WhatsApp Automation Suite",
    font=title_font,
    bg=bg_color,
    fg=accent_color
).pack(side=tk.LEFT, padx=20)

# Status label
status_label = tk.Label(
    header_frame,
    text="Status: Ready",
    font=label_font,
    bg=bg_color,
    fg="#757575"
)
status_label.pack(side=tk.RIGHT, padx=20)

# ================== MAIN CONTAINER ==================
main_container = tk.Frame(app, bg=bg_color)
main_container.pack(fill="both", expand=True, padx=20, pady=10)

# ================== LEFT PANEL ==================
left_panel = tk.Frame(main_container, bg=bg_color)
left_panel.pack(side=tk.LEFT, fill="both", expand=True, padx=(0, 10))

# Phone Numbers Frame
phone_frame = tk.LabelFrame(
    left_panel,
    text="📞 Phone Numbers",
    font=label_font,
    bg=bg_color,
    fg=fg_color,
    relief=tk.GROOVE,
    bd=2
)
phone_frame.pack(fill="both", expand=True, pady=(0, 10))

phone_box = scrolledtext.ScrolledText(
    phone_frame,
    height=8,
    bg="#313244",
    fg=fg_color,
    insertbackground=fg_color,
    font=("Consolas", 10),
    relief=tk.FLAT
)
phone_box.pack(fill="both", expand=True, padx=5, pady=5)

# Message Frame
msg_frame = tk.LabelFrame(
    left_panel,
    text="💬 Message Content",
    font=label_font,
    bg=bg_color,
    fg=fg_color,
    relief=tk.GROOVE,
    bd=2
)
msg_frame.pack(fill="both", expand=True, pady=(0, 10))

msg_entry = scrolledtext.ScrolledText(
    msg_frame,
    height=8,
    bg="#313244",
    fg=fg_color,
    insertbackground=fg_color,
    font=("Consolas", 10),
    relief=tk.FLAT
)
msg_entry.pack(fill="both", expand=True, padx=5, pady=5)

# ================== RIGHT PANEL ==================
right_panel = tk.Frame(main_container, bg=bg_color)
right_panel.pack(side=tk.RIGHT, fill="both", expand=True, padx=(10, 0))

# Settings Frame
settings_frame = tk.LabelFrame(
    right_panel,
    text="⚙️ Settings",
    font=label_font,
    bg=bg_color,
    fg=fg_color,
    relief=tk.GROOVE,
    bd=2,
    height=150
)
settings_frame.pack(fill="x", pady=(0, 10))

# Settings content
settings_content = tk.Frame(settings_frame, bg=bg_color)
settings_content.pack(fill="x", padx=10, pady=10)

# Delay setting
tk.Label(
    settings_content,
    text="Delay (seconds):",
    bg=bg_color,
    fg=fg_color,
    font=label_font
).grid(row=0, column=0, sticky="w", pady=5)

delay_var = tk.StringVar(value="7")
delay_spin = tk.Spinbox(
    settings_content,
    from_=1,
    to=60,
    textvariable=delay_var,
    width=10,
    bg="#313244",
    fg=fg_color,
    relief=tk.FLAT
)
delay_spin.grid(row=0, column=1, padx=10, pady=5)

# Headless mode checkbox
headless_var = tk.BooleanVar()
headless_cb = tk.Checkbutton(
    settings_content,
    text="Run in headless mode",
    variable=headless_var,
    bg=bg_color,
    fg=fg_color,
    selectcolor=bg_color,
    activebackground=bg_color,
    activeforeground=fg_color,
    font=label_font
)
headless_cb.grid(row=1, column=0, columnspan=2, sticky="w", pady=5)

# Progress Frame
progress_frame = tk.LabelFrame(
    right_panel,
    text="📊 Progress",
    font=label_font,
    bg=bg_color,
    fg=fg_color,
    relief=tk.GROOVE,
    bd=2,
    height=100
)
progress_frame.pack(fill="x", pady=(0, 10))

progress_bar = ttk.Progressbar(
    progress_frame,
    mode='determinate',
    length=200
)
progress_bar.pack(padx=20, pady=10, fill="x")

progress_label = tk.Label(
    progress_frame,
    text="Ready to start",
    bg=bg_color,
    fg=fg_color,
    font=label_font
)
progress_label.pack(pady=(0, 10))

# ================== CONTROL BUTTONS ==================
control_frame = tk.Frame(right_panel, bg=bg_color)
control_frame.pack(fill="x", pady=(0, 10))

# Button style
button_style = {
    'font': button_font,
    'bd': 0,
    'relief': tk.FLAT,
    'cursor': 'hand2',
    'padx': 20,
    'pady': 10
}

start_btn = tk.Button(
    control_frame,
    text="🚀 Start Automation",
    bg="#4CAF50",
    fg="white",
    command=start_thread,
    **button_style
)
start_btn.pack(side=tk.LEFT, padx=(0, 5), fill="x", expand=True)

save_btn = tk.Button(
    control_frame,
    text="💾 Save Config",
    bg="#2196F3",
    fg="white",
    command=save_config,
    **button_style
)
save_btn.pack(side=tk.LEFT, padx=5, fill="x", expand=True)

load_btn = tk.Button(
    control_frame,
    text="📂 Load Config",
    bg="#FF9800",
    fg="white",
    command=load_config,
    **button_style
)
load_btn.pack(side=tk.LEFT, padx=5, fill="x", expand=True)

clear_btn = tk.Button(
    control_frame,
    text="🗑️ Clear Log",
    bg="#F44336",
    fg="white",
    command=clear_log,
    **button_style
)
clear_btn.pack(side=tk.LEFT, padx=(5, 0), fill="x", expand=True)

# Help button
help_btn = tk.Button(
    right_panel,
    text="❓ Instructions",
    bg="#9C27B0",
    fg="white",
    command=show_instructions,
    **button_style
)
help_btn.pack(fill="x", pady=(0, 10))

# ================== LOG FRAME ==================
log_frame = tk.LabelFrame(
    app,
    text="📝 Activity Log",
    font=label_font,
    bg=bg_color,
    fg=fg_color,
    relief=tk.GROOVE,
    bd=2
)
log_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))

log_box = scrolledtext.ScrolledText(
    log_frame,
    height=12,
    bg="#181825",
    fg=fg_color,
    insertbackground=fg_color,
    font=("Consolas", 9),
    relief=tk.FLAT,
    state='disabled'
)
log_box.pack(fill="both", expand=True, padx=5, pady=5)

# Configure tags for colored log
for tag in ['normal', 'error', 'success', 'warning', 'info']:
    log_box.tag_config(tag)

# ================== FOOTER ==================
footer = tk.Frame(app, bg=bg_color, height=30)
footer.pack(fill="x", side=tk.BOTTOM)

tk.Label(
    footer,
    text="⚠️ Use responsibly | Not affiliated with WhatsApp",
    bg=bg_color,
    fg="#888888",
    font=("Segoe UI", 8)
).pack(pady=5)

# ================== INITIALIZATION ==================
def on_closing():
    if messagebox.askokcancel("Quit", "Do you want to quit?"):
        save_config()
        app.destroy()

app.protocol("WM_DELETE_WINDOW", on_closing)

# Load saved configuration
load_config()

# Initial log message
log("WhatsApp Automation Suite initialized", "info")
log("Ready to start automation", "success")

# Center the window
app.update_idletasks()
width = app.winfo_width()
height = app.winfo_height()
x = (app.winfo_screenwidth() // 2) - (width // 2)
y = (app.winfo_screenheight() // 2) - (height // 2)
app.geometry(f'{width}x{height}+{x}+{y}')

app.mainloop()
