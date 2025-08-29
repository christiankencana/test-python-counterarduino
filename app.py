import tkinter as tk
from tkinter import ttk, messagebox
import serial
import serial.tools.list_ports
import threading
import time
import requests
import json

class CounterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🔢 Arduino Counter App")
        self.root.geometry("1280x720")
        # self.root.minsize(800, 600)
        self.fullscreen = True
        self.root.resizable(False, False)
        
        # Configure style
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        self.serial_conn = None
        self.counter_value = 0
        self.arduino_connected = False
        self.last_action = ""
        self.node_red_url = "http://localhost:1880/counter"
        self.current_port = None
        self.monitoring = True
        
        self.setup_ui()
        self.start_monitoring()
        
    def setup_ui(self):
        # Main container with gradient-like background
        main_container = tk.Frame(self.root, bg='#f0f0f0')
        main_container.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Header frame
        header_frame = tk.Frame(main_container, bg='#2c3e50', relief='raised', bd=2)
        header_frame.pack(fill='x', pady=(0, 10))
        
        # Title
        title_label = tk.Label(header_frame, text="🔢 Arduino Counter System", 
                              font=("Arial", 16, "bold"), fg='white', bg='#2c3e50')
        title_label.pack(pady=10)
        
        # Connection status frame
        status_frame = tk.Frame(main_container, bg='#ecf0f1', relief='groove', bd=2)
        status_frame.pack(fill='x', pady=(0, 10))
        
        self.connection_var = tk.StringVar(value="🔍 Searching for Arduino...")
        self.connection_label = tk.Label(status_frame, textvariable=self.connection_var, 
                                        font=("Arial", 11, "bold"), bg='#ecf0f1')
        self.connection_label.pack(pady=8)
        
        # Port info
        self.port_var = tk.StringVar(value="Port: Not connected")
        port_label = tk.Label(status_frame, textvariable=self.port_var, 
                             font=("Arial", 9), bg='#ecf0f1', fg='#7f8c8d')
        port_label.pack(pady=(0, 8))
        
        # Debug info - tambahan untuk troubleshooting
        self.debug_var = tk.StringVar(value="Debug: Checking ports...")
        debug_label = tk.Label(status_frame, textvariable=self.debug_var, 
                              font=("Arial", 8), bg='#ecf0f1', fg='#95a5a6')
        debug_label.pack(pady=(0, 8))
        
        # Counter display frame
        counter_frame = tk.Frame(main_container, bg='#3498db', relief='raised', bd=3)
        counter_frame.pack(fill='x', pady=(0, 15))
        
        counter_title = tk.Label(counter_frame, text="Current Counter Value", 
                                font=("Arial", 12, "bold"), fg='white', bg='#3498db')
        counter_title.pack(pady=(10, 5))
        
        self.counter_var = tk.StringVar(value="0")
        self.counter_display = tk.Label(counter_frame, textvariable=self.counter_var, 
                                       font=("Arial", 32, "bold"), fg='#fff', bg='#3498db')
        self.counter_display.pack(pady=(0, 10))
        
        # Control buttons frame
        control_frame = tk.Frame(main_container, bg='#f0f0f0')
        control_frame.pack(fill='x', pady=(0, 15))
        
        # Button style configuration
        self.style.configure("Green.TButton", background="#27ae60")
        self.style.configure("Red.TButton", background="#e74c3c")
        self.style.configure("Blue.TButton", background="#3498db")
        self.style.configure("Orange.TButton", background="#f39c12")
        self.style.configure("Purple.TButton", background="#9b59b6")
        
        btn_frame = tk.Frame(control_frame, bg='#f0f0f0')
        btn_frame.pack()
        
        self.increment_btn = ttk.Button(btn_frame, text="➕ Increment", 
                                       command=self.increment, state="disabled",
                                       style="Green.TButton", width=12)
        self.increment_btn.grid(row=0, column=0, padx=8, pady=5)
        
        self.decrement_btn = ttk.Button(btn_frame, text="➖ Decrement", 
                                       command=self.decrement, state="disabled",
                                       style="Red.TButton", width=12)
        self.decrement_btn.grid(row=0, column=1, padx=8, pady=5)
        
        self.reset_btn = ttk.Button(btn_frame, text="🔄 Reset", 
                                   command=self.reset, state="disabled",
                                   style="Orange.TButton", width=12)
        self.reset_btn.grid(row=0, column=2, padx=8, pady=5)
        
        # Manual refresh button untuk debugging
        self.refresh_btn = ttk.Button(btn_frame, text="🔍 Refresh", 
                                     command=self.manual_refresh,
                                     style="Purple.TButton", width=12)
        self.refresh_btn.grid(row=1, column=1, padx=8, pady=5)
        
        # Action status frame
        action_frame = tk.Frame(main_container, bg='#ecf0f1', relief='groove', bd=1)
        action_frame.pack(fill='x', pady=(0, 15))
        
        action_title = tk.Label(action_frame, text="📝 Activity Log", 
                               font=("Arial", 10, "bold"), bg='#ecf0f1')
        action_title.pack(pady=(8, 5))
        
        self.action_var = tk.StringVar(value="🔍 Waiting for Arduino connection...")
        self.action_display = tk.Label(action_frame, textvariable=self.action_var, 
                                      font=("Arial", 9), bg='#ecf0f1', fg='#2c3e50',
                                      wraplength=450)
        self.action_display.pack(pady=(0, 8))
        
        # Database frame
        db_frame = tk.Frame(main_container, bg='#f8f9fa', relief='groove', bd=2)
        db_frame.pack(fill='x', pady=(0, 10))
        
        db_title = tk.Label(db_frame, text="💾 Database Operations", 
                           font=("Arial", 11, "bold"), bg='#f8f9fa')
        db_title.pack(pady=(10, 5))
        
        self.send_btn = ttk.Button(db_frame, text="📤 Send to Database", 
                                  command=self.send_to_node_red, state="disabled",
                                  style="Blue.TButton", width=25)
        self.send_btn.pack(pady=(0, 15))
        
        # Footer with auto-reconnect info
        footer_frame = tk.Frame(main_container, bg='#f0f0f0')
        footer_frame.pack(fill='x')
        
        footer_text = tk.Label(footer_frame, 
                              text="🔄 Auto-detection enabled | Arduino will be detected automatically",
                              font=("Arial", 8), fg='#7f8c8d', bg='#f0f0f0')
        footer_text.pack()
    
    def find_arduino_port(self):
        """Find Arduino port with priority to COM6 and known Arduino ports"""
        try:
            ports = serial.tools.list_ports.comports()
            
            # Debug: tampilkan semua port yang terdeteksi
            port_list = []
            arduino_candidates = []
            
            for port in ports:
                port_info = f"{port.device}: {port.description}"
                port_list.append(port_info)
                print(f"Found port: {port_info}")  # Debug print
                
                # Prioritas 1: COM6 (port Arduino yang Anda sebutkan)
                if port.device == "COM6":
                    print(f"Found COM6 Arduino: {port.device} - {port.description}")
                    arduino_candidates.append((port.device, port.description, 1))  # Priority 1 (highest)
                
                # Prioritas 2: Arduino keywords
                elif any(keyword in port.description.lower() for keyword in 
                        ['arduino', 'ch340', 'ch341', 'ftdi', 'usb-serial']):
                    print(f"Found Arduino by keyword: {port.device} - {port.description}")
                    arduino_candidates.append((port.device, port.description, 2))  # Priority 2
                
                # Prioritas 3: Generic USB/Serial
                elif any(keyword in port.description.lower() for keyword in 
                        ['usb', 'serial', 'uart']):
                    print(f"Found USB/Serial device: {port.device} - {port.description}")
                    arduino_candidates.append((port.device, port.description, 3))  # Priority 3
            
            # Sort by priority (lower number = higher priority)
            arduino_candidates.sort(key=lambda x: x[2])
            
            # Update debug info
            if port_list:
                debug_text = f"Available ports: {', '.join([p.split(':')[0] for p in port_list])}"
                if arduino_candidates:
                    debug_text += f" | Arduino candidate: {arduino_candidates[0][0]}"
                self.debug_var.set(debug_text)
            else:
                self.debug_var.set("Debug: No COM ports found")
            
            # Return the highest priority Arduino candidate
            if arduino_candidates:
                best_candidate = arduino_candidates[0]
                print(f"Selected Arduino: {best_candidate[0]} - {best_candidate[1]} (Priority: {best_candidate[2]})")
                return best_candidate[0], best_candidate[1]
                
            return None, None
            
        except Exception as e:
            print(f"Error finding ports: {e}")
            self.debug_var.set(f"Debug: Error - {str(e)}")
            return None, None
    
    def manual_refresh(self):
        """Manual refresh untuk debugging"""
        print("Manual refresh triggered")  # Debug
        port, description = self.find_arduino_port()
        if port:
            self.action_var.set(f"🔍 Found Arduino on {port} - {description}")
            if not self.arduino_connected or port != self.current_port:
                print(f"Connecting to found Arduino: {port}")  # Debug
                self.connect_arduino(port, description)
            else:
                self.action_var.set(f"✅ Already connected to {port}")
        else:
            # Tampilkan semua port yang ada
            ports = serial.tools.list_ports.comports()
            if ports:
                all_ports = ", ".join([p.device for p in ports])
                self.action_var.set(f"🔍 No Arduino detected. Available ports: {all_ports}")
            else:
                self.action_var.set("🔍 No COM ports found")
    
    def start_monitoring(self):
        """Start background thread to monitor Arduino connection"""
        def monitor_connection():
            print("Monitoring started")  # Debug
            while self.monitoring:
                try:
                    port, description = self.find_arduino_port()
                    
                    # Check if Arduino status changed
                    if port and not self.arduino_connected:
                        print(f"New Arduino detected: {port}")  # Debug
                        # New Arduino detected
                        self.connect_arduino(port, description)
                        
                    elif port and self.arduino_connected and port != self.current_port:
                        print(f"Arduino port changed from {self.current_port} to {port}")  # Debug
                        # Arduino moved to different port
                        self.connect_arduino(port, description)
                        
                    elif not port and self.arduino_connected:
                        print("Arduino disconnected")  # Debug
                        # Arduino disconnected
                        self.handle_disconnection()
                        
                    elif self.arduino_connected and self.serial_conn:
                        # Check if current connection is still valid
                        try:
                            if not self.serial_conn.is_open:
                                print("Serial connection closed")  # Debug
                                self.handle_disconnection()
                        except Exception as e:
                            print(f"Serial connection error: {e}")  # Debug
                            self.handle_disconnection()
                            
                except Exception as e:
                    print(f"Monitor error: {e}")
                    
                time.sleep(2)  # Check every 2 seconds
        
        monitor_thread = threading.Thread(target=monitor_connection, daemon=True)
        monitor_thread.start()
    
    def connect_arduino(self, port, description):
        """Connect to Arduino with given port"""
        try:
            print(f"Attempting to connect to {port}")  # Debug
            
            # Close existing connection
            if self.serial_conn and self.serial_conn.is_open:
                print("Closing existing connection")  # Debug
                self.serial_conn.close()
                time.sleep(0.5)
                
            self.serial_conn = serial.Serial(port, 9600, timeout=1)
            time.sleep(2)  # Wait for Arduino to initialize
            
            self.arduino_connected = True
            self.current_port = port
            
            # Update UI
            self.connection_var.set("✅ Arduino Connected & Ready")
            self.connection_label.config(fg='#27ae60')
            self.port_var.set(f"Port: {port} ({description})")
            self.debug_var.set(f"Debug: Connected successfully to {port}")
            self.action_var.set(f"🔗 Connected to Arduino on {port}")
            
            self.enable_buttons()
            self.start_arduino_communication()
            
            print(f"Successfully connected to {port}")  # Debug
            
        except Exception as e:
            print(f"Connection error: {e}")  # Debug
            self.handle_connection_error(str(e))
    
    def handle_disconnection(self):
        """Handle Arduino disconnection"""
        print("Handling disconnection")  # Debug
        self.arduino_connected = False
        self.current_port = None
        
        if self.serial_conn and self.serial_conn.is_open:
            try:
                self.serial_conn.close()
            except:
                pass
            
        # Update UI
        self.connection_var.set("❌ Arduino Disconnected")
        self.connection_label.config(fg='#e74c3c')
        self.port_var.set("Port: Not connected")
        self.debug_var.set("Debug: Arduino disconnected")
        self.action_var.set("⚠️ Arduino disconnected - Please reconnect Arduino")
        
        self.disable_buttons()
    
    def handle_connection_error(self, error):
        """Handle connection errors"""
        print(f"Handling connection error: {error}")  # Debug
        self.arduino_connected = False
        self.current_port = None
        
        self.connection_var.set("⚠️ Connection Failed")
        self.connection_label.config(fg='#e74c3c')
        self.port_var.set("Port: Connection error")
        self.debug_var.set(f"Debug: Error - {error}")
        self.action_var.set(f"❌ Connection error: {error}")
        
        self.disable_buttons()
    
    def enable_buttons(self):
        """Enable all control buttons"""
        self.increment_btn.config(state="normal")
        self.decrement_btn.config(state="normal")
        self.reset_btn.config(state="normal")
        self.send_btn.config(state="normal")
    
    def disable_buttons(self):
        """Disable all control buttons"""
        self.increment_btn.config(state="disabled")
        self.decrement_btn.config(state="disabled")
        self.reset_btn.config(state="disabled")
        self.send_btn.config(state="disabled")
    
    def start_arduino_communication(self):
        """Start communication with Arduino"""
        def read_loop():
            print("Starting read loop")  # Debug
            while self.arduino_connected and self.serial_conn and self.serial_conn.is_open:
                try:
                    if self.serial_conn.in_waiting > 0:
                        data = self.serial_conn.readline().decode().strip()
                        print(f"Received: {data}")  # Debug
                        
                        if data.startswith("COUNTER:"):
                            self.counter_value = int(data.split(":")[1])
                            self.counter_var.set(str(self.counter_value))
                            
                        elif data.startswith("ACTION:"):
                            action = data.split(":")[1]
                            timestamp = time.strftime("%H:%M:%S")
                            self.action_var.set(f"⚡ [{timestamp}] Arduino executed: {action}")
                            
                except Exception as e:
                    print(f"Read error: {e}")
                    self.handle_disconnection()
                    break
                    
                time.sleep(0.1)
        
        read_thread = threading.Thread(target=read_loop, daemon=True)
        read_thread.start()
        
        # Start heartbeat
        def heartbeat():
            print("Starting heartbeat")  # Debug
            while self.arduino_connected and self.serial_conn and self.serial_conn.is_open:
                try:
                    self.serial_conn.write("PING\n".encode())
                    time.sleep(3)
                except Exception as e:
                    print(f"Heartbeat error: {e}")  # Debug
                    self.handle_disconnection()
                    break
        
        heartbeat_thread = threading.Thread(target=heartbeat, daemon=True)
        heartbeat_thread.start()
    
    def send_command(self, command):
        """Send command to Arduino"""
        if self.serial_conn and self.serial_conn.is_open and self.arduino_connected:
            try:
                self.serial_conn.write(f"{command}\n".encode())
                timestamp = time.strftime("%H:%M:%S")
                self.action_var.set(f"📤 [{timestamp}] Sent {command} to Arduino...")
                print(f"Sent command: {command}")  # Debug
                return True
            except Exception as e:
                print(f"Send command error: {e}")
                self.handle_disconnection()
                return False
        else:
            messagebox.showerror("Error", "Arduino not connected!")
            return False
    
    def increment(self):
        self.send_command("INCREMENT")
    
    def decrement(self):
        self.send_command("DECREMENT")
    
    def reset(self):
        if messagebox.askyesno("Confirm Reset", "Are you sure you want to reset the counter to 0?"):
            self.send_command("RESET")
    
    def send_to_node_red(self):
        """Send data to Node-RED"""
        if not self.arduino_connected:
            messagebox.showerror("Error", "Arduino not connected!")
            return
            
        try:
            data = {
                "counter": self.counter_value,
                "timestamp": time.time(),
                "action": "manual_send_from_arduino",
                "source": "arduino_uno",
                "port": self.current_port
            }
            
            # Show loading
            self.send_btn.config(text="📤 Sending...", state="disabled")
            self.root.update()
            
            response = requests.post(self.node_red_url, json=data, timeout=5)
            
            if response.status_code == 200:
                messagebox.showinfo("Success", 
                    f"✅ Arduino counter value ({self.counter_value}) sent to database successfully!")
                timestamp = time.strftime("%H:%M:%S")
                self.action_var.set(f"💾 [{timestamp}] Data sent to database via Node-RED")
            else:
                messagebox.showerror("Error", f"❌ Failed to send data: {response.status_code}")
                
        except Exception as e:
            messagebox.showerror("Error", f"❌ Connection to Node-RED failed: {str(e)}")
        finally:
            # Restore button
            self.send_btn.config(text="📤 Send to Database", state="normal")
    
    def on_closing(self):
        """Handle application closing"""
        print("Application closing")  # Debug
        self.monitoring = False
        self.arduino_connected = False
        
        if self.serial_conn and self.serial_conn.is_open:
            self.serial_conn.close()
            
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = CounterApp(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()