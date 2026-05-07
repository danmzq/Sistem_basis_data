"""
mqtt_test.py - Test koneksi MQTT broker (dengan/tanpa autentikasi)
Konfigurasi dibaca dari mqtt_config.ini
"""

import time
import sys
import configparser
import os

try:
    import paho.mqtt.client as mqtt
except ImportError:
    print("[ERROR] paho-mqtt belum terinstall. Jalankan: pip install paho-mqtt")
    raise SystemExit(1)

# ── Baca konfigurasi dari file ────────────────────────────────────────────────
CONFIG_FILE = "mqtt_config.ini"

def load_config():
    if not os.path.exists(CONFIG_FILE):
        print(f"[ERROR] File konfigurasi '{CONFIG_FILE}' tidak ditemukan.")
        print( "        Buat file tersebut terlebih dahulu.")
        print( "        Contoh isi mqtt_config.ini:\n")
        print( "          [broker]")
        print( "          host    = localhost")
        print( "          port    = 1883")
        print( "          topic   = test/monitor")
        print( "          timeout = 5\n")
        print( "          [auth]")
        print( "          username = admin")
        print( "          password = password123\n")
        raise SystemExit(1)

    cfg = configparser.ConfigParser()
    cfg.read(CONFIG_FILE)

    try:
        broker = cfg["broker"]
        auth   = cfg["auth"]
    except KeyError as e:
        print(f"[ERROR] Section {e} tidak ditemukan di '{CONFIG_FILE}'.")
        raise SystemExit(1)

    return {
        "host"    : broker.get("host",    "localhost"),
        "port"    : broker.getint("port", 1883),
        "topic"   : broker.get("topic",   "test/monitor"),
        "timeout" : broker.getint("timeout", 5),
        "username": auth.get("username",  ""),
        "password": auth.get("password",  ""),
    }

conf = load_config()

BROKER_HOST = conf["host"]
BROKER_PORT = conf["port"]
TOPIC_TEST  = conf["topic"]
TIMEOUT     = conf["timeout"]

# ── Callbacks ─────────────────────────────────────────────────────────────────
def on_connect(client, userdata, flags, rc):
    CODES = {
        0: "✓  Terhubung",
        1: "✗  Versi protokol ditolak",
        2: "✗  Client ID tidak valid",
        3: "✗  Broker tidak tersedia",
        4: "✗  Username/password salah",
        5: "✗  Tidak diizinkan (unauthorized)",
    }
    msg = CODES.get(rc, f"✗  Kode tidak dikenal: {rc}")
    userdata["rc"]  = rc
    userdata["msg"] = msg
    print(f"  Koneksi  : {msg} (rc={rc})")

def on_publish(client, userdata, mid):
    print(f"  Publish  : Pesan terkirim (mid={mid})")
    userdata["published"] = True

def on_message(client, userdata, message):
    payload = message.payload.decode()
    print(f"  Subscribe: Pesan diterima -> topic='{message.topic}' | payload='{payload}'")
    userdata["received"] = True

def on_disconnect(client, userdata, rc):
    print(f"  Disconnect: rc={rc}")

# ── Core test ─────────────────────────────────────────────────────────────────
def run_test(label: str, username: str = None, password: str = None):
    print(f"\n{'='*55}")
    print(f"  MODE : {label}")
    print(f"  Host : {BROKER_HOST}:{BROKER_PORT}")
    if username:
        print(f"  User : {username}")
        print(f"  Pass : {'*' * len(password) if password else '(kosong)'}")
    print(f"{'='*55}")

    userdata = {"rc": None, "msg": "", "published": False, "received": False}

    client = mqtt.Client(userdata=userdata)
    client.on_connect    = on_connect
    client.on_publish    = on_publish
    client.on_message    = on_message
    client.on_disconnect = on_disconnect

    if username:
        client.username_pw_set(username, password)

    try:
        client.connect(BROKER_HOST, BROKER_PORT, keepalive=10)
    except ConnectionRefusedError:
        print("  [OFFLINE] Broker menolak koneksi. Pastikan MQTT broker berjalan.")
        return
    except OSError as e:
        print(f"  [ERROR] Tidak bisa terhubung: {e}")
        return

    client.loop_start()
    time.sleep(1.5)

    if userdata["rc"] != 0:
        print("  [SKIP] Koneksi gagal, skip publish/subscribe.")
        client.loop_stop()
        client.disconnect()
        return

    client.subscribe(TOPIC_TEST)
    print(f"  Subscribe: Listening ke topic '{TOPIC_TEST}'")

    payload = f"Hello dari {label} @ {time.strftime('%H:%M:%S')}"
    client.publish(TOPIC_TEST, payload)
    print(f"  Publish  : Mengirim -> '{payload}'")

    deadline = time.time() + TIMEOUT
    while time.time() < deadline:
        if userdata["received"]:
            break
        time.sleep(0.2)

    if not userdata["received"]:
        print(f"  [WARN] Tidak ada pesan diterima dalam {TIMEOUT} detik.")

    client.loop_stop()
    client.disconnect()
    time.sleep(0.5)

# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    print("\n" + "="*55)
    print("  MQTT BROKER TEST UTILITY")
    print(f"  Config : {CONFIG_FILE}")
    print("="*55)

    # Test 1: Tanpa autentikasi
    run_test(
        label    = "TANPA AUTENTIKASI (anonymous)",
        username = None,
        password = None,
    )

    # Test 2: Dengan autentikasi dari config
    run_test(
        label    = f"DENGAN AUTENTIKASI (user: {conf['username']})",
        username = conf["username"],
        password = conf["password"],
    )

    # Test 3: Kredensial salah (ekspektasi gagal)
    run_test(
        label    = "KREDENSIAL SALAH (ekspektasi gagal)",
        username = "salah_user",
        password = "salah_pass",
    )

    print(f"\n{'='*55}")
    print("  Semua test selesai.")
    print(f"{'='*55}\n")

if __name__ == "__main__":
    main()