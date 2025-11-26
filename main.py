# main.py
import requests
import threading
import time
import sys
import os
import json
import random
import re
import hashlib
from datetime import datetime
from queue import Queue, Empty
from colorama import init, Fore, Style, Back
from urllib.parse import urlparse

init(autoreset=True)

# ======================
# CORE CONSTANTS
# ======================
LEAK_SIG = [
    "aws_access_key_id", "aws_secret", "token", "password", "mysql", "backup", 
    "credential", "private key", "-----begin", "api_key", "config", "secret", 
    "db_", "root:x:", "shadow:", "auth", "jwt", "bearer", "cookie", "session"
]

SKIP_PATTERNS = [
    "not found", "error", "404", "page not found", "the requested url",
    "captcha", "blocked", "forbidden", "access denied", "attention required"
]

# ======================
# LEAK DETECTOR & SMART FILTER
# ======================
def detect_leak(text):
    low = text.lower()
    return any(sig in low for sig in LEAK_SIG)

def smart_filter(response, url):
    text = response.text.lower()
    
    # Skip small HTML
    if "text/html" in response.headers.get("Content-Type", "") and len(response.content) < 200:
        return True
    
    # Skip redirects unless to critical paths
    if response.status_code in [301, 302]:
        location = response.headers.get("Location", "").lower()
        return not any(x in location for x in ["/login", "/admin", "/dashboard", "/console"])
    
    # Skip known error patterns
    if any(pat in text for pat in SKIP_PATTERNS):
        return True
    
    return False

# ======================
# CVE PATTERN ENGINE + AI HEURISTICS
# ======================
CVE_PATTERNS = [
    r"root:x:[0-9]", r"BEGIN .*PRIVATE KEY", r"AWSACCESSKEYID|AWS_SECRET", 
    r"db_password\s*=\s*[\'\"]", r"X-Amz-Meta-", r"oracle.*e-business", 
    r"triofox.*cluster admin", r"cleo.*harmony|mft.*vltrader"
]

def has_cve_pattern(text):
    for pattern in CVE_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            return True
    return False

def ai_lite_heuristic(text, url):
    text_lower = text.lower()
    if "jwt" in text_lower and 100 < len(text) < 500 and text.count('.') >= 2:
        return True
    if re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text):
        return True
    if re.search(r"[A-Za-z0-9+/=]{40,100}", text) and ("secret" in text_lower or "key" in text_lower):
        return True
    if any(kw in text_lower for kw in ["traceback", "stacktrace", "exception", "debug mode enabled"]):
        return True
    return False

# ======================
# STEALTH HEADERS (RANDOMIZED LEVEL 2)
# ======================
USER_AGENTS = [  # Same as before, kept minimal
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:126.0) Gecko/20100101 Firefox/126.0",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15",
    "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Mobile Safari/537.36",
    "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
]

REFERERS = [
    "https://www.google.com/", "https://www.bing.com/", "https://duckduckgo.com/",
    "https://linkedin.com/", "https://twitter.com/", "https://facebook.com/"
]

def get_stealth_headers(host):
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": random.choice(["en-US,en;q=0.9", "en-GB,en;q=0.8", "id-ID,id;q=0.9,en-US;q=0.8"]),
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": random.choice(REFERERS),
        "Connection": "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "X-Forwarded-For": f"{random.randint(1,254)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,254)}",
        "CF-Connecting-IP": f"172.{random.randint(16,31)}.{random.randint(0,255)}.{random.randint(1,254)}",
        "True-Client-IP": f"192.168.{random.randint(0,255)}.{random.randint(1,254)}",
        "Host": host,
    }

# ======================
# UI & BANNER
# ======================
def rainbow_text(text, speed=0.015):
    colors = [Fore.RED, Fore.YELLOW, Fore.GREEN, Fore.CYAN, Fore.BLUE, Fore.MAGENTA]
    for i, char in enumerate(text):
        sys.stdout.write(colors[i % len(colors)] + char)
        sys.stdout.flush()
        time.sleep(speed)
    print(Style.RESET_ALL)

def danger_highlight(text):
    for _ in range(3):
        sys.stdout.write(Fore.RED + Back.WHITE + text + Style.RESET_ALL)
        sys.stdout.flush()
        time.sleep(0.08)
        sys.stdout.write("\r" + " " * len(text) + "\r")
        sys.stdout.flush()
        time.sleep(0.08)
    print(Fore.RED + Back.WHITE + text + Style.RESET_ALL)

BANNER = r"""
  ____  _ _                 _       _     
 |  _ \(_) |               | |     | |    
 | |_) |_| |_   _  ___ __ _| |_ ___| |__  
 |  _ <| | | | | |/ __/ _` | __/ __| '_ \ 
 | |_) | | | |_| | (_| (_| | || (__| | | |
 |____/|_|_|\__, |\___\__,_|\__\___|_| |_|
             __/ |                        
            |___/                         
"""

def print_banner():
    os.system('cls' if os.name == 'nt' else 'clear')
    rainbow_text(BANNER, speed=0.008)
    print(rainbow_text("    >>> BILYCATHER v3.2 FINAL <<<", speed=0.012))
    print(Fore.CYAN + "    🔥 Smart Filter • WAF Adaptive • Leak Hunter\n" + Style.RESET_ALL)

# ======================
# AUTO-RESUME + CACHE SYSTEM
# ======================
CHECKPOINT_FILE = "bilycather_checkpoint.tmp"
DUPLICATE_CACHE = {}  # body_hash -> True

def get_body_hash(content):
    return hashlib.md5(content).hexdigest()[:8]

def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        try:
            with open(CHECKPOINT_FILE, "r") as f:
                return int(f.read().strip())
        except:
            pass
    return 0

def clear_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        os.remove(CHECKPOINT_FILE)

# ======================
# REPORT WRITER (CRITICAL ONLY)
# ======================
class ReportWriter:
    def __init__(self, target, scan_mode):
        clean_target = re.sub(r"[^a-zA-Z0-9._-]", "_", target.replace("https://", "").replace("http://", "").rstrip("/"))
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.json_file = f"bilycather_{clean_target}_{self.timestamp}_{scan_mode}.json"
        self.txt_file = f"bilycather_{clean_target}_{self.timestamp}_{scan_mode}.txt"
        self.result_queue = Queue()
        self.writer_thread = threading.Thread(target=self._write_worker, daemon=True)
        self.writer_thread.start()
        self.danger_count = 0
    
    def add_result(self, url, status_code, is_danger, size, text="", mode=""):
        if not is_danger:
            return
        self.result_queue.put({
            "url": url,
            "status_code": status_code,
            "size_bytes": size,
            "snippet": text[:300].replace("\n", " ") if text else "",
            "mode": mode,
            "timestamp": datetime.now().isoformat(),
        })
        self.danger_count += 1
    
    def _write_worker(self):
        with open(self.json_file, "w") as f:
            f.write("[\n")
            first = True
            while True:
                try:
                    entry = self.result_queue.get(timeout=1)
                    if entry is None:
                        break
                    if not first:
                        f.write(",\n")
                    json.dump(entry, f, indent=2)
                    first = False
                    f.flush()
                except Empty:
                    continue
            f.write("\n]\n")
        self._generate_txt_report()
    
    def _generate_txt_report(self):
        try:
            with open(self.json_file, "r") as f:
                data = json.load(f)
            with open(self.txt_file, "w") as f:
                mode = data[0]["mode"] if data else "unknown"
                f.write(f"BILYCATHER FINAL REPORT\nTarget: {self.json_file.split('_')[1]}\nMode: {mode.upper()}\nTime: {datetime.now()}\n{'='*60}\n\n")
                for d in data:
                    f.write(f"[{d['status_code']}] {d['url']} ({d['size_bytes']} bytes)\n")
                    if d.get("snippet"):
                        f.write(f"  → {d['snippet']}\n\n")
        except:
            pass
    
    def close(self):
        self.result_queue.put(None)
        self.writer_thread.join(timeout=2)

# ======================
# WORDLIST LOADER (WITH AUTO-BACKUP)
# ======================
EXTENSIONS = [".php", ".bak", ".old", ".zip", ".sql", ".txt", ".conf", ".1", ".2", ".backup", ".tar.gz", ".7z", ".yaml", ".json"]

def load_wordlist(brute_ext=False):
    if not os.path.exists("wordlist.txt"):
        print(Fore.YELLOW + "[!] wordlist.txt not found! Creating backup...")
        sample = [
            "/admin", "/.env", "/backup", "/config", "/debug", "/api", 
            "/cluster/admin", "/aws/latest/meta-data", "/internal", 
            "/upload", "/test", "/dev", "/staging"
        ]
        with open("wordlist.txt", "w") as f:
            f.write("\n".join(sample))
        paths = sample
    else:
        with open("wordlist.txt", "r", encoding="utf-8", errors="ignore") as f:
            paths = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    
    if brute_ext:
        extended = []
        for p in paths:
            extended.append(p)
            if '.' not in os.path.basename(p.rstrip('/')):
                for ext in EXTENSIONS:
                    extended.append(p + ext)
        return list(dict.fromkeys(extended))
    return paths

# ======================
# STATS TRACKER (PROFESSIONAL END STATS)
# ======================
class StatsTracker:
    def __init__(self, total_paths):
        self.total = total_paths
        self.processed = 0
        self.danger_count = 0
        self.start_time = time.time()
        self.waf_triggered = False
        self.consecutive_timeouts = 0
        self.lock = threading.Lock()
    
    def increment(self, is_danger=False, is_timeout=False):
        with self.lock:
            self.processed += 1
            if is_danger:
                self.danger_count += 1
            if is_timeout:
                self.consecutive_timeouts += 1
            else:
                self.consecutive_timeouts = 0
    
    def get_end_stats(self):
        duration = time.time() - self.start_time
        return {
            "total_requests": self.processed,
            "critical_found": self.danger_count,
            "duration_sec": duration,
            "avg_req_sec": self.processed / duration if duration > 0 else 0,
            "waf_triggered": self.waf_triggered
        }

# ======================
# CORE SCANNER (WITH ALL 10 SUGGESTIONS)
# ======================
def is_dangerous(response, url, status_code):
    text = response.text
    
    # Smart filter first
    if smart_filter(response, url):
        return False
    
    # Dedup by body hash
    body_hash = get_body_hash(response.content)
    if body_hash in DUPLICATE_CACHE:
        return False
    DUPLICATE_CACHE[body_hash] = True
    
    # Danger detection layers
    keyword_match = any(kw in url.lower() for kw in ["admin", "upload", "config", "backup", "debug", "api", "internal", "cluster"])
    leak_match = detect_leak(text)
    cve_match = has_cve_pattern(text)
    ai_match = ai_lite_heuristic(text, url)
    
    return keyword_match or leak_match or cve_match or ai_match or status_code in [200, 403]

def scan_worker(target, path, report_writer, stats_tracker, session, stealth_mode, delay_range, passive_mode, mode_tag, lock_print, checked_paths):
    if not path or path.startswith("#"):
        stats_tracker.increment()
        return
    
    # Mini-cache check
    if path in checked_paths:
        stats_tracker.increment()
        return
    checked_paths.add(path)
    
    url = f"{target.rstrip('/')}/{path.lstrip('/')}"
    skip_traps = ["/cdn-cgi/", "/wp-admin/", "/wp-content/", "/wp-includes/", "/_next/", "/static/"]
    if any(trap in url for trap in skip_traps):
        stats_tracker.increment()
        return
    
    try:
        # Request randomizer level 2
        if stealth_mode:
            parsed = urlparse(target)
            headers = get_stealth_headers(parsed.netloc)
            if delay_range:
                delay = random.uniform(delay_range[0], delay_range[1])
                time.sleep(delay)
        else:
            headers = {"User-Agent": "BilyCather/3.2"}
        
        # Passive mode = HEAD only
        method = "HEAD" if passive_mode else "GET"
        if passive_mode:
            r = session.head(url, timeout=(3, 6), headers=headers, verify=False, allow_redirects=False)
            size = int(r.headers.get("content-length", 0))
            text = ""
            danger = False  # No body = no leak detection
        else:
            r = session.get(url, timeout=(4, 8), headers=headers, verify=False, allow_redirects=False)
            size = len(r.content)
            text = r.text
            
            # WAF detector
            if not stats_tracker.waf_triggered and ("captcha" in text.lower() or "attention required" in text.lower()):
                stats_tracker.waf_triggered = True
                with lock_print:
                    print(Fore.MAGENTA + Back.RED + "[!] WAF TRIGGERED - ACTIVATING SLOW MODE" + Style.RESET_ALL)
            
            danger = is_dangerous(r, url, r.status_code)
        
        stats_tracker.increment(danger)
        
        # Slow mode auto-adaptive
        if stats_tracker.consecutive_timeouts >= 5:
            with lock_print:
                print(Fore.YELLOW + "[!] 5 timeouts detected - reducing threads to 5" + Style.RESET_ALL)
            # This will be handled in main thread
        
        if danger:
            report_writer.add_result(url, r.status_code, danger, size, text, mode_tag)
            
            # Critical echo mode + screenshot logger
            status_color = {
                200: Fore.GREEN, 302: Fore.CYAN, 403: Fore.MAGENTA, 
                500: Fore.RED, 401: Fore.YELLOW
            }.get(r.status_code, Fore.WHITE)
            marker = Fore.RED + "[!] CRITICAL LEAK" if detect_leak(text) else Fore.MAGENTA + "[!] CRITICAL PATH"
            line = f"{status_color}[{r.status_code}]{Style.RESET_ALL} {url} {marker}"
            
            with lock_print:
                danger_highlight(line)
                if not passive_mode:
                    print(Fore.CYAN + f"[OPEN] chrome {url}" + Style.RESET_ALL)  # Screenshot logger
        
    except requests.exceptions.Timeout:
        stats_tracker.increment(is_timeout=True)
    except Exception:
        stats_tracker.increment()

def run_scan(target, threads, stealth_mode, delay_range, proxy, brute_ext, passive_mode, astz_mode=False):
    import urllib3
    urllib3.disable_warnings()
    
    # Clear checkpoint if not ASTZ
    if not astz_mode:
        clear_checkpoint()
    
    # Load paths
    wordlist = load_wordlist(brute_ext=brute_ext or astz_mode)
    start_index = load_checkpoint() if astz_mode else 0
    paths_to_scan = wordlist[start_index:]
    
    print(Fore.GREEN + f"[✓] Starting with {len(paths_to_scan)} paths (from index {start_index})")
    
    # Setup
    proxies = {"http": proxy, "https": proxy} if proxy else None
    session = requests.Session()
    if proxy:
        session.proxies.update(proxies)
    session.max_redirects = 2
    
    mode_tag = "ASTZ" if astz_mode else ("BRUTE" if brute_ext else ("PASSIVE" if passive_mode else "STEALTH" if stealth_mode else "NORMAL"))
    report_writer = ReportWriter(target, mode_tag)
    stats_tracker = StatsTracker(len(paths_to_scan))
    lock_print = threading.Lock()
    checked_paths = set()  # Mini-cache per scan
    
    # Start time for stats
    start_time = time.time()
    
    # Launch workers
    active_threads = []
    for i, path in enumerate(paths_to_scan):
        # Save checkpoint every 100 paths in ASTZ mode
        if astz_mode and i % 100 == 0 and i > 0:
            save_checkpoint(start_index + i)
        
        # Auto-slow mode if WAF triggered or too many timeouts
        current_threads = threading.active_count()
        if stats_tracker.waf_triggered or stats_tracker.consecutive_timeouts >= 5:
            threads = 5
        
        while threading.active_count() > threads + 3:  # main + writer + stats
            time.sleep(0.01)
        
        t = threading.Thread(
            target=scan_worker,
            args=(target, path, report_writer, stats_tracker, session, stealth_mode, delay_range, passive_mode, mode_tag, lock_print, checked_paths),
            daemon=True
        )
        t.start()
        active_threads.append(t)
    
    # Wait completion
    for t in active_threads:
        t.join()
    
    # End stats
    end_stats = stats_tracker.get_end_stats()
    duration = time.time() - start_time
    
    # Clear checkpoint
    if astz_mode:
        clear_checkpoint()
    
    # Print professional end stats
    print("\n" + Fore.GREEN + "="*60)
    print(Fore.YELLOW + f"[✓] SCAN COMPLETED IN {duration:.1f} SECONDS")
    print(Fore.CYAN + f"    Total Requests: {end_stats['total_requests']}")
    print(Fore.MAGENTA + f"    Critical Found: {end_stats['critical_found']}")
    print(Fore.BLUE + f"    Avg Speed: {end_stats['avg_req_sec']:.1f} req/sec")
    if end_stats['waf_triggered']:
        print(Fore.RED + "    [!] WAF DETECTED - Results may be incomplete")
    print(Fore.GREEN + "="*60)
    
    report_writer.close()
    return report_writer.json_file, report_writer.txt_file, end_stats['critical_found']

# ======================
# MAIN (NO ARGPARSE - CLEAN CLI)
# ======================
def main():
    print_banner()
    
    print(Fore.YELLOW + "[i] ASTZ MODE = All Scan Triple Zero (Brute+Stealth+AI)")
    print(Fore.YELLOW + "    Usage: python main.py --proxy socks5://127.0.0.1:9150\n")
    
    while True:
        print(Fore.GREEN + "="*60)
        print(Fore.YELLOW + "  [1] Normal Scan")
        print(Fore.YELLOW + "  [2] Stealth Scan")
        print(Fore.YELLOW + "  [3] ASTZ MODE (ALL ENGINES)")
        print(Fore.RED + "  [4] 🔥 NUCLEAR MODE (ASTZ + Max Bruteforce)")
        print(Fore.YELLOW + "  [5] Exit")
        print(Fore.GREEN + "="*60)
        choice = input(Fore.YELLOW + "[>] Choose: " + Style.RESET_ALL).strip()
        
        if choice == "5":
            print(Fore.CYAN + "\n[!] Panther signing off. Stay dangerous.\n")
            break
        
        target = input(Fore.YELLOW + "\n[>] Target URL: " + Style.RESET_ALL).strip()
        if not target.startswith(('http://', 'https://')):
            target = 'https://' + target
        
        # Smart thread defaults
        default_threads = 25 if choice in ["3", "4"] else 15
        thr = input(Fore.YELLOW + f"[>] Threads (default={default_threads}): " + Style.RESET_ALL).strip()
        threads = min(100, max(3, int(thr) if thr.isdigit() else default_threads))
        
        proxy = None
        if "--proxy" in sys.argv:
            idx = sys.argv.index("--proxy")
            if idx + 1 < len(sys.argv):
                proxy = sys.argv[idx + 1]
        
        try:
            if choice == "1":  # Normal
                jsonf, txtf, danger_count = run_scan(
                    target=target,
                    threads=threads,
                    stealth_mode=False,
                    delay_range=None,
                    proxy=proxy,
                    brute_ext=False,
                    passive_mode=False
                )
            elif choice == "2":  # Stealth
                jsonf, txtf, danger_count = run_scan(
                    target=target,
                    threads=threads,
                    stealth_mode=True,
                    delay_range=(0.2, 1.0),
                    proxy=proxy,
                    brute_ext=False,
                    passive_mode=False
                )
            elif choice in ["3", "4"]:  # ASTZ / NUCLEAR
                jsonf, txtf, danger_count = run_scan(
                    target=target,
                    threads=threads,
                    stealth_mode=True,
                    delay_range=(0.05, 0.4) if choice == "4" else (0.1, 0.7),
                    proxy=proxy,
                    brute_ext=True,
                    passive_mode=False,
                    astz_mode=True
                )
            
            print(Fore.GREEN + f"\n[✓] REPORTS GENERATED:\n    → {jsonf}\n    → {txtf}")
            if danger_count > 0:
                print(Fore.MAGENTA + f"[!] {danger_count} CRITICAL PATHS FOUND - CHECK REPORTS")
            input(Fore.CYAN + "\n[>] Press ENTER to continue...")
            
        except KeyboardInterrupt:
            print(Fore.RED + "\n[!] Scan interrupted. ASTZ checkpoint saved.")
            time.sleep(1)
        except Exception as e:
            print(Fore.RED + f"\n[CRITICAL] {str(e)}")
            time.sleep(2)

def save_checkpoint(index):
    with open(CHECKPOINT_FILE, "w") as f:
        f.write(str(index))

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print(Fore.RED + "\n\n[!] Emergency shutdown. Checkpoint preserved.")
        sys.exit(1)