import asyncio
import logging
import sys

from sonoff_manager import SonoffManager
from config import USERNAME, PASSWORD, COUNTRY_CODE

logging.basicConfig(level=logging.WARNING)


def clear():
    print("\033[H\033[J", end="")


def print_header(title):
    clear()
    print("=" * 50)
    print(f"  {title}")
    print("=" * 50)


async def main():
    manager = SonoffManager()
    try:
        print_header("eWeLink - Đang đăng nhập...")
        print("Vui lòng đợi...")
        await manager.login(
            username=USERNAME,
            password=PASSWORD,
            country_code=COUNTRY_CODE,
        )

        while True:
            print_header("eWeLink - Danh sách thiết bị")
            switches = await manager.discover_switches()
            if not switches:
                print("Không tìm thấy thiết bị nào.")
                input("\nNhấn Enter để thoát...")
                return

            for i, dev in enumerate(switches, 1):
                online = "ONLINE" if dev.get("online") else "OFFLINE"
                state = SonoffManager.get_switch_state(dev)
                print(f"  [{i}] {dev['name']}  [{state}]  ({online})")
            print(f"  [0] Thoát")
            print()

            choice = input("Chọn thiết bị (0 để thoát): ").strip()
            if not choice or choice == "0":
                break

            try:
                idx = int(choice) - 1
                if idx < 0 or idx >= len(switches):
                    continue
            except ValueError:
                continue

            device = switches[idx]
            await device_menu(manager, device)

    finally:
        await manager.close()


async def _refresh_device(manager: SonoffManager, device: dict):
    switches = await manager.discover_switches()
    updated = next(
        (d for d in switches if d["deviceid"] == device["deviceid"]), None
    )
    if updated:
        device.update(updated)


async def device_menu(manager: SonoffManager, device: dict):
    device_id = device["deviceid"]
    device_name = device["name"]

    while True:
        state = SonoffManager.get_switch_state(device)
        online = "ONLINE" if device.get("online") else "OFFLINE"

        print_header(f"eWeLink - {device_name}")
        print(f"  ID:     {device_id}")
        print(f"  State:  {state}")
        print(f"  Online: {online}")
        print()
        print(f"  [1] BẬT (ON)")
        print(f"  [2] TẮT (OFF)")
        print(f"  [R] Refresh trạng thái")
        print(f"  [0] Quay lại")
        print()

        choice = input("Chọn: ").strip().upper()

        if choice == "1":
            print(f"\n  Đang bật {device_name}...")
            result = await manager.turn_on(device_id)
            print(f"  Kết quả: {result}")
            await _refresh_device(manager, device)
            input("\n  Nhấn Enter để tiếp tục...")
        elif choice == "2":
            print(f"\n  Đang tắt {device_name}...")
            result = await manager.turn_off(device_id)
            print(f"  Kết quả: {result}")
            await _refresh_device(manager, device)
            input("\n  Nhấn Enter để tiếp tục...")
        elif choice == "R":
            await _refresh_device(manager, device)
            print("\n  Đã refresh trạng thái.")
            input("\n  Nhấn Enter để tiếp tục...")
        elif choice == "0":
            break


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nThoát.")
        sys.exit(0)
