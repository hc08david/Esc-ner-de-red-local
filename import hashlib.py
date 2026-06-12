import socket
import ipaddress
import subprocess
import time
import os
from datetime import datetime

COMMON_PORTS = [22, 80, 443, 445, 3389, 8080]

OUI_DATABASE = {
    "DC:68:EB": "Apple",
    "3C:52:82": "Samsung",
    "A4:5E:60": "Xiaomi",
    "00:1A:2B": "Microsoft",
    "B8:27:EB": "Raspberry Pi",
}

def get_arp_table():
    try:
        return subprocess.check_output("arp -a", shell=True).decode()
    except:
        return ""

def guess_vendor(mac):
    if not mac:
        return "Desconocido"

    mac = mac.upper()

    for prefix in OUI_DATABASE:
        if mac.startswith(prefix):
            return OUI_DATABASE[prefix]

    return "Desconocido"

def scan_port(ip, port):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.2)
        result = sock.connect_ex((ip, port))
        sock.close()
        return result == 0
    except:
        return False

def scan_device(ip):
    open_ports = []

    for port in COMMON_PORTS:
        if scan_port(ip, port):
            open_ports.append(port)

    return open_ports

def parse_arp():
    arp_data = get_arp_table()
    devices = {}

    for line in arp_data.splitlines():
        if "." in line:
            parts = line.split()
            if len(parts) >= 2:
                ip = parts[0]
                mac = parts[1]
                devices[ip] = mac

    return devices

def scan_network(cidr):
    network = ipaddress.ip_network(cidr, strict=False)
    arp_map = parse_arp()

    results = []

    print("[+] Iniciando escaneo de red...\n")

    i = 0

    for ip in network.hosts():
        ip = str(ip)

        try:
            socket.create_connection((ip, 80), timeout=0.2)
            alive = True
        except:
            alive = False

        if alive:
            ports = scan_device(ip)
            mac = arp_map.get(ip, "")
            vendor = guess_vendor(mac)

            results.append({
                "ip": ip,
                "mac": mac,
                "vendor": vendor,
                "ports": ports
            })

        # progreso compatible universal
        status = "Escaneando {} [{}]".format(ip, i)
        print(status)

        i += 1
        time.sleep(0.01)

    return results

def print_dashboard(devices):
    os.system("cls" if os.name == "nt" else "clear")

    print("======================================")
    print("      NETSCAN ULTIMATE DASHBOARD      ")
    print("======================================\n")

    if not devices:
        print("No se encontraron dispositivos activos.\n")
        return

    for d in devices:
        print("IP      : {}".format(d["ip"]))
        print("MAC     : {}".format(d["mac"]))
        print("Vendor  : {}".format(d["vendor"]))
        print("Ports   : {}".format(d["ports"]))
        print("--------------------------------------")

def draw_network_map(devices):
    print("\n=== MAPA DE RED (SIMULADO) ===\n")

    grid = [["." for _ in range(20)] for _ in range(10)]

    for i, d in enumerate(devices):
        x = i % 20
        y = i % 10
        grid[y][x] = "X"

    for row in grid:
        line = ""
        for cell in row:
            line += cell + " "
        print(line)

def generate_report(devices):
    filename = "report_{}.html".format(
        datetime.now().strftime("%Y%m%d_%H%M%S")
    )

    html = """
    <html>
    <head><title>NetScan Report</title></head>
    <body>
    <h1>NetScan Ultimate Report</h1>
    <hr>
    """

    for d in devices:
        html += """
        <h3>{}</h3>
        <ul>
            <li>MAC: {}</li>
            <li>Vendor: {}</li>
            <li>Ports: {}</li>
        </ul>
        <hr>
        """.format(d["ip"], d["mac"], d["vendor"], d["ports"])

    html += "</body></html>"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(html)

    print("\n[+] Reporte generado: {}".format(filename))

def main():
    target = "192.168.1.0/24"

    devices = scan_network(target)

    print_dashboard(devices)

    draw_network_map(devices)

    generate_report(devices)

    print("\n[+] Escaneo completado")

if __name__ == "__main__":
    main()