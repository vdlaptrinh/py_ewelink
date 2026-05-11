import asyncio
import logging
import threading

import tkinter as tk
from tkinter import ttk, messagebox

from sonoff_manager import SonoffManager
from config import USERNAME, PASSWORD, COUNTRY_CODE

logging.basicConfig(level=logging.WARNING)


class SonoffGUI:
    def __init__(self):
        self.manager = SonoffManager()
        self.devices = []
        self.loop = asyncio.new_event_loop()

        self.root = tk.Tk()
        self.root.title("eWeLink - Sonoff Controller")
        self.root.geometry("480x400")
        self.root.resizable(False, False)

        self._build_ui()
        self._start_loop()

    def _build_ui(self):
        # Top frame - connect & find
        top_frame = ttk.Frame(self.root, padding=10)
        top_frame.pack(fill=tk.X)

        self.find_btn = ttk.Button(
            top_frame, text="Tìm thiết bị", command=self._find_devices
        )
        self.find_btn.pack(side=tk.LEFT, padx=(0, 10))

        self.status_label = ttk.Label(top_frame, text="Chưa đăng nhập")
        self.status_label.pack(side=tk.LEFT)

        # Middle - device list
        list_frame = ttk.Frame(self.root, padding=10)
        list_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(list_frame, text="Danh sách thiết bị:").pack(anchor=tk.W)

        self.device_listbox = tk.Listbox(list_frame, height=8)
        self.device_listbox.pack(fill=tk.BOTH, expand=True, pady=(5, 5))

        # Bottom - control buttons
        ctrl_frame = ttk.Frame(self.root, padding=10)
        ctrl_frame.pack(fill=tk.X)

        self.on_btn = ttk.Button(
            ctrl_frame, text="BẬT (ON)", command=self._turn_on, state=tk.DISABLED
        )
        self.on_btn.pack(side=tk.LEFT, padx=(0, 10), ipadx=10)

        self.off_btn = ttk.Button(
            ctrl_frame, text="TẮT (OFF)", command=self._turn_off, state=tk.DISABLED
        )
        self.off_btn.pack(side=tk.LEFT, ipadx=10)

        self.state_label = ttk.Label(ctrl_frame, text="")
        self.state_label.pack(side=tk.RIGHT)

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _start_loop(self):
        t = threading.Thread(target=self.loop.run_forever, daemon=True)
        t.start()

    def _run_async(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self.loop)

    def _find_devices(self):
        self.find_btn.config(state=tk.DISABLED, text="Đang tìm...")
        self.status_label.config(text="Đang đăng nhập và tìm thiết bị...")
        self._run_async(self._do_find())

    async def _do_find(self):
        try:
            self.status_label.config(text="Đang đăng nhập...")
            await self.manager.login(
                username=USERNAME,
                password=PASSWORD,
                country_code=COUNTRY_CODE,
            )

            self.status_label.config(text="Đang tìm thiết bị...")
            self.devices = await self.manager.discover_switches()

            self.root.after(0, self._update_device_list)
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Lỗi", str(e)))
            self.root.after(0, lambda: self.find_btn.config(state=tk.NORMAL, text="Tìm thiết bị"))
            self.root.after(0, lambda: self.status_label.config(text="Lỗi kết nối"))

    def _update_device_list(self):
        self.device_listbox.delete(0, tk.END)
        for dev in self.devices:
            online = "🟢" if dev.get("online") else "🔴"
            state = SonoffManager.get_switch_state(dev)
            self.device_listbox.insert(tk.END, f"{online} {dev['name']}  [{state}]")
        self.find_btn.config(state=tk.NORMAL, text="Tìm thiết bị")
        self.status_label.config(text=f"Tìm thấy {len(self.devices)} thiết bị")
        self.device_listbox.bind("<<ListboxSelect>>", self._on_select)

    def _on_select(self, event):
        selection = self.device_listbox.curselection()
        if selection:
            self.on_btn.config(state=tk.NORMAL)
            self.off_btn.config(state=tk.NORMAL)
            dev = self.devices[selection[0]]
            state = SonoffManager.get_switch_state(dev)
            self.state_label.config(text=f"Trạng thái: {state}")

    def _turn_on(self):
        self._do_control("on")

    def _turn_off(self):
        self._do_control("off")

    def _do_control(self, action: str):
        selection = self.device_listbox.curselection()
        if not selection:
            return
        dev = self.devices[selection[0]]
        self._run_async(self._do_action(dev, action))

    async def _do_action(self, device: dict, action: str):
        try:
            if action == "on":
                result = await self.manager.turn_on(device["deviceid"])
            else:
                result = await self.manager.turn_off(device["deviceid"])

            label = "BẬT" if action == "on" else "TẮT"
            self.root.after(
                0,
                lambda: self.state_label.config(
                    text=f"{label}: {result}"
                ),
            )
            if result == "online":
                self.root.after(0, lambda: self.status_label.config(text="Thành công"))
                self.root.after(0, self._refresh_state)
            else:
                self.root.after(
                    0, lambda: self.status_label.config(text=f"Lỗi: {result}")
                )
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Lỗi", str(e)))

    def _refresh_state(self):
        self._run_async(self._do_refresh())

    async def _do_refresh(self):
        switches = await self.manager.discover_switches()
        self.devices = switches
        self.root.after(0, self._restore_selection)

    def _restore_selection(self):
        selection = self.device_listbox.curselection()
        self._update_device_list()
        if selection:
            self.device_listbox.selection_set(selection[0])
            self._on_select(None)

    def _on_close(self):
        self._run_async(self._do_close())
        self.loop.call_soon_threadsafe(self.loop.stop)
        self.root.destroy()

    async def _do_close(self):
        await self.manager.close()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    gui = SonoffGUI()
    gui.run()
