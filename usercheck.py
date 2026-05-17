#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import requests
import time
import itertools
import string
import os
import sys
import random
from threading import Lock
from concurrent.futures import ThreadPoolExecutor, as_completed

BOLD   = '\033[1m'
GREEN  = '\033[92m'
YELLOW = '\033[93m'
RED    = '\033[91m'
CYAN   = '\033[96m'
BLUE   = '\033[34m'
PURPLE = '\033[35m'
GREY   = '\033[90m'
RESET  = '\033[0m'

FREE_RESULTS        = {}
STOP_FLAG           = False
TELEGRAM_BOT_TOKEN  = ""
TELEGRAM_CHAT_ID    = ""
DISCORD_WEBHOOK_URL = ""
proxy_pool: list[str] = []
proxy_lock            = Lock()
proxy_index           = 0

PROXY_SOURCES = [
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=socks4&timeout=10000&country=all",
    "https://api.proxyscrape.com/v2/?request=displayproxies&protocol=socks5&timeout=10000&country=all",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks4.txt",
    "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/socks5.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/http.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks4.txt",
    "https://raw.githubusercontent.com/monosans/proxy-list/main/proxies/socks5.txt",
    "https://www.proxy-list.download/api/v1/get?type=http",
    "https://www.proxy-list.download/api/v1/get?type=https",
    "https://www.proxy-list.download/api/v1/get?type=socks4",
    "https://www.proxy-list.download/api/v1/get?type=socks5",
]

DISCORD_HEADERS = {
    "Content-Type": "application/json",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
    "X-Discord-Locale": "en-US",
    "Origin": "https://discord.com",
    "Referer": "https://discord.com/",
}

INSTAGRAM_HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile/15E148 Safari/604.1",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

TELEGRAM_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

TIKTOK_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Referer": "https://www.tiktok.com/",
}

PLATFORM_COLORS = {
    "discord":   BLUE,
    "instagram": PURPLE,
    "tiktok":    CYAN,
    "telegram":  "\033[36m",
}


def fetch_proxies_raw():
    raw = []
    for url in PROXY_SOURCES:
        try:
            r = requests.get(url, timeout=10)
            if r.status_code == 200:
                for line in r.text.splitlines():
                    line = line.strip()
                    if line and ":" in line and not line.startswith("#"):
                        raw.append(line)
        except Exception:
            continue
    return list(set(raw))


def _check_single_proxy(proxy):
    try:
        pd = {"http": f"http://{proxy}", "https": f"http://{proxy}"}
        r  = requests.get("http://httpbin.org/ip", proxies=pd, timeout=5)
        if r.status_code == 200:
            return proxy
    except Exception:
        pass
    return None


def load_proxies(min_alive=30, max_threads=80):
    global proxy_pool
    print(f"\n{YELLOW}[*] Proxy kaynakları taranıyor...{RESET}")
    raw = fetch_proxies_raw()
    if not raw:
        print(f"{RED}[!] Hiç proxy kaynağına ulaşılamadı.{RESET}")
        return 0
    print(f"{CYAN}[i] {len(raw)} ham proxy alındı, canlılık testi başlıyor...{RESET}")
    found   = []
    checked = 0
    lock_l  = Lock()

    def worker(p):
        nonlocal checked
        result = _check_single_proxy(p)
        with lock_l:
            checked += 1
            if result:
                found.append(result)
                print(f"\r{GREEN}[✓]{RESET} Canlı: {len(found)}  Kontrol: {checked}/{len(raw)}   ", end="")

    with ThreadPoolExecutor(max_workers=max_threads) as ex:
        futures = [ex.submit(worker, p) for p in raw]
        for f in as_completed(futures):
            if len(found) >= min_alive * 3:
                break

    print()
    random.shuffle(found)
    proxy_pool = found
    print(f"{GREEN}[✓] {len(proxy_pool)} canlı proxy yüklendi.{RESET}\n")
    return len(proxy_pool)


def get_next_proxy():
    global proxy_index
    if not proxy_pool:
        return None
    with proxy_lock:
        p = proxy_pool[proxy_index % len(proxy_pool)]
        proxy_index += 1
    return {"http": f"http://{p}", "https": f"http://{p}"}


def remove_proxy(proxy_dict):
    if not proxy_dict:
        return
    addr = proxy_dict.get("http", "").replace("http://", "")
    with proxy_lock:
        if addr in proxy_pool:
            proxy_pool.remove(addr)


def _get(url, headers, proxy_dict=None, timeout=10, **kwargs):
    """Eğer proxy_dict verilmişse onu kullanır, verilmemişse havuzdan yenisini çeker."""
    proxy = proxy_dict if proxy_dict is not None else get_next_proxy()
    try:
        r = requests.get(url, headers=headers, proxies=proxy, timeout=timeout, **kwargs)
        return r, proxy
    except Exception:
        if proxy:
            remove_proxy(proxy)
        try:
            r = requests.get(url, headers=headers, timeout=timeout, **kwargs)
            return r, None
        except Exception:
            return None, None


def _post(url, headers, json_data, proxy_dict=None, timeout=10):
    """Eğer proxy_dict verilmişse onu kullanır, verilmemişse havuzdan yenisini çeker."""
    proxy = proxy_dict if proxy_dict is not None else get_next_proxy()
    try:
        r = requests.post(url, headers=headers, json=json_data, proxies=proxy, timeout=timeout)
        return r, proxy
    except Exception:
        if proxy:
            remove_proxy(proxy)
        try:
            r = requests.post(url, headers=headers, json=json_data, timeout=timeout)
            return r, None
        except Exception:
            return None, None


def send_telegram(message):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    try:
        requests.post(
            f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage",
            json={"chat_id": TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"},
            timeout=8,
        )
    except Exception as e:
        print(f"{YELLOW}[Telegram hata] {e}{RESET}")


def send_discord_webhook(message):
    if not DISCORD_WEBHOOK_URL:
        return
    try:
        requests.post(DISCORD_WEBHOOK_URL, json={"content": message}, timeout=8)
    except Exception as e:
        print(f"{YELLOW}[Discord hata] {e}{RESET}")


def notify_free(platform, username):
    emoji = {"discord": "🟦", "instagram": "📸", "tiktok": "🎵", "telegram": "✈️"}.get(platform, "✅")
    send_telegram(f"{emoji} <b>BOŞ USERNAME!</b>\nPlatform: <code>{platform.upper()}</code>\nKullanıcı: <code>{username}</code>")
    send_discord_webhook(f"{emoji} **BOŞ USERNAME!**\nPlatform: `{platform.upper()}`\nKullanıcı: `{username}`")


def pick_notification_channels():
    global TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, DISCORD_WEBHOOK_URL
    print(f"\n{YELLOW}Bildirim Kanalları{RESET}")
    if input("Telegram? (e/h): ").strip().lower() == "e":
        token = input("  Bot Token : ").strip()
        chat  = input("  Chat ID   : ").strip()
        if token and chat:
            TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID = token, chat
            send_telegram("✅ <b>Username Checker</b> — Telegram aktif")
            print(f"{GREEN}  [OK] Test mesajı gönderildi.{RESET}")
        else:
            print(f"{YELLOW}  [!] Telegram devre dışı.{RESET}")
    if input("Discord webhook? (e/h): ").strip().lower() == "e":
        hook = input("  Webhook URL: ").strip()
        if hook:
            DISCORD_WEBHOOK_URL = hook
            send_discord_webhook("**Username Checker** — Discord aktif")
            print(f"{GREEN}  [OK] Test mesajı gönderildi.{RESET}")
        else:
            print(f"{YELLOW}  [!] Discord devre dışı.{RESET}")
    print(f"\n  Telegram : {'✅' if TELEGRAM_BOT_TOKEN else '❌'}")
    print(f"  Discord  : {'✅' if DISCORD_WEBHOOK_URL else '❌'}\n")


class RateLimiter:
    def __init__(self, base_delay=0.6):
        self.base_delay     = base_delay
        self.consecutive_rl = 0
        self.lock           = Lock()

    def ok(self):
        with self.lock:
            self.consecutive_rl = 0
        time.sleep(self.base_delay + random.uniform(0.05, 0.3))

    def hit(self, retry_after=2.0, platform_name=""):
        with self.lock:
            self.consecutive_rl += 1
            wait = retry_after + random.uniform(0.1, 0.5)
        print(f"{YELLOW}    [!] {platform_name.upper()} 429 Alındı! Proxy Değiştiriliyor... (Kısa Bekleme: {wait:.1f}s){RESET}")
        time.sleep(wait)


def check_discord(username, rl, retries=6):
    current_proxy = None
    for i in range(retries):
        r, current_proxy = _post(
            "https://discord.com/api/v9/unique-username/username-attempt-unauthed",
            DISCORD_HEADERS,
            {"username": username},
            proxy_dict=current_proxy
        )
        if r is None:
            current_proxy = None 
            time.sleep(1.0); continue
            
        if r.status_code == 200:
            taken = r.json().get("taken")
            rl.ok()
            return taken if taken is not None else None
        elif r.status_code == 429:
            remove_proxy(current_proxy)
            current_proxy = None
            try:    rl.hit(float(r.json().get("retry_after", 1.0)), "discord")
            except: rl.hit(1.0, "discord")
        elif r.status_code == 400:
            return None
        else:
            current_proxy = None
            time.sleep(1.0)
    return None


def check_instagram(username, rl, retries=5):
    current_proxy = None
    for _ in range(retries):
        r, current_proxy = _get(
            f"https://www.instagram.com/{username}/", 
            INSTAGRAM_HEADERS, 
            proxy_dict=current_proxy, 
            allow_redirects=True
        )
        if r is None:
            current_proxy = None
            time.sleep(1.0); continue
            
        if r.status_code == 200:
            rl.ok(); return True
        elif r.status_code == 404:
            rl.ok(); return False
        elif r.status_code == 429:
            remove_proxy(current_proxy)
            current_proxy = None
            rl.hit(1.5, "instagram") 
        else:
            current_proxy = None
            time.sleep(1.0)
    return None


def check_tiktok(username, rl, retries=5):
    current_proxy = None
    for _ in range(retries):
        r, current_proxy = _get(
            f"https://www.tiktok.com/@{username}", 
            TIKTOK_HEADERS, 
            proxy_dict=current_proxy, 
            timeout=12, 
            allow_redirects=True
        )
        if r is None:
            current_proxy = None
            time.sleep(1.0); continue
            
        if r.status_code == 404:
            rl.ok(); return False
        elif r.status_code == 200:
            taken = f'"uniqueId":"{username.lower()}"' in r.text.lower() or "user-not-found" not in r.text.lower()
            rl.ok(); return taken
        elif r.status_code == 429:
            remove_proxy(current_proxy)
            current_proxy = None
            rl.hit(1.5, "tiktok")
        else:
            current_proxy = None
            time.sleep(1.0)
    return None


def check_telegram(username, rl, retries=5):
    current_proxy = None
    for _ in range(retries):
        r, current_proxy = _get(
            f"https://t.me/{username}", 
            TELEGRAM_HEADERS, 
            proxy_dict=current_proxy, 
            allow_redirects=True
        )
        if r is None:
            current_proxy = None
            time.sleep(1.0); continue
            
        if r.status_code == 200:
            rl.ok()
            return "tgme_page_title" in r.text or "tgme_page_description" in r.text
        elif r.status_code == 429:
            remove_proxy(current_proxy)
            current_proxy = None
            rl.hit(1.5, "telegram")
        else:
            current_proxy = None
            time.sleep(1.0)
    return None


PLATFORM_CHECKERS = {
    "discord":   check_discord,
    "instagram": check_instagram,
    "tiktok":    check_tiktok,
    "telegram":  check_telegram,
}


def cls():
    os.system("cls" if os.name == "nt" else "clear")


def banner():
    cls()
    print(f"""{CYAN}{BOLD}
╔══════════════════════════════════════════════════════╗
║                                                      ║
║       All Platform Username Checker + Proxy          ║
║                                                      ║
║   ██████╗ ██╗  ██╗██╗     ██████╗ ███████╗           ║
║   ██╔══██╗╚██╗██╔╝██║    ╚════██╗██╔════╝            ║
║   ██║  ██║ ╚███╔╝ ██║     █████╔╝███████╗            ║
║   ██║  ██║ ██╔██╗ ██║     ╚═══██╗╚════██║            ║
║   ██████╔╝██╔╝ ██╗███████╗██████╔╝███████║           ║
║                                                      ║
╚══════════════════════════════════════════════════════╝{RESET}
""")
    print(f"  Telegram  : {'✅' if TELEGRAM_BOT_TOKEN else '❌'}")
    print(f"  Discord   : {'✅' if DISCORD_WEBHOOK_URL else '❌'}")
    print(f"  Proxy     : {GREEN}{len(proxy_pool)} canlı{RESET}" if proxy_pool else f"  Proxy     : {YELLOW}yüklenmedi{RESET}")
    print()


def print_result(platform, username, status):
    pc  = PLATFORM_COLORS.get(platform, "")
    tag = f"{pc}[{platform.upper()[:2]}]{RESET}"
    if status is True:
        print(f"{tag} {RED}[DOLU]  {username}{RESET}")
    elif status is False:
        print(f"{tag} {GREEN}[BOŞ]   {username}  <- ALINABİLİR!{RESET}")
        FREE_RESULTS.setdefault(platform, []).append(username)
        notify_free(platform, username)
    else:
        print(f"{tag} {GREY}[SKIP]  {username}{RESET}")


def save_results():
    if not FREE_RESULTS:
        return
    with open("bos_usernameler.txt", "w", encoding="utf-8") as f:
        for platform, names in FREE_RESULTS.items():
            f.write(f"\n=== {platform.upper()} ===\n")
            for n in names:
                f.write(n + "\n")
    total = sum(len(v) for v in FREE_RESULTS.values())
    print(f"\n{GREEN}[OK] {total} boş username -> bos_usernameler.txt{RESET}")


def pick_platforms():
    print(f"\n{YELLOW}Platform seç:{RESET}")
    print("  1) Discord\n  2) Instagram\n  3) TikTok\n  4) Telegram\n  5) Hepsi")
    raw = input("Seç (virgülle: 1,3 veya 5): ").strip()
    mapping = {
        "1": ["discord"], "2": ["instagram"], "3": ["tiktok"],
        "4": ["telegram"], "5": ["discord", "instagram", "tiktok", "telegram"],
    }
    platforms = []
    for token in raw.split(","):
        platforms.extend(mapping.get(token.strip(), []))
    return list(dict.fromkeys(platforms)) or ["discord"]


def scan_list(usernames, platforms, workers=4):
    global STOP_FLAG
    STOP_FLAG = False
    rate_limiters = {p: RateLimiter(base_delay=0.4) for p in platforms}
    tasks = [(p, u) for u in usernames for p in platforms]
    random.shuffle(tasks)
    total = len(tasks)
    done  = 0
    lock  = Lock()
    px_info = f"{GREEN}{len(proxy_pool)} proxy{RESET}" if proxy_pool else f"{YELLOW}proxy yok (direkt){RESET}"
    print(f"\n{BLUE}[->] {len(usernames)} username × {len(platforms)} platform = {total} istek{RESET}")
    print(f"{BLUE}[->] Proxy: {px_info}  |  Ctrl+C durdurur{RESET}\n")

    def worker_fn(args):
        nonlocal done
        platform, username = args
        if STOP_FLAG:
            return
        status = PLATFORM_CHECKERS[platform](username, rate_limiters[platform])
        with lock:
            done += 1
            print_result(platform, username, status)
            sys.stdout.write(f"{GREY}    [{done}/{total}] Kalan: {total - done}  |  Proxy: {len(proxy_pool)}{RESET}\n")
            sys.stdout.flush()

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(worker_fn, t) for t in tasks]
        try:
            for f in as_completed(futures):
                pass
        except KeyboardInterrupt:
            STOP_FLAG = True
            print(f"\n{YELLOW}[!] Durduruldu.{RESET}")

    free = sum(len(v) for v in FREE_RESULTS.values())
    print(f"\n{BLUE}[OK] Bitti! Boş: {free} | Toplam: {total}{RESET}")


def gen_combos(chars, length):
    combos = ["".join(c) for c in itertools.product(chars, repeat=length)]
    random.shuffle(combos)
    return combos


def gen_word_patterns(word):
    chars = string.ascii_lowercase + string.digits
    usernames = [word]
    for c in chars:
        usernames += [c + word, word + c, c + "_" + word, word + "_" + c]
    result = list(dict.fromkeys(usernames))
    random.shuffle(result)
    return result


def menu_proxy_setup():
    val = input(f"Minimum canlı proxy sayısı [30]: ").strip()
    min_alive = int(val) if val.isdigit() else 30
    load_proxies(min_alive=min_alive)
    input(f"\n{YELLOW}[↵] Devam için ENTER{RESET}")


def menu_single():
    username = input(f"\n{YELLOW}Kullanıcı adı: {RESET}").strip()
    if not username:
        return
    pick_notification_channels()
    platforms = pick_platforms()
    for p in platforms:
        rl     = RateLimiter()
        status = PLATFORM_CHECKERS[p](username, rl)
        print_result(p, username, status)
    save_results()


def menu_nl_checker():
    print(f"\n{YELLOW}Kaç harf?{RESET}")
    print("  1) 5L\n  2) 4L\n  3) 3L\n  4) 2L\n  5) 1L")
    c      = input("Seç: ").strip()
    length = {"1": 5, "2": 4, "3": 3, "4": 2, "5": 1}.get(c)
    if not length:
        print("Geçersiz.")
        return
    print(f"\n{YELLOW}Karakter seti:{RESET}\n  1) a-z\n  2) a-z + 0-9\n  3) 0-9")
    cs    = input("Seç: ").strip()
    chars = {"1": string.ascii_lowercase, "2": string.ascii_lowercase + string.digits, "3": string.digits}.get(cs, string.ascii_lowercase)
    combos = gen_combos(chars, length)
    print(f"\n{BLUE}{len(combos)} kombinasyon üretildi.{RESET}")
    pick_notification_channels()
    platforms  = pick_platforms()
    total_reqs = len(combos) * len(platforms)
    if total_reqs > 5000:
        print(f"{YELLOW}[!] {total_reqs} istek gönderilecek.{RESET}")
        if input("Devam? (e/h): ").strip().lower() != "e":
            return
    scan_list(combos, platforms)
    save_results()


def menu_word():
    raw   = input(f"\n{YELLOW}Kelime(ler) gir, virgülle ayır (örnek: dai,void,neo):\n> {RESET}").strip()
    words = [w.strip() for w in raw.split(",") if w.strip()]
    if not words:
        print("Kelime girmedin.")
        return
    all_usernames = []
    for word in words:
        patterns = gen_word_patterns(word)
        print(f"{GREY}'{word}' -> {len(patterns)} varyant{RESET}")
        all_usernames.extend(patterns)
    all_usernames = list(dict.fromkeys(all_usernames))
    random.shuffle(all_usernames)
    pick_notification_channels()
    platforms = pick_platforms()
    scan_list(all_usernames, platforms)
    save_results()


def menu_custom_list():
    path = input(f"\n{YELLOW}Dosya yolu: {RESET}").strip()
    if not os.path.exists(path):
        print(f"{RED}Dosya bulunamadı: {path}{RESET}")
        return
    with open(path, encoding="utf-8") as f:
        usernames = [line.strip() for line in f if line.strip()]
    random.shuffle(usernames)
    pick_notification_channels()
    platforms = pick_platforms()
    scan_list(usernames, platforms)
    save_results()


def main():
    banner()
    if input(f"{YELLOW}Proxy yüklensin mi? (e/h): {RESET}").strip().lower() == "e":
        load_proxies(min_alive=30)

    while True:
        banner()
        print(f"""{BLUE}====== MENÜ ======{RESET}
  1)  Tekli Arama
  2)  5L Checker
  3)  4L Checker
  4)  3L Checker
  5)  2L Checker
  6)  1L Checker
  7)  Söze Göre  (dai -> 1dai, qdai, daiw, dai_x...)
  8)  Özel Liste (txt dosyası)
  9)  Bildirim Ayarları
  P)  Proxy Yönetimi  [{GREEN}{len(proxy_pool)} canlı{RESET}]
  0)  Çıkış
{BLUE}=================={RESET}""")
        choice = input("\nSeç: ").strip().lower()
        if   choice == "1":                  menu_single()
        elif choice in ("2","3","4","5","6"): menu_nl_checker()
        elif choice == "7":                  menu_word()
        elif choice == "8":                  menu_custom_list()
        elif choice == "9":                  pick_notification_channels()
        elif choice == "p":                  menu_proxy_setup()
        elif choice == "0":
            print(f"{YELLOW}Çıkılıyor...{RESET}")
            break
        else:
            print("Geçersiz seçim.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(f"\n{YELLOW}[!] Durduruldu.{RESET}\n")
        save_results()
        sys.exit(0)