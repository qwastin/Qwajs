import sys
import os
import re
import json
import time
import threading
import asyncio
import random
import hashlib
import csv
from io import StringIO
from datetime import datetime, timedelta
from collections import defaultdict
from typing import Optional, Any, Dict, List, Tuple

# ============= ПРОВЕРКА ЗАВИСИМОСТЕЙ =============
def install_dependencies():
    try:
        import telebot
        import httpx
        import requests
        from bs4 import BeautifulSoup
    except ImportError:
        print("📦 Устанавливаю зависимости...")
        os.system("pip install pyTelegramBotAPI httpx requests beautifulsoup4")
        print("✅ Зависимости установлены!")

install_dependencies()

import telebot
from telebot import types
import httpx
import requests
from bs4 import BeautifulSoup

# ============= ВСЕ ТОКЕНЫ И API КЛЮЧИ =============
BOT_TOKEN = "8806373437:AAHwMMB4iGy8GeVEh6kRdmDWnYQ01qKKuJk"
VK_TOKEN = "0af157510af157510af15751aa0a89e69600af10af157516a0bc15996e74fe2b440998c"
LEAKCHECK_KEY = "4344cd645b6e6cc2559c1a92017d9bfa12e4e4b1"
SMSC_LOGIN = "kirahacker333"
SMSC_PSW = "Zangar5050!"
NUMLOOKUP_KEY = "num_live_sL8EgCimFaiqCAxcd8peRCkInxUWX2Zg1h1ceMIf"
IPGEO_API_KEY = "73d99145d2e948779263360bfeb67ecc"
SHODAN_KEY = "i7SlTEgdEoz3aNPKn6tH7aHFKwqmPrPF"
ABUSEIPDB_KEY = "70bcb231c3ae0194917804f23f6f96843bffec2bf2304f09f24b327c3f340d2d769689af42c8790d"
HUNTER_API_KEY = "c750a854258bf1a9c264f6166ca7e34f0a3c783d"
DEPSEARCH_TOKEN = "WDTHx2vqZGE38gchBe7oAewzB9ZPNpxU"
DEPSEARCH_BACKUP_TOKEN = "XV1rGjJyryowCyGMKqfJ72ozJtF0bhoF"

# ============= CRYVEN.INFO API =============
CRYVEN_API_URL = "https://cryven.info/api/search"
CRYVEN_API_TELEGRAM_URL = "https://cryven.info/api/telegram/search"
CRYVEN_API_PHOTO_URL = "https://cryven.info/api/photo/search"
CRYVEN_API_TOKEN = "@thremorr:v6QYvafY"

# ============= AI КОНФИГУРАЦИЯ =============
AI_PROVIDER = "ollama"
OPENAI_API_KEY = ""
OPENAI_MODEL = "gpt-4o"
ANTHROPIC_API_KEY = ""
ANTHROPIC_MODEL = "claude-3-sonnet-20240229"
GEMINI_API_KEY = ""
GEMINI_MODEL = "gemini-2.0-flash"
OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3.2"
CUSTOM_URL = ""
CUSTOM_API_KEY = ""
CUSTOM_MODEL = ""
AI_SYSTEM_PROMPT = "Ты профессиональный OSINT аналитик. Отвечай точно, структурированно, без лишней информации. Используй эмодзи для наглядности."

if not BOT_TOKEN:
    print("❌ ОШИБКА: BOT_TOKEN не найден!")
    sys.exit(1)

# ============= КОНФИГУРАЦИЯ =============
ADMIN_IDS = [8557521484, 6138292855, 5277564584]
OWNER_ID = 8557521484

# ============= ПРОВЕРКА ПОДПИСКИ НА КАНАЛ =============
REQUIRED_CHANNEL_LINK = "https://t.me/+6mIvAkR24xQ5N2Jk"
REQUIRED_CHANNEL_ID = -1003939172746

def is_member(user_id):
    try:
        member = bot.get_chat_member(REQUIRED_CHANNEL_ID, user_id)
        return member.status == 'member'
    except:
        return False

def require_subscription(func):
    def wrapper(message):
        user_id = message.from_user.id
        if is_admin(user_id):
            return func(message)
        if is_member(user_id):
            return func(message)
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📢 ВСТУПИТЬ В КАНАЛ", url=REQUIRED_CHANNEL_LINK))
        markup.add(types.InlineKeyboardButton("🔄 Я ВСТУПИЛ", callback_data="check_member"))
        bot.send_message(
            message.chat.id,
            f"⟡ INFO CLEARANCE ⟡\n\n⌕ ДЛЯ ИСПОЛЬЗОВАНИЯ БОТА ВСТУПИТЕ В КАНАЛ:\n{REQUIRED_CHANNEL_LINK}\n\n⛁ ПОСЛЕ ВСТУПЛЕНИЯ НАЖМИТЕ «Я ВСТУПИЛ»",
            parse_mode="HTML",
            reply_markup=markup
        )
        return
    return wrapper

# ============= ДАННЫЕ ПОЛЬЗОВАТЕЛЕЙ =============
user_requests = defaultdict(list)
user_extra_requests = defaultdict(int)
user_request_history = defaultdict(list)
promocodes = {}
user_promo_used = defaultdict(list)
banned_users = set()
user_captcha = {}
ai_histories = {}
ai_sessions = set()
last_menu_msg = {}
pending_prompt_msg = {}

CAPTCHA_QUESTIONS = [
    {"q": "2 + 2 = ?", "a": "4"}, {"q": "5 - 3 = ?", "a": "2"},
    {"q": "3 * 3 = ?", "a": "9"}, {"q": "10 / 2 = ?", "a": "5"},
]

PRICES = {20: 15, 50: 30, 65: 40, 80: 50, 120: 85, 250: 150, "unlimited": 350}

# ============= ASYNC НАСТРОЙКИ =============
_loop = asyncio.new_event_loop()
_loop_thread = threading.Thread(target=_loop.run_forever, daemon=True)
_loop_thread.start()

def run_async(coro):
    future = asyncio.run_coroutine_threadsafe(coro, _loop)
    return future.result(timeout=90)

_client = None
_client_lock = asyncio.Lock()

async def get_client():
    global _client
    async with _client_lock:
        if _client is None or _client.is_closed:
            _client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0),
                limits=httpx.Limits(max_keepalive_connections=30),
                headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
                follow_redirects=True,
            )
    return _client

async def _get(url, headers=None, retries=3):
    for attempt in range(retries):
        try:
            client = await get_client()
            response = await client.get(url, headers=headers or {})
            if response.status_code == 200:
                return response
        except:
            if attempt < retries - 1:
                await asyncio.sleep(1)
            continue
    return None

async def _post(url, json_data=None, headers=None, retries=3):
    for attempt in range(retries):
        try:
            client = await get_client()
            response = await client.post(url, json=json_data, headers=headers or {})
            if response.status_code == 200:
                return response
        except:
            if attempt < retries - 1:
                await asyncio.sleep(1)
            continue
    return None

# ============= ФУНКЦИИ ДЛЯ ФОРМИРОВАНИЯ ЗАПРОСОВ К DEPSEARCH =============

def format_depsearch_query(query: str, query_type: str) -> str:
    query = query.strip()
    if any(query.startswith(p) for p in ['nick:', 'pass:', 'snils', 'inn', 'ip:', 'vkid', 'tt:', 'addr:', 'адрес:']):
        return query
    prefixes = {
        'nick': 'nick:',
        'password': 'pass:',
        'snils': 'snils',
        'inn': 'inn',
        'ip': 'ip:',
        'vk': 'vkid',
        'address': 'addr:',
    }
    if query_type in prefixes:
        return prefixes[query_type] + query
    return query

async def query_depsearch(query: str, query_type: str = "auto") -> Optional[str]:
    formatted_query = format_depsearch_query(query, query_type)
    for token in [DEPSEARCH_TOKEN, DEPSEARCH_BACKUP_TOKEN]:
        try:
            url = f"https://api.depsearch.sbs/quest={formatted_query}&token={token}&lang=ru"
            print(f"📡 DEPSEARCH REQ: {url[:100]}...")
            r = await _get(url)
            if r and r.status_code == 200:
                try:
                    data = r.json()
                    if isinstance(data, dict) and 'error' not in data:
                        return json.dumps(data, indent=2, ensure_ascii=False)
                    elif isinstance(data, list) and len(data) > 0:
                        return json.dumps(data, indent=2, ensure_ascii=False)
                except:
                    if r.text and len(r.text) > 10 and 'error' not in r.text.lower():
                        return r.text
            elif r and r.status_code == 429:
                print(f"⚠️ DEPSEARCH лимит: {r.text}")
                continue
            elif r and r.status_code == 403:
                print(f"❌ DEPSEARCH неверный токен: {token[:10]}...")
                continue
        except Exception as e:
            print(f"❌ DEPSEARCH ошибка: {e}")
            continue
    return None

# ============= ФУНКЦИИ ДЛЯ CRYVEN.INFO API =============

async def cryven_search(search_query: str) -> Optional[Dict]:
    """Запрос к API cryven.info - общий поиск"""
    try:
        url = f"{CRYVEN_API_URL}?search={search_query}&key={CRYVEN_API_TOKEN}"
        print(f"📡 CRYVEN API REQ: {url[:100]}...")
        
        r = await _get(url)
        
        if r and r.status_code == 200:
            try:
                data = r.json()
                return data
            except:
                return {"raw_response": r.text, "error": "Не удалось распарсить JSON"}
        else:
            print(f"⚠️ CRYVEN API статус: {r.status_code if r else 'None'}")
            return {"error": f"HTTP {r.status_code if r else 'No response'}", "query": search_query}
            
    except Exception as e:
        print(f"❌ CRYVEN API ошибка: {e}")
        return {"error": str(e), "query": search_query}

async def cryven_telegram_search(username: str) -> Optional[Dict]:
    """Sherlock поиск по Telegram через cryven.info"""
    try:
        url = f"{CRYVEN_API_TELEGRAM_URL}?search={username}&key={CRYVEN_API_TOKEN}"
        r = await _get(url)
        
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return {"text": r.text}
        return None
    except Exception as e:
        print(f"❌ CRYVEN TELEGRAM ошибка: {e}")
        return None

async def cryven_photo_search(image_url: str = None, image_base64: str = None) -> Optional[Dict]:
    """Поиск по лицу через cryven.info"""
    try:
        if image_url:
            url = f"{CRYVEN_API_PHOTO_URL}?image_url={image_url}&key={CRYVEN_API_TOKEN}"
            r = await _get(url)
        elif image_base64:
            r = await _post(
                CRYVEN_API_PHOTO_URL,
                json_data={"image_base64": image_base64, "key": CRYVEN_API_TOKEN}
            )
        else:
            return None
        
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return {"text": r.text}
        return None
    except Exception as e:
        print(f"❌ CRYVEN PHOTO ошибка: {e}")
        return None

# ============= API ЗАПРОСЫ =============

async def check_smsc(phone):
    try:
        r = await _get(f"https://smsc.ru/sys/info.php?get_operator=1&login={SMSC_LOGIN}&psw={SMSC_PSW}&phone={phone}")
        return r.text.strip() if r and r.status_code == 200 else None
    except:
        return None

async def check_numlookup(phone):
    try:
        r = await _get(f"https://api.numlookupapi.com/v1/validate/{phone}?apikey={NUMLOOKUP_KEY}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_leakcheck(query):
    try:
        r = await _get(f"https://leakcheck.net/api/public?key={LEAKCHECK_KEY}&check={query}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_ipinfo(ip):
    try:
        r = await _get(f"https://ipinfo.io/{ip}/json")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_ipwhois(ip):
    try:
        r = await _get(f"https://ipwhois.app/json/{ip}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_ipgeolocation(ip):
    try:
        r = await _get(f"https://api.ipgeolocation.io/ipgeo?apiKey={IPGEO_API_KEY}&ip={ip}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_shodan(ip):
    try:
        r = await _get(f"https://api.shodan.io/shodan/host/{ip}?key={SHODAN_KEY}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_abuseipdb(ip):
    try:
        r = await _get(f"https://api.abuseipdb.com/api/v2/check?ipAddress={ip}", headers={"Key": ABUSEIPDB_KEY})
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_vk_official(user_id):
    try:
        r = await _get(f"https://api.vk.com/method/users.get?user_ids={user_id}&access_token={VK_TOKEN}&v=5.199&fields=first_name,last_name,bdate,city")
        if r and r.status_code == 200:
            try:
                data = r.json()
                if 'response' in data and data['response']:
                    return data['response'][0]
            except:
                pass
    except:
        pass
    return None

async def check_egrul(inn):
    try:
        r = await _get(f"https://egrul.itsoft.ru/{inn}.json")
        if r and r.status_code == 200:
            return r.text[:2000]
    except:
        pass
    return None

async def check_zvonili(phone):
    phone_url = phone[1:] if phone.startswith('7') else phone
    try:
        r = await _get(f"https://zvonili.com/phone/{phone_url}")
        if r and r.status_code == 200:
            try:
                soup = BeautifulSoup(r.text, 'html.parser')
                result = {}
                main_content = soup.find('div', class_='col-lg-9')
                if main_content:
                    full_text = main_content.get_text()
                    op = re.search(r'оператору\s+([^в]+?)\s+в', full_text)
                    if op:
                        result['operator'] = op.group(1).strip()
                    reg = re.search(r'регионе\s+([^\n]+)', full_text)
                    if reg:
                        result['region'] = reg.group(1).strip()
                return result if result else None
            except:
                return None
    except:
        pass
    return None

async def check_htmlweb_geo(phone):
    try:
        r = await _get(f"https://htmlweb.ru/geo/api.php?json&telcod={phone}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_phone_reputation(phone):
    try:
        r = await _get(f"https://phone-reputation-api.com/check?number={phone}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_proxynova(email):
    try:
        r = await _get(f"https://api.proxynova.com/comb?query={email}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_cavalier(email):
    try:
        r = await _get(f"https://cavalier.hudsonrock.com/api/json/v2/osint-tools/search-by-email?email={email}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_hunter_verify(email):
    try:
        r = await _get(f"https://api.hunter.io/v2/email-verifier?email={email}&api_key={HUNTER_API_KEY}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_xposed(email):
    try:
        r = await _get(f"https://api.xposedornot.com/v1/check-email/{email}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_freegeoip(ip):
    try:
        r = await _get(f"https://freegeoip.app/json/{ip}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_ip2location(ip):
    try:
        r = await _get(f"https://api.ip2location.io/?key=965108E0429BB3E9329066D8D015564C&ip={ip}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_ipbase(ip):
    try:
        r = await _get(f"https://api.ipbase.com/v1/json/{ip}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_dbip(ip):
    try:
        r = await _get(f"https://api.db-ip.com/v2/free/{ip}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_ipleak(ip):
    try:
        r = await _get(f"https://ipleak.net/json/{ip}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_sypexgeo(ip):
    try:
        r = await _get(f"https://api.sypexgeo.net/json/{ip}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

async def check_geoplugin(ip):
    try:
        r = await _get(f"http://www.geoplugin.net/json.gp?ip={ip}")
        if r and r.status_code == 200:
            try:
                return r.json()
            except:
                return r.text
    except:
        return None

# ============= ПОИСКОВЫЕ ФУНКЦИИ =============

async def search_phone(phone: str):
    results = []
    
    # DepSearch
    dep_result = await query_depsearch(phone, "phone")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    # CRYVEN API
    cryven_result = await cryven_search(phone)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    # Другие API
    for api_func in [check_smsc, check_numlookup, check_leakcheck, check_zvonili, check_htmlweb_geo, check_phone_reputation]:
        try:
            res = await api_func(phone)
            if res:
                results.append((f"[{api_func.__name__.upper()}]", json.dumps(res, ensure_ascii=False) if isinstance(res, dict) else str(res)))
        except:
            pass
    
    return results

async def search_email(email: str):
    results = []
    
    dep_result = await query_depsearch(email, "email")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(email)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    for api_func in [check_leakcheck, check_proxynova, check_cavalier, check_hunter_verify, check_xposed]:
        try:
            res = await api_func(email)
            if res:
                results.append((f"[{api_func.__name__.upper()}]", json.dumps(res, ensure_ascii=False) if isinstance(res, dict) else str(res)))
        except:
            pass
    
    return results

async def search_ip(ip: str):
    results = []
    
    dep_result = await query_depsearch(ip, "ip")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(ip)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    for api_func in [check_ipinfo, check_ipwhois, check_ipgeolocation, check_freegeoip, check_ip2location, check_ipbase, check_dbip, check_ipleak, check_sypexgeo, check_geoplugin, check_shodan, check_abuseipdb]:
        try:
            res = await api_func(ip)
            if res:
                results.append((f"[{api_func.__name__.upper()}]", json.dumps(res, ensure_ascii=False) if isinstance(res, dict) else str(res)))
        except:
            pass
    
    return results

async def search_vk(vk_id: str):
    results = []
    
    dep_result = await query_depsearch(vk_id, "vk")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(vk_id)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    vk_result = await check_vk_official(vk_id)
    if vk_result:
        results.append(("[VK OFFICIAL]", json.dumps(vk_result, ensure_ascii=False)))
    
    return results

async def search_tg(tg_id: str):
    results = []
    
    dep_result = await query_depsearch(tg_id, "tg")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    # Специальный Telegram поиск через CRYVEN (Sherlock)
    tg_result = await cryven_telegram_search(tg_id)
    if tg_result:
        results.append(("[CRYVEN.TELEGRAM]", json.dumps(tg_result, indent=2, ensure_ascii=False)))
    
    return results

async def search_nick(nick: str):
    results = []
    
    dep_result = await query_depsearch(nick, "nick")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(nick)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    return results

async def search_egrul(inn: str):
    results = []
    
    dep_result = await query_depsearch(inn, "inn")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(inn)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    egrul_result = await check_egrul(inn)
    if egrul_result:
        results.append(("[ЕГРЮЛ]", egrul_result))
    
    return results

async def search_fio(fio: str):
    results = []
    
    dep_result = await query_depsearch(fio, "fio")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(fio)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    return results

async def search_snils(snils: str):
    results = []
    
    dep_result = await query_depsearch(snils, "snils")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(snils)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    return results

async def search_inn(inn: str):
    results = []
    
    dep_result = await query_depsearch(inn, "inn")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(inn)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    return results

async def search_address(address: str):
    results = []
    
    dep_result = await query_depsearch(address, "address")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(address)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    return results

async def search_passport(passport: str):
    results = []
    
    dep_result = await query_depsearch(passport, "passport")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(passport)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    return results

async def search_car(car: str):
    results = []
    
    dep_result = await query_depsearch(car, "car")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(car)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    return results

async def search_password(password: str):
    results = []
    
    dep_result = await query_depsearch(password, "password")
    if dep_result:
        results.append(("[DEPSEARCH]", dep_result))
    
    cryven_result = await cryven_search(password)
    if cryven_result:
        results.append(("[CRYVEN.INFO]", json.dumps(cryven_result, indent=2, ensure_ascii=False)))
    
    return results

# ============= AI ФУНКЦИИ =============
async def ask_ai(prompt: str, history: list = None) -> str:
    if history is None:
        history = []
    if AI_PROVIDER == "openai":
        return await ask_openai(prompt, history)
    elif AI_PROVIDER == "anthropic":
        return await ask_anthropic(prompt, history)
    elif AI_PROVIDER == "gemini":
        return await ask_gemini(prompt, history)
    elif AI_PROVIDER == "ollama":
        return await ask_ollama(prompt, history)
    elif AI_PROVIDER == "custom":
        return await ask_custom(prompt, history)
    else:
        return "❌ НЕВЕРНО УКАЗАН AI_PROVIDER"

async def ask_openai(prompt: str, history: list) -> str:
    try:
        messages = [{"role": "system", "content": AI_SYSTEM_PROMPT}]
        messages.extend(history[-10:])
        messages.append({"role": "user", "content": prompt})
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"},
                json={"model": OPENAI_MODEL, "messages": messages, "temperature": 0.7, "max_tokens": 2048}
            )
            if response.status_code == 200:
                return response.json()["choices"][0]["message"]["content"]
            else:
                return f"❌ ОШИБКА OpenAI: {response.status_code}"
    except Exception as e:
        return f"❌ ОШИБКА: {e}"

async def ask_anthropic(prompt: str, history: list) -> str:
    try:
        messages = []
        for msg in history[-10:]:
            messages.append({"role": msg["role"], "content": msg["content"]})
        messages.append({"role": "user", "content": prompt})
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={"x-api-key": ANTHROPIC_API_KEY, "anthropic-version": "2023-06-01", "Content-Type": "application/json"},
                json={"model": ANTHROPIC_MODEL, "max_tokens": 1024, "system": AI_SYSTEM_PROMPT, "messages": messages}
            )
            if response.status_code == 200:
                return response.json()["content"][0]["text"]
            else:
                return f"❌ ОШИБКА Anthropic: {response.status_code}"
    except Exception as e:
        return f"❌ ОШИБКА: {e}"

async def ask_gemini(prompt: str, history: list) -> str:
    try:
        context = ""
        for msg in history[-10:]:
            role = "Пользователь" if msg["role"] == "user" else "Ассистент"
            context += f"{role}: {msg['content']}\n"
        full_prompt = f"{AI_SYSTEM_PROMPT}\n\n{context}\nПользователь: {prompt}\nАссистент:"
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}",
                headers={"Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": full_prompt}]}], "generationConfig": {"temperature": 0.7, "maxOutputTokens": 2048}}
            )
            if response.status_code == 200:
                return response.json()["candidates"][0]["content"]["parts"][0]["text"]
            else:
                return f"❌ ОШИБКА Gemini: {response.status_code}"
    except Exception as e:
        return f"❌ ОШИБКА: {e}"

async def ask_ollama(prompt: str, history: list) -> str:
    try:
        messages = [{"role": "system", "content": AI_SYSTEM_PROMPT}]
        messages.extend(history[-10:])
        messages.append({"role": "user", "content": prompt})
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                OLLAMA_URL,
                headers={"Content-Type": "application/json"},
                json={"model": OLLAMA_MODEL, "messages": messages, "stream": False, "options": {"temperature": 0.7, "num_predict": 2048}}
            )
            if response.status_code == 200:
                return response.json()["message"]["content"]
            else:
                return f"❌ ОШИБКА Ollama: {response.status_code}"
    except Exception as e:
        return f"❌ ОШИБКА: {e}"

async def ask_custom(prompt: str, history: list) -> str:
    try:
        messages = [{"role": "system", "content": AI_SYSTEM_PROMPT}]
        messages.extend(history[-10:])
        messages.append({"role": "user", "content": prompt})
        headers = {"Content-Type": "application/json"}
        if CUSTOM_API_KEY:
            headers["Authorization"] = f"Bearer {CUSTOM_API_KEY}"
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                CUSTOM_URL,
                headers=headers,
                json={"model": CUSTOM_MODEL, "messages": messages, "temperature": 0.7, "max_tokens": 2048}
            )
            if response.status_code == 200:
                return response.json()["choices"][0]["message"]["content"]
            else:
                return f"❌ ОШИБКА Custom API: {response.status_code}"
    except Exception as e:
        return f"❌ ОШИБКА: {e}"

# ============= БОТ =============
bot = telebot.TeleBot(BOT_TOKEN)

def get_random_captcha():
    return random.choice(CAPTCHA_QUESTIONS)

def is_admin(user_id):
    return user_id in ADMIN_IDS or user_id == OWNER_ID

# ============= ФУНКЦИИ ДЛЯ ЗАПРОСОВ =============
def save_user_data():
    data = {
        "user_requests": {k: [d.isoformat() if hasattr(d, 'isoformat') else d for d in v] for k, v in dict(user_requests).items()},
        "user_extra_requests": dict(user_extra_requests),
        "user_request_history": dict(user_request_history),
        "promocodes": promocodes,
        "user_promo_used": dict(user_promo_used),
        "banned_users": list(banned_users)
    }
    try:
        with open("user_data.json", "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except:
        pass

def load_user_data():
    global user_requests, user_extra_requests, user_request_history, promocodes, user_promo_used, banned_users
    try:
        if os.path.exists("user_data.json"):
            with open("user_data.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                user_requests = defaultdict(list)
                for k, v in data.get("user_requests", {}).items():
                    for d in v:
                        try:
                            user_requests[int(k)].append(datetime.fromisoformat(d) if isinstance(d, str) else d)
                        except:
                            pass
                user_extra_requests = defaultdict(int, {int(k): v for k, v in data.get("user_extra_requests", {}).items()})
                user_request_history = defaultdict(list, {int(k): v for k, v in data.get("user_request_history", {}).items()})
                promocodes = data.get("promocodes", {})
                user_promo_used = defaultdict(list, {int(k): v for k, v in data.get("user_promo_used", {}).items()})
                banned_users = set(data.get("banned_users", []))
    except:
        pass

load_user_data()

def get_all_users():
    users = set()
    users.update(user_requests.keys())
    users.update(user_extra_requests.keys())
    users.update(user_request_history.keys())
    users.update(user_promo_used.keys())
    try:
        if os.path.exists("user_data.json"):
            with open("user_data.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                for k in data.get("user_requests", {}).keys():
                    try:
                        users.add(int(k))
                    except:
                        pass
                for k in data.get("user_extra_requests", {}).keys():
                    try:
                        users.add(int(k))
                    except:
                        pass
    except:
        pass
    return users

def can_make_request(user_id):
    if user_id in banned_users:
        return False, "⛔ ВЫ ЗАБАНЕНЫ"
    if is_admin(user_id):
        return True, "АДМИНИСТРАТОР"
    today = datetime.now().date()
    if user_id in user_requests:
        user_requests[user_id] = [d for d in user_requests[user_id] if d == today]
    daily_used = len(user_requests[user_id])
    extra_total = user_extra_requests.get(user_id, 0)
    if extra_total == 999999:
        return True, "ПРЕМИУМ"
    if extra_total > 0:
        return True, f"ДОПОЛНИТЕЛЬНЫЕ (осталось {extra_total})"
    if daily_used >= 4:
        return False, "ДНЕВНОЙ ЛИМИТ (4/4)"
    return True, f"ЕЖЕДНЕВНЫЕ (осталось {4 - daily_used}/4)"

def use_request(user_id, query_type, query_value):
    if is_admin(user_id):
        user_request_history[user_id].append({"date": datetime.now().isoformat(), "query_type": query_type, "query_value": query_value, "used": "admin"})
        save_user_data()
        return True
    today = datetime.now().date()
    if user_id in user_requests:
        user_requests[user_id] = [d for d in user_requests[user_id] if d == today]
    extra_total = user_extra_requests.get(user_id, 0)
    if extra_total > 0 and extra_total != 999999:
        user_extra_requests[user_id] -= 1
        user_request_history[user_id].append({"date": datetime.now().isoformat(), "query_type": query_type, "query_value": query_value, "used": f"дополнительный (осталось {user_extra_requests[user_id]})"})
        save_user_data()
        return True
    if extra_total == 999999:
        user_request_history[user_id].append({"date": datetime.now().isoformat(), "query_type": query_type, "query_value": query_value, "used": "премиум (безлимит)"})
        save_user_data()
        return True
    if len(user_requests[user_id]) < 4:
        user_requests[user_id].append(today)
        user_request_history[user_id].append({"date": datetime.now().isoformat(), "query_type": query_type, "query_value": query_value, "used": f"ежедневный (осталось {3 - len(user_requests[user_id])})"})
        save_user_data()
        return True
    return False

def add_requests(user_id, amount):
    if amount == "unlimited":
        user_extra_requests[user_id] = 999999
    else:
        user_extra_requests[user_id] += amount
    save_user_data()

def remove_requests(user_id, amount):
    if amount == "all":
        user_extra_requests[user_id] = 0
    else:
        current = user_extra_requests.get(user_id, 0)
        user_extra_requests[user_id] = max(0, current - amount)
    save_user_data()

def create_promocode(code, requests_amount, max_uses, created_by):
    if code in promocodes:
        return False
    promocodes[code] = {
        "requests": requests_amount,
        "max_uses": max_uses,
        "used_by": [],
        "created_by": created_by,
        "created_at": datetime.now().isoformat(),
        "active": True
    }
    save_user_data()
    return True

def use_promocode(user_id, code):
    if code not in promocodes:
        return False, "⌕ ПРОМОКОД НЕ НАЙДЕН"
    promo = promocodes[code]
    if not promo.get("active", True):
        return False, "⌕ ПРОМОКОД НЕАКТИВЕН"
    if len(promo["used_by"]) >= promo["max_uses"]:
        return False, f"⌕ ПРОМОКОД УЖЕ ИСПОЛЬЗОВАН {promo['max_uses']} РАЗ(А)"
    if user_id in promo["used_by"]:
        return False, "⌕ ВЫ УЖЕ ИСПОЛЬЗОВАЛИ ЭТОТ ПРОМОКОД"
    if promo["requests"] == "unlimited":
        add_requests(user_id, "unlimited")
    else:
        add_requests(user_id, promo["requests"])
    promo["used_by"].append(user_id)
    user_promo_used[user_id].append(code)
    save_user_data()
    remaining = promo["max_uses"] - len(promo["used_by"])
    return True, f"⟡ АКТИВИРОВАН! +{promo['requests']} ЗАПРОСОВ. ОСТАЛОСЬ АКТИВАЦИЙ: {remaining}"

def get_user_stats():
    stats = {}
    all_users = get_all_users()
    for uid in all_users:
        today = datetime.now().date()
        daily_used = len([d for d in user_requests.get(uid, []) if d == today])
        extra_total = user_extra_requests.get(uid, 0)
        total_queries = len(user_request_history.get(uid, []))
        stats[uid] = {
            "daily_used": daily_used,
            "extra_total": extra_total if extra_total != 999999 else "∞",
            "total_queries": total_queries,
            "is_admin": uid in ADMIN_IDS,
            "is_owner": uid == OWNER_ID
        }
    return stats

def get_user_requests_left(user_id):
    if is_admin(user_id):
        return "БЕЗЛИМИТ"
    extra_total = user_extra_requests.get(user_id, 0)
    if extra_total == 999999:
        return "БЕЗЛИМИТ (ПРЕМИУМ)"
    if extra_total > 0:
        return f"{extra_total} ДОПОЛНИТЕЛЬНЫХ"
    today = datetime.now().date()
    daily_used = len([d for d in user_requests.get(user_id, []) if d == today])
    return f"{4 - daily_used} / 4"

# ============= ФУНКЦИИ ДЛЯ ОЧИСТКИ =============
def clean_phone(phone):
    phone = re.sub(r'[\s\-\(\)\+]', '', phone)
    if phone.startswith('8') and len(phone) == 11:
        phone = '7' + phone[1:]
    if len(phone) == 10 and phone.startswith('9'):
        phone = '7' + phone
    return phone

def clean_ip(ip):
    return ip if re.match(r'^(\d{1,3}\.){3}\d{1,3}$', ip) else None

def clean_email(email):
    return email.lower() if re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email) else None

# ============= ФУНКЦИЯ ДЛЯ ЭКРАНИРОВАНИЯ HTML =============
def escape_html(text: str) -> str:
    if not text:
        return text
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')

# ============= ФУНКЦИИ ДЛЯ СТРУКТУРИРОВАНИЯ ДАННЫХ =============
def is_garbage_text(text: str) -> bool:
    # Cryven данные не фильтруем
    if "cryven" in str(text).lower():
        return False
    
    garbage_markers = [
        'лимит', 'бесплатн', 'зарегистрируй', 'сутки', 'осталось',
        'пополни', 'баланс', 'доступ', 'ошибка', 'error',
        'ограничен', 'закончил', 'кончился', 'тариф', 'подписк'
    ]
    text_lower = text.lower()
    for marker in garbage_markers:
        if marker in text_lower:
            return True
    return False

def extract_fio_from_data(data):
    if not data:
        return None
    patterns = [r'"fio"\s*:\s*"([^"]+)"', r'"full_name"\s*:\s*"([^"]+)"', r'"name"\s*:\s*"([А-Яа-яЁё\s]{5,})"', r'"ФИО"\s*:\s*"([^"]+)"', r'([А-Я][а-я]+)\s+([А-Я][а-я]+)\s+([А-Я][а-я]+)']
    for pattern in patterns:
        matches = re.findall(pattern, str(data), re.IGNORECASE)
        for match in matches:
            if isinstance(match, tuple) and len(match) == 3:
                name = f"{match[0]} {match[1]} {match[2]}"
            else:
                name = match if isinstance(match, str) else match[0]
            name = re.sub(r'[^\w\sА-Яа-яЁё\-]', '', name).strip()
            if len(name) > 5 and len(name.split()) >= 2 and not is_garbage_text(name):
                return name
    return None

def extract_address_from_data(data):
    if not data:
        return None
    patterns = [r'"address"\s*:\s*"([^"]{10,})"', r'"адрес"\s*:\s*"([^"]{10,})"', r'"location"\s*:\s*"([^"]{10,})"', r'адрес[:\s]+([А-Яа-я0-9\.,\-\s\/]{10,})']
    for pattern in patterns:
        matches = re.findall(pattern, str(data), re.IGNORECASE)
        for match in matches:
            addr = re.sub(r'[\\n\\r\t]', ' ', match).strip()
            if len(addr) > 8 and not is_garbage_text(addr):
                return addr
    return None

def extract_all_data(data_str):
    result = {
        'fio': [], 'phone': [], 'address': [], 'inn': [], 'snils': [],
        'birthdate': [], 'passport': [], 'email': [], 'credit_card': [],
        'operator': [], 'region': [], 'vk_id': [], 'tg_id': [],
        'banks': [], 'profiles': [], 'names_variants': []
    }
    
    lines = data_str.split('\n')
    clean_lines = [l for l in lines if not is_garbage_text(l)]
    clean_data = '\n'.join(clean_lines)
    
    # ФИО
    fio_patterns = [
        r'"fio"\s*:\s*"([А-Я][а-я]+\s+[А-Я][а-я]+\s+[А-Я][а-я]+)"',
        r'"full_name"\s*:\s*"([А-Я][а-я]+\s+[А-Я][а-я]+\s+[А-Я][а-я]+)"',
        r'"ФИО"\s*:\s*"([А-Я][а-я]+\s+[А-Я][а-я]+\s+[А-Я][а-я]+)"',
        r'([А-Я][а-я]+)\s+([А-Я][а-я]+)\s+([А-Я][а-я]+)',
    ]
    seen_fio = set()
    for pattern in fio_patterns:
        matches = re.findall(pattern, clean_data, re.UNICODE)
        for match in matches:
            if isinstance(match, tuple):
                valid_parts = [p.capitalize() for p in match if len(p) >= 2 and re.match(r'^[А-Яа-яЁё]+$', p) and not is_garbage_text(p)]
                if len(valid_parts) >= 2:
                    name = ' '.join(valid_parts)
                    if name not in seen_fio and len(name) > 5:
                        seen_fio.add(name)
                        result['fio'].append(name)
    
    # Телефоны
    phone_patterns = [r'\+7\d{10}', r'8\d{10}', r'"phone"\s*:\s*"(\+7\d{10})"']
    seen_phones = set()
    for pattern in phone_patterns:
        matches = re.findall(pattern, clean_data)
        for match in matches:
            phone = re.sub(r'[^\d+]', '', str(match))
            if phone.startswith('8'):
                phone = '+7' + phone[1:]
            elif phone.startswith('7') and len(phone) == 11 and not phone.startswith('+'):
                phone = '+' + phone
            if phone not in seen_phones and len(phone) >= 11 and not is_garbage_text(phone):
                seen_phones.add(phone)
                result['phone'].append(phone)
    
    # Email
    email_patterns = [r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}']
    seen_emails = set()
    for pattern in email_patterns:
        matches = re.findall(pattern, clean_data, re.IGNORECASE)
        for match in matches:
            email = match.lower()
            if email not in seen_emails and not is_garbage_text(email):
                seen_emails.add(email)
                result['email'].append(email)
    
    # Адреса
    addr_patterns = [r'г\.\s*[А-Яа-я]+\s+(?:ул\.|улица)\s+[А-Яа-я]+', r'"address"\s*:\s*"([^"]{15,})"']
    seen_addrs = set()
    for pattern in addr_patterns:
        matches = re.findall(pattern, clean_data, re.IGNORECASE)
        for match in matches:
            addr = match if isinstance(match, str) else match[0]
            addr = re.sub(r'[\\n\\r\t]', ' ', addr).strip()
            if len(addr) > 10 and not is_garbage_text(addr):
                if addr not in seen_addrs:
                    seen_addrs.add(addr)
                    result['address'].append(addr[:200])
    
    # Паспорта
    passport_patterns = [r'\b\d{4}\s?\d{6}\b', r'"passport"\s*:\s*"(\d{10})"']
    seen_passports = set()
    for pattern in passport_patterns:
        matches = re.findall(pattern, clean_data)
        for match in matches:
            passport = re.sub(r'[^\d]', '', str(match))
            if len(passport) == 10 and passport not in seen_passports and not is_garbage_text(passport):
                seen_passports.add(passport)
                result['passport'].append(passport)
    
    # СНИЛС
    snils_patterns = [r'\b\d{11}\b', r'"snils"\s*:\s*"(\d{11})"']
    seen_snils = set()
    for pattern in snils_patterns:
        matches = re.findall(pattern, clean_data)
        for match in matches:
            snils = re.sub(r'[^\d]', '', str(match))
            if len(snils) == 11 and snils not in seen_snils and not is_garbage_text(snils):
                seen_snils.add(snils)
                result['snils'].append(snils)
    
    # ИНН
    inn_patterns = [r'\b\d{10}\b', r'\b\d{12}\b', r'"inn"\s*:\s*"(\d{10,12})"']
    seen_inn = set()
    for pattern in inn_patterns:
        matches = re.findall(pattern, clean_data)
        for match in matches:
            inn = re.sub(r'[^\d]', '', str(match))
            if len(inn) in [10, 12] and inn not in seen_inn and not is_garbage_text(inn):
                seen_inn.add(inn)
                result['inn'].append(inn)
    
    # Даты рождения
    date_patterns = [r'\d{2}[./-]\d{2}[./-]\d{4}', r'\d{4}-\d{2}-\d{2}']
    seen_dates = set()
    for pattern in date_patterns:
        matches = re.findall(pattern, clean_data)
        for match in matches:
            if match not in seen_dates and not is_garbage_text(match):
                seen_dates.add(match)
                result['birthdate'].append(match)
    
    for key in result:
        result[key] = [item for item in result[key][:50] if not is_garbage_text(item)]
    
    return result

def calculate_counts(data_str, structured_data):
    counts = {}
    for fio in structured_data.get('fio', []):
        counts[f'fio_{fio}'] = len(re.findall(re.escape(fio), data_str, re.IGNORECASE))
    for phone in structured_data.get('phone', []):
        counts[f'phone_{phone}'] = len(re.findall(re.escape(phone), data_str))
    for email in structured_data.get('email', []):
        counts[f'email_{email}'] = len(re.findall(re.escape(email), data_str, re.IGNORECASE))
    for passport in structured_data.get('passport', []):
        counts[f'passport_{passport}'] = len(re.findall(re.escape(passport), data_str))
    for snils in structured_data.get('snils', []):
        counts[f'snils_{snils}'] = len(re.findall(re.escape(snils), data_str))
    for inn in structured_data.get('inn', []):
        counts[f'inn_{inn}'] = len(re.findall(re.escape(inn), data_str))
    return counts

# ============= ФУНКЦИЯ ДЛЯ ФОРМАТИРОВАНИЯ ОТВЕТА =============
def format_telegram_response(structured_data, counts):
    total_fields = sum(len(v) for v in structured_data.values())
    
    if total_fields == 0:
        return "⟡ INFO CLEARANCE ⟡\n\n⌕ ДАННЫЕ НЕ НАЙДЕНЫ\n\n⛁ ВОЗМОЖНЫЕ ПРИЧИНЫ:\n• НЕВЕРНЫЙ ФОРМАТ\n• ОШИБКА API\n• ДАННЫЕ ОТСУТСТВУЮТ\n\n¤ ПОКУПКА — @thremorr"
    
    text = "⟡ INFO CLEARANCE ⟡\n\n"
    
    if structured_data.get('fio'):
        text += "👤 ФИО\n"
        for fio in structured_data['fio'][:5]:
            count = counts.get(f'fio_{fio}', 0)
            text += f"  ⌁ {escape_html(fio)} ✖ {count}\n"
        text += "\n"
    
    if structured_data.get('phone'):
        text += "📞 ТЕЛЕФОНЫ\n"
        for phone in structured_data['phone'][:5]:
            count = counts.get(f'phone_{phone}', 0)
            text += f"  ⌁ <code>{escape_html(phone)}</code> ✖ {count}\n"
        text += "\n"
    
    if structured_data.get('email'):
        text += "✉ EMAIL\n"
        for email in structured_data['email'][:5]:
            count = counts.get(f'email_{email}', 0)
            text += f"  ⌁ <code>{escape_html(email)}</code> ✖ {count}\n"
        text += "\n"
    
    if structured_data.get('passport'):
        text += "🛂 ПАСПОРТА\n"
        for passport in structured_data['passport'][:3]:
            count = counts.get(f'passport_{passport}', 0)
            text += f"  ⌁ <code>{passport}</code> ✖ {count}\n"
        text += "\n"
    
    if structured_data.get('snils'):
        text += "🆔 СНИЛС\n"
        for snils in structured_data['snils'][:3]:
            count = counts.get(f'snils_{snils}', 0)
            text += f"  ⌁ <code>{snils}</code> ✖ {count}\n"
        text += "\n"
    
    if structured_data.get('inn'):
        text += "🔢 ИНН\n"
        for inn in structured_data['inn'][:3]:
            count = counts.get(f'inn_{inn}', 0)
            text += f"  ⌁ <code>{inn}</code> ✖ {count}\n"
        text += "\n"
    
    if structured_data.get('address'):
        text += "📍 АДРЕСА\n"
        for addr in structured_data['address'][:3]:
            short_addr = addr[:80] + '...' if len(addr) > 80 else addr
            text += f"  ⌁ {escape_html(short_addr)}\n"
        text += "\n"
    
    if structured_data.get('birthdate'):
        text += "🎂 ДАТЫ РОЖДЕНИЯ\n"
        for bdate in structured_data['birthdate'][:3]:
            text += f"  ⌁ <code>{bdate}</code>\n"
        text += "\n"
    
    text += f"▣ НАЙДЕНО ПОЛЕЙ: {total_fields}\n"
    text += f"⏱ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    text += "¤ ПОКУПКА — @thremorr"
    
    return text

# ============= HTML ОТЧЕТ =============
def create_html_report(title, sections, report_type, fio_info=None, address_info=None, additional_results=None):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    request_id = hashlib.md5(f"{title}{timestamp}".encode()).hexdigest()[:8]

    all_sections = list(sections)
    if additional_results:
        for label, data in additional_results:
            if label not in [s[0] for s in all_sections]:
                all_sections.append((f"[ДОП. ПОИСК] {label}", data))

    all_data_str = ""
    for _, data in all_sections:
        all_data_str += str(data) + " "
    
    structured_data = extract_all_data(all_data_str)
    counts = calculate_counts(all_data_str, structured_data)
    
    info_blocks = ""
    
    if structured_data.get('fio'):
        info_blocks += '<div class="info-block"><div class="info-title">👤 ФИО</div><div class="info-grid">'
        for fio in structured_data['fio']:
            count = counts.get(f'fio_{fio}', 0)
            info_blocks += f'<div class="info-item" onclick="copyToClipboard(\'{escape_html(fio)}\')"><span class="info-value">{escape_html(fio)}</span><span class="info-count">✖ {count}</span></div>'
        info_blocks += '</div></div>'
    
    if structured_data.get('phone'):
        info_blocks += '<div class="info-block"><div class="info-title">📞 ТЕЛЕФОНЫ</div><div class="info-grid">'
        for phone in structured_data['phone']:
            count = counts.get(f'phone_{phone}', 0)
            raw_id = f"raw_{hashlib.md5(phone.encode()).hexdigest()[:8]}"
            info_blocks += (
                f'<div class="info-item-wrap">'
                f'<div class="info-item" onclick="toggleRaw(\'{raw_id}\', \'{escape_html(phone)}\')">'
                f'<span class="info-value">{escape_html(phone)}</span>'
                f'<span class="info-count">✖ {count} ▼</span>'
                f'</div>'
                f'<div class="raw-block" id="{raw_id}"><div class="raw-line">Данные из API</div></div>'
                f'</div>'
            )
        info_blocks += '</div></div>'
    
    if structured_data.get('email'):
        info_blocks += '<div class="info-block"><div class="info-title">✉ EMAIL</div><div class="info-grid">'
        for email in structured_data['email']:
            count = counts.get(f'email_{email}', 0)
            info_blocks += f'<div class="info-item" onclick="copyToClipboard(\'{escape_html(email)}\')"><span class="info-value">{escape_html(email)}</span><span class="info-count">✖ {count}</span></div>'
        info_blocks += '</div></div>'
    
    if structured_data.get('passport'):
        info_blocks += '<div class="info-block"><div class="info-title">🛂 ПАСПОРТА</div><div class="info-grid">'
        for passport in structured_data['passport']:
            count = counts.get(f'passport_{passport}', 0)
            info_blocks += f'<div class="info-item" onclick="copyToClipboard(\'{passport}\')"><span class="info-value">{passport}</span><span class="info-count">✖ {count}</span></div>'
        info_blocks += '</div></div>'
    
    if structured_data.get('snils'):
        info_blocks += '<div class="info-block"><div class="info-title">🆔 СНИЛС</div><div class="info-grid">'
        for snils in structured_data['snils']:
            count = counts.get(f'snils_{snils}', 0)
            info_blocks += f'<div class="info-item" onclick="copyToClipboard(\'{snils}\')"><span class="info-value">{snils}</span><span class="info-count">✖ {count}</span></div>'
        info_blocks += '</div></div>'
    
    if structured_data.get('inn'):
        info_blocks += '<div class="info-block"><div class="info-title">🔢 ИНН</div><div class="info-grid">'
        for inn in structured_data['inn']:
            count = counts.get(f'inn_{inn}', 0)
            info_blocks += f'<div class="info-item" onclick="copyToClipboard(\'{inn}\')"><span class="info-value">{inn}</span><span class="info-count">✖ {count}</span></div>'
        info_blocks += '</div></div>'
    
    if structured_data.get('address'):
        info_blocks += '<div class="info-block"><div class="info-title">📍 АДРЕСА</div><div class="info-grid">'
        for addr in structured_data['address']:
            esc_addr = escape_html(addr).replace("'", "&#39;").replace('"', '&quot;')
            info_blocks += f'<div class="info-item" onclick="copyToClipboard(\'{esc_addr}\')"><span class="info-value">{escape_html(addr[:150])}</span><span class="info-count">✖ 1</span></div>'
        info_blocks += '</div></div>'
    
    if structured_data.get('birthdate'):
        info_blocks += '<div class="info-block"><div class="info-title">🎂 ДАТЫ РОЖДЕНИЯ</div><div class="info-grid">'
        for bdate in structured_data['birthdate']:
            info_blocks += f'<div class="info-item" onclick="copyToClipboard(\'{bdate}\')"><span class="info-value">{bdate}</span><span class="info-count">✖ 1</span></div>'
        info_blocks += '</div></div>'
    
    if structured_data.get('banks'):
        info_blocks += '<div class="info-block"><div class="info-title">🏦 БАНКИ</div><div class="info-grid tags">'
        for bank in structured_data['banks']:
            info_blocks += f'<span class="tag" onclick="copyToClipboard(\'{escape_html(bank)}\')">{escape_html(bank)}</span>'
        info_blocks += '</div></div>'
    
    if structured_data.get('names_variants'):
        info_blocks += '<div class="info-block"><div class="info-title">📝 ВОЗМОЖНЫЕ ИМЕНА</div><div class="info-grid tags">'
        for name in structured_data['names_variants']:
            info_blocks += f'<span class="tag" onclick="copyToClipboard(\'{escape_html(name)}\')">{escape_html(name)}</span>'
        info_blocks += '</div></div>'

    # CRYVEN.INFO результаты (сырые)
    cryven_data = None
    for label, data in all_sections:
        if "CRYVEN" in label:
            cryven_data = data
            break

    if cryven_data:
        info_blocks += '<div class="info-block"><div class="info-title">🔍 CRYVEN.INFO РЕЗУЛЬТАТЫ</div><div class="info-grid">'
        try:
            if isinstance(cryven_data, str):
                parsed = json.loads(cryven_data)
            else:
                parsed = cryven_data
            
            if isinstance(parsed, dict):
                # Быстрые результаты
                if "fast-result" in parsed and parsed["fast-result"]:
                    info_blocks += '<div class="info-subtitle">⚡ Быстрые результаты</div>'
                    for k, v in parsed["fast-result"].items():
                        if v:
                            info_blocks += f'<div class="info-item" onclick="copyToClipboard(\'{escape_html(str(v))}\')"><span class="info-value">{escape_html(k)}</span><span class="info-count">✖ 1</span></div>'
                
                # Полные результаты
                if "full-result" in parsed and parsed["full-result"]:
                    info_blocks += '<div class="info-subtitle">📋 Полные результаты</div>'
                    for section, content in parsed["full-result"].items():
                        if content:
                            info_blocks += f'<div class="info-item" style="flex-direction:column; align-items:flex-start;"><span class="info-value" style="font-weight:bold;">{escape_html(section)}</span><span class="info-value" style="font-size:11px;">{escape_html(str(content)[:200])}</span></div>'
                
                # Детектированный тип
                if parsed.get("detected_type"):
                    info_blocks += f'<div class="info-item"><span class="info-value">🔍 Определённый тип</span><span class="info-count">{parsed["detected_type"]}</span></div>'
                
                # Количество результатов
                if parsed.get("results_count") is not None:
                    info_blocks += f'<div class="info-item"><span class="info-value">📊 Найдено результатов</span><span class="info-count">{parsed["results_count"]}</span></div>'
                
                # Время поиска
                if parsed.get("search_time"):
                    info_blocks += f'<div class="info-item"><span class="info-value">⏱ Время поиска</span><span class="info-count">{parsed["search_time"]} сек</span></div>'
                
                # Количество источников
                if parsed.get("sources_count"):
                    info_blocks += f'<div class="info-item"><span class="info-value">📡 Источников</span><span class="info-count">{parsed["sources_count"]}</span></div>'
                
                # Проверка на ошибку
                if parsed.get("error"):
                    info_blocks += f'<div class="info-item" style="background:#2a1a1a;"><span class="info-value">❌ Ошибка</span><span class="info-count">{parsed["error"]}</span></div>'
        except:
            info_blocks += f'<div class="info-item" onclick="copyToClipboard(\'{escape_html(str(cryven_data)[:500])}\')"><span class="info-value">Сырые данные</span><span class="info-count">▼</span></div>'
        
        info_blocks += '</div></div>'

    total_fields = sum(len(v) for v in structured_data.values())
    
    html_template = f'''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>⟡ INFO CLEARANCE ⟡ {escape_html(title)}</title>
<style>
    @import url('https://fonts.googleapis.com/css2?family=Share+Tech+Mono&display=swap');
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{
        background: linear-gradient(135deg, #0a0a0f 0%, #0d0b14 100%);
        color: #e2ddf5;
        font-family: 'Share Tech Mono', 'Courier New', monospace;
        font-size: 13px;
        line-height: 1.6;
        min-height: 100vh;
        padding: 24px 16px 48px;
        position: relative;
        overflow-x: hidden;
    }}
    #particle-canvas {{ position: fixed; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 0; }}
    .container {{ max-width: 1000px; margin: 0 auto; position: relative; z-index: 2; }}
    .header {{
        background: linear-gradient(135deg, rgba(15,10,25,0.95), rgba(10,8,18,0.95));
        backdrop-filter: blur(12px);
        border: 1px solid rgba(124,77,220,0.5);
        border-radius: 20px;
        padding: 28px 32px;
        margin-bottom: 32px;
        text-align: center;
    }}
    .neon-title {{ font-size: 34px; font-weight: 800; background: linear-gradient(135deg, #c4a5ff, #9b6eff, #7c4ddc, #c4a5ff); -webkit-background-clip: text; background-clip: text; color: transparent; animation: textGlow 2s ease-in-out infinite alternate; }}
    @keyframes textGlow {{ from {{ text-shadow: 0 0 15px rgba(176,132,245,0.3); }} to {{ text-shadow: 0 0 25px rgba(176,132,245,0.7); }} }}
    .subtitle {{ font-size: 10px; color: #7c4ddc; letter-spacing: 3px; margin-top: 8px; }}
    .query {{
        background: rgba(0,0,0,0.5);
        border: 1px solid #3d2d6e;
        border-radius: 12px;
        padding: 14px 22px;
        font-size: 14px;
        color: #c4a5ff;
        font-family: monospace;
        margin: 20px 0;
        text-align: center;
    }}
    .stats {{
        display: flex;
        justify-content: center;
        gap: 20px;
        margin-bottom: 32px;
        flex-wrap: wrap;
    }}
    .stat-card {{
        background: rgba(10,8,18,0.9);
        border: 1px solid #3d2d6e;
        border-radius: 14px;
        padding: 12px 24px;
        text-align: center;
        min-width: 100px;
    }}
    .stat-num {{ font-size: 32px; font-weight: 800; background: linear-gradient(135deg, #b084f5, #7c4ddc); -webkit-background-clip: text; background-clip: text; color: transparent; }}
    .stat-label {{ font-size: 9px; color: #9b90c8; text-transform: uppercase; margin-top: 5px; }}
    .info-block {{
        background: rgba(10,8,18,0.85);
        border: 1px solid #2a1f3a;
        border-radius: 16px;
        padding: 20px;
        margin-bottom: 20px;
        transition: all 0.3s;
    }}
    .info-block:hover {{ border-color: #7c4ddc; transform: translateX(5px); }}
    .info-title {{
        font-size: 16px;
        font-weight: 700;
        color: #c084fc;
        margin-bottom: 16px;
        padding-bottom: 8px;
        border-bottom: 1px solid #2a1f3a;
        display: flex;
        align-items: center;
        gap: 8px;
    }}
    .info-subtitle {{
        font-size: 13px;
        font-weight: bold;
        color: #9b6eff;
        margin: 10px 0 5px 0;
        padding-left: 5px;
        border-left: 2px solid #7c4ddc;
    }}
    .info-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
        gap: 12px;
    }}
    .info-grid.tags {{
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
    }}
    .info-item {{
        background: #0a0a0f;
        border-radius: 10px;
        padding: 10px 14px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        cursor: pointer;
        transition: all 0.2s;
        border: 1px solid #1a1a2a;
    }}
    .info-item:hover {{
        background: #1a1a2a;
        border-color: #7c4ddc;
        transform: translateX(3px);
    }}
    .info-value {{ font-family: monospace; font-size: 12px; color: #c4a5ff; word-break: break-all; }}
    .info-count {{ font-size: 10px; color: #a855f7; }}
    .tag {{
        background: #1a1a2a;
        border-radius: 20px;
        padding: 6px 14px;
        font-size: 11px;
        cursor: pointer;
        transition: all 0.2s;
        border: 1px solid #2a1f3a;
        color: #c4a5ff;
    }}
    .tag:hover {{
        background: #2a2a3a;
        border-color: #7c4ddc;
        transform: translateY(-2px);
    }}
    .footer {{
        margin-top: 40px;
        padding-top: 20px;
        text-align: center;
        border-top: 1px solid #2a1f3a;
        font-size: 10px;
        color: #5c5280;
        display: flex;
        justify-content: space-between;
        flex-wrap: wrap;
    }}
    .info-item-wrap {{ display: flex; flex-direction: column; gap: 0; }}
    .raw-block {{
        display: none;
        background: #060608;
        border: 1px solid #3d2d6e;
        border-top: none;
        border-radius: 0 0 10px 10px;
        padding: 10px 14px;
        font-size: 11px;
        color: #a890d0;
        word-break: break-all;
        max-height: 200px;
        overflow-y: auto;
    }}
    .raw-block.open {{ display: block; }}
    .raw-line {{
        padding: 3px 0;
        border-bottom: 1px solid #1a1020;
        font-family: monospace;
        line-height: 1.5;
    }}
    .toast {{
        position: fixed;
        bottom: 20px;
        right: 20px;
        background: #1a1a2a;
        border: 1px solid #a855f7;
        border-radius: 10px;
        padding: 10px 18px;
        font-size: 12px;
        color: #c084fc;
        z-index: 1000;
        animation: fadeOut 2s ease;
    }}
    @keyframes fadeOut {{
        0% {{ opacity: 1; }}
        70% {{ opacity: 1; }}
        100% {{ opacity: 0; visibility: hidden; }}
    }}
    @media (max-width: 700px) {{
        .header {{ padding: 20px; }}
        .neon-title {{ font-size: 24px; }}
        .info-grid {{ grid-template-columns: 1fr; }}
    }}
</style>
</head>
<body>
<canvas id="particle-canvas"></canvas>
<div class="container">
<div class="header">
<div class="neon-title">⟡ INFO CLEARANCE ⟡</div>
<div class="subtitle">OSINT INTELLIGENCE SYSTEM</div>
<div class="query">⌕ {escape_html(title)}</div>
<div class="stats">
<div class="stat-card"><div class="stat-num">{len([v for v in structured_data.values() if v])}</div><div class="stat-label">КАТЕГОРИЙ</div></div>
<div class="stat-card"><div class="stat-num">{total_fields}</div><div class="stat-label">НАЙДЕНО</div></div>
<div class="stat-card"><div class="stat-num">{timestamp.split()[1]}</div><div class="stat-label">ВРЕМЯ</div></div>
</div>
</div>
{info_blocks if info_blocks else '<div class="info-block" style="text-align:center; padding:40px;">⌕ ДАННЫЕ НЕ НАЙДЕНЫ</div>'}
<div class="footer"><span>INFO CLEARANCE — ОСИНТ ОТЧЁТ</span><span>#{request_id}</span><span>{timestamp}</span></div>
</div>
<script>
    function toggleRaw(id, phone) {{
        const block = document.getElementById(id);
        if (!block) return;
        if (block.classList.contains('open')) {{
            block.classList.remove('open');
        }} else {{
            block.classList.add('open');
            if(phone) copyToClipboard(phone);
        }}
    }}
    function copyToClipboard(text) {{
        if (!text || text === '—') return;
        navigator.clipboard.writeText(text).then(() => {{
            showToast('✓ ' + text.slice(0, 50));
        }}).catch(() => {{
            const textarea = document.createElement('textarea');
            textarea.value = text;
            document.body.appendChild(textarea);
            textarea.select();
            document.execCommand('copy');
            document.body.removeChild(textarea);
            showToast('✓ ' + text.slice(0, 50));
        }});
    }}
    function showToast(message) {{
        const toast = document.createElement('div');
        toast.className = 'toast';
        toast.textContent = message;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 2000);
    }}
    (function() {{
        const canvas = document.getElementById('particle-canvas');
        const ctx = canvas.getContext('2d');
        let width, height, particles = [];
        function resizeCanvas() {{ width = window.innerWidth; height = window.innerHeight; canvas.width = width; canvas.height = height; }}
        class Particle {{
            constructor() {{
                this.x = Math.random() * width;
                this.y = Math.random() * height;
                this.size = Math.random() * 2 + 0.5;
                this.speedY = Math.random() * 0.5 + 0.1;
                this.speedX = (Math.random() - 0.5) * 0.2;
                this.opacity = Math.random() * 0.3 + 0.05;
                this.color = `rgba(124, 77, 220, ${{this.opacity}})`;
            }}
            update() {{
                this.x += this.speedX;
                this.y += this.speedY;
                if (this.y > height) {{ this.y = -5; this.x = Math.random() * width; }}
            }}
            draw() {{ ctx.beginPath(); ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2); ctx.fillStyle = this.color; ctx.fill(); }}
        }}
        function initParticles() {{ particles = []; for (let i = 0; i < 120; i++) particles.push(new Particle()); }}
        function animate() {{ ctx.clearRect(0, 0, width, height); particles.forEach(p => {{ p.update(); p.draw(); }}); requestAnimationFrame(animate); }}
        window.addEventListener('resize', () => {{ resizeCanvas(); initParticles(); }});
        resizeCanvas(); initParticles(); animate();
    }})();
</script>
</body>
</html>'''
    return html_template

# ============= МЕНЮ =============
def get_main_menu(user_id):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(types.InlineKeyboardButton("⌕ ПРОБИВ", callback_data="probitie"), types.InlineKeyboardButton("⛁ ПОИСК ПО БАЗАМ", callback_data="search_bases"))
    markup.row(types.InlineKeyboardButton("✦ АССИСТЕНТ ИИ", callback_data="ai_assistant"), types.InlineKeyboardButton("◎ ПРОФИЛЬ", callback_data="profile"))
    markup.row(types.InlineKeyboardButton("¤ ПРАЙС", callback_data="prices"), types.InlineKeyboardButton("⟡ ПРОМОКОД", callback_data="activate_promo"))
    if is_admin(user_id):
        markup.row(types.InlineKeyboardButton("≡ АДМИН-ПАНЕЛЬ", callback_data="admin_panel"))
    return markup

def get_admin_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.row(types.InlineKeyboardButton("✚ ВЫДАТЬ", callback_data="admin_give"), types.InlineKeyboardButton("⨯ ЗАБРАТЬ", callback_data="admin_take"))
    markup.row(types.InlineKeyboardButton("⟡ ПРОМОКОД", callback_data="admin_create_promo"), types.InlineKeyboardButton("⟠ СТАТИСТИКА", callback_data="admin_stats"), types.InlineKeyboardButton("¤ ПРАЙС", callback_data="admin_prices"))
    markup.row(types.InlineKeyboardButton("⦸ БАН", callback_data="admin_ban"), types.InlineKeyboardButton("≡ ПОЛЬЗОВАТЕЛИ", callback_data="admin_users"), types.InlineKeyboardButton("◉ ИНФО", callback_data="admin_user_info"))
    markup.row(types.InlineKeyboardButton("← НАЗАД", callback_data="back_main"))
    return markup

def get_probitie_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    for text, cb in [
        ("⌁ НОМЕР", "phone"), ("⌁ ПОЧТА", "email"), ("⌁ НИК", "nick"),
        ("⌁ ТГ АЙДИ", "tg"), ("⌁ ВК АЙДИ", "vk"), ("⌁ АЙПИ", "ip"),
        ("⌁ МАК", "mac"), ("← НАЗАД", "back_main")
    ]:
        markup.row(types.InlineKeyboardButton(text, callback_data=cb))
    return markup

def get_search_bases_menu():
    markup = types.InlineKeyboardMarkup(row_width=2)
    for text, cb in [
        ("⌁ ФИО", "fio"), ("⌁ ИНН", "inn"), ("⌁ СНИЛС", "snils"),
        ("⌁ ЕГРЮЛ", "egrul"), ("⌁ ПАСПОРТ", "passport"), ("⌁ АВТО", "car"),
        ("⌁ АДРЕС", "address"), ("⌁ ПАРОЛЬ", "password"), ("← НАЗАД", "back_main")
    ]:
        markup.row(types.InlineKeyboardButton(text, callback_data=cb))
    return markup

def send_banner_with_menu(chat_id, status=None, clear_ai=False):
    if clear_ai:
        ai_sessions.discard(chat_id)
        ai_histories.pop(chat_id, None)
    if status:
        bot.send_message(chat_id, status, parse_mode="HTML")
    if chat_id in last_menu_msg:
        try:
            bot.delete_message(chat_id, last_menu_msg[chat_id])
        except:
            pass
        del last_menu_msg[chat_id]
    m = bot.send_message(chat_id, "⟡ INFO CLEARANCE ⟡\n⌕ СТРУКТУРИРОВАННЫЙ OSINT", reply_markup=get_main_menu(chat_id))
    last_menu_msg[chat_id] = m.message_id

def send_admin_panel(chat_id):
    m = bot.send_message(chat_id, "≡ АДМИН-ПАНЕЛЬ\n⌕ ВЫБЕРИТЕ ДЕЙСТВИЕ:", parse_mode="HTML", reply_markup=get_admin_menu())
    last_menu_msg[chat_id] = m.message_id

def _clear_pending_prompt(chat_id):
    if chat_id in pending_prompt_msg:
        try:
            bot.delete_message(chat_id, pending_prompt_msg[chat_id])
        except:
            pass
        del pending_prompt_msg[chat_id]

def _send_report(message, title_str, report_type, filename_prefix, sections, original_query=None):
    if not sections:
        bot.send_message(message.chat.id, "⟡ INFO CLEARANCE ⟡\n\n⌕ ДАННЫЕ НЕ НАЙДЕНЫ")
        send_banner_with_menu(message.chat.id)
        return
    
    all_data_str = ""
    for _, data in sections:
        all_data_str += str(data) + " "
    
    structured_data = extract_all_data(all_data_str)
    total_fields = sum(len(v) for v in structured_data.values())
    
    if total_fields == 0:
        bot.send_message(message.chat.id, "⟡ INFO CLEARANCE ⟡\n\n⌕ ДАННЫЕ НЕ НАЙДЕНЫ\n\n⛁ ВОЗМОЖНЫЕ ПРИЧИНЫ:\n• НЕВЕРНЫЙ ФОРМАТ\n• ОШИБКА API\n• ДАННЫЕ ОТСУТСТВУЮТ\n\n¤ ПОКУПКА — @thremorr")
        send_banner_with_menu(message.chat.id)
        return
    
    counts = calculate_counts(all_data_str, structured_data)
    
    telegram_text = format_telegram_response(structured_data, counts)
    bot.send_message(message.chat.id, telegram_text, parse_mode="HTML")
    
    html = create_html_report(title_str, sections, report_type)
    fname = f"report_{hashlib.md5(title_str.encode()).hexdigest()[:16]}.html"
    with open(fname, 'w', encoding='utf-8') as f:
        f.write(html)
    with open(fname, 'rb') as f:
        bot.send_document(message.chat.id, f, caption="⟡ INFO CLEARANCE — ОТЧЁТ")
    os.remove(fname)
    
    send_banner_with_menu(message.chat.id, f"✅ ГОТОВО. ОСТАЛОСЬ ЗАПРОСОВ: {get_user_requests_left(message.from_user.id)}")

def _check_limit(message):
    uid = message.from_user.id
    can, reason = can_make_request(uid)
    if not can:
        bot.send_message(message.chat.id, f"❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС: {reason}")
        return False
    return True

def _run_thread(fn, *args):
    threading.Thread(target=fn, args=args, daemon=True).start()

# ============= ОБРАБОТЧИКИ =============
def process_phone(m):
    phone = clean_phone(m.text)
    if len(phone) < 10:
        return bot.send_message(m.chat.id, "❌ НЕВЕРНЫЙ ФОРМАТ НОМЕРА")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "phone", phone):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК: +{phone}...")
    _run_thread(lambda: _send_report(m, f"Phone: +{phone}", "phone", "phone", run_async(search_phone(phone)), phone))

def process_email(m):
    email = clean_email(m.text)
    if not email:
        return bot.send_message(m.chat.id, "❌ НЕВЕРНЫЙ EMAIL")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "email", email):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК: {email}...")
    _run_thread(lambda: _send_report(m, f"Email: {email}", "email", "email", run_async(search_email(email)), email))

def process_nick(m):
    nick = m.text.strip()
    if not nick:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ НИКНЕЙМ")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "nick", nick):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК НИКНЕЙМА: {nick}...")
    _run_thread(lambda: _send_report(m, f"Nick: {nick}", "nick", "nick", run_async(search_nick(nick)), nick))

def process_ip(m):
    ip = clean_ip(m.text.strip())
    if not ip:
        return bot.send_message(m.chat.id, "❌ НЕВЕРНЫЙ IP")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "ip", ip):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК IP: {ip}...")
    _run_thread(lambda: _send_report(m, f"IP: {ip}", "ip", "ip", run_async(search_ip(ip)), ip))

def process_vk(m):
    vk = m.text.strip()
    if not vk:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ VK ID")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "vk", vk):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК VK: {vk}...")
    _run_thread(lambda: _send_report(m, f"VK: {vk}", "vk", "vk", run_async(search_vk(vk)), vk))

def process_tg(m):
    tg = m.text.strip()
    if not tg:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ TG ID")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "tg", tg):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК TG: {tg}...")
    _run_thread(lambda: _send_report(m, f"TG: {tg}", "tg", "tg", run_async(search_tg(tg)), tg))

def process_mac(m):
    mac = m.text.strip()
    if not mac:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ MAC")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "mac", mac):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК MAC: {mac}...")
    try:
        r = requests.get(f'https://www.macvendorlookup.com/api/v2/{mac}', timeout=10)
        s = r.json()[0]
        res = f"ПРОИЗВОДИТЕЛЬ: {s.get('company','N/A')}\nСТРАНА: {s.get('country','N/A')}"
    except:
        res = "ДАННЫЕ НЕ НАЙДЕНЫ"
    _send_report(m, f"MAC: {mac}", "mac", "mac", [("[MACVENDORLOOKUP]", res)], mac)

def process_egrul(m):
    inn = m.text.strip()
    if not inn:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ ИНН")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "egrul", inn):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК ЕГРЮЛ: {inn}...")
    _run_thread(lambda: _send_report(m, f"EGRUL: {inn}", "egrul", "egrul", run_async(search_egrul(inn)), inn))

def process_fio(m):
    fio = m.text.strip()
    if not fio:
        return bot.send_message(m.chat.id, "❌ ПУСТОЕ ФИО")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "fio", fio):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК ФИО: {fio}...")
    _run_thread(lambda: _send_report(m, f"FIO: {fio}", "fio", "fio", run_async(search_fio(fio)), fio))

def process_car(m):
    car = m.text.strip()
    if not car:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ АВТОНОМЕР/VIN")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "car", car):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК АВТО: {car}...")
    _run_thread(lambda: _send_report(m, f"CAR: {car}", "car", "car", run_async(search_car(car)), car))

def process_snils(m):
    snils = m.text.strip()
    if not snils:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ СНИЛС")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "snils", snils):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК СНИЛС: {snils}...")
    _run_thread(lambda: _send_report(m, f"SNILS: {snils}", "snils", "snils", run_async(search_snils(snils)), snils))

def process_address(m):
    address = m.text.strip()
    if not address:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ АДРЕС")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "address", address):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК АДРЕСА: {address}...")
    _run_thread(lambda: _send_report(m, f"ADDRESS: {address}", "address", "address", run_async(search_address(address)), address))

def process_passport(m):
    passport = m.text.strip()
    if not passport:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ ПАСПОРТ")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "passport", passport):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК ПАСПОРТА: {passport}...")
    _run_thread(lambda: _send_report(m, f"PASSPORT: {passport}", "passport", "passport", run_async(search_passport(passport)), passport))

def process_inn(m):
    inn = m.text.strip()
    if not inn:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ ИНН")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "inn", inn):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК ИНН: {inn}...")
    _run_thread(lambda: _send_report(m, f"INN: {inn}", "inn", "inn", run_async(search_inn(inn)), inn))

def process_password(m):
    password = m.text.strip()
    if not password:
        return bot.send_message(m.chat.id, "❌ ПУСТОЙ ПАРОЛЬ")
    if not _check_limit(m): return
    if not use_request(m.from_user.id, "password", password):
        bot.send_message(m.chat.id, "❌ НЕВОЗМОЖНО СДЕЛАТЬ ЗАПРОС")
        return
    bot.send_message(m.chat.id, f"⌕ ПОИСК ПАРОЛЯ: {password}...")
    _run_thread(lambda: _send_report(m, f"PASSWORD: {password}", "password", "password", run_async(search_password(password)), password))

# ============= АДМИН-ФУНКЦИИ =============
def process_give_requests(message):
    try:
        parts = message.text.strip().split()
        target_id = int(parts[0])
        amount = parts[1]
        if amount == "unlimited":
            add_requests(target_id, "unlimited")
            bot.send_message(message.chat.id, f"✅ ПОЛЬЗОВАТЕЛЮ {target_id} ВЫДАНЫ БЕСКОНЕЧНЫЕ ЗАПРОСЫ")
        else:
            amount_int = int(amount)
            add_requests(target_id, amount_int)
            bot.send_message(message.chat.id, f"✅ ПОЛЬЗОВАТЕЛЮ {target_id} ВЫДАНО {amount_int} ДОПОЛНИТЕЛЬНЫХ ЗАПРОСОВ")
    except:
        bot.send_message(message.chat.id, "❌ ОШИБКА. ИСПОЛЬЗУЙТЕ: ID КОЛИЧЕСТВО")

def process_take_requests(message):
    try:
        parts = message.text.strip().split()
        target_id = int(parts[0])
        amount = parts[1]
        if amount == "all":
            remove_requests(target_id, "all")
            bot.send_message(message.chat.id, f"✅ У ПОЛЬЗОВАТЕЛЯ {target_id} ЗАБРАНЫ ВСЕ ДОПОЛНИТЕЛЬНЫЕ ЗАПРОСЫ")
        else:
            amount_int = int(amount)
            remove_requests(target_id, amount_int)
            bot.send_message(message.chat.id, f"✅ У ПОЛЬЗОВАТЕЛЯ {target_id} ЗАБРАНО {amount_int} ДОПОЛНИТЕЛЬНЫХ ЗАПРОСОВ")
    except:
        bot.send_message(message.chat.id, "❌ ОШИБКА. ИСПОЛЬЗУЙТЕ: ID КОЛИЧЕСТВО")

def process_create_promo(message):
    try:
        parts = message.text.strip().split()
        code = parts[0].upper()
        amount = parts[1]
        max_uses = int(parts[2]) if len(parts) > 2 else 1
        requests_amount = "unlimited" if amount == "unlimited" else int(amount)
        if create_promocode(code, requests_amount, max_uses, message.from_user.id):
            bot.send_message(message.chat.id, f"✅ ПРОМОКОД СОЗДАН:\nКОД: <code>{code}</code>\nЗАПРОСОВ: {requests_amount}\nАКТИВАЦИЙ: {max_uses}", parse_mode="HTML")
        else:
            bot.send_message(message.chat.id, "❌ ПРОМОКОД УЖЕ СУЩЕСТВУЕТ")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ ОШИБКА. ИСПОЛЬЗУЙТЕ: КОД ЗАПРОСЫ АКТИВАЦИИ\nПример: <code>PROMO2024 10 5</code>", parse_mode="HTML")

def process_activate_promo(message, user_id):
    code = message.text.strip().upper()
    success, msg = use_promocode(user_id, code)
    bot.send_message(message.chat.id, f"{'✅' if success else '❌'} {msg}")
    send_banner_with_menu(message.chat.id)

def process_ban_user(message):
    try:
        target_id = int(message.text.strip())
        if target_id in banned_users:
            banned_users.remove(target_id)
            bot.send_message(message.chat.id, f"✅ ПОЛЬЗОВАТЕЛЬ {target_id} РАЗБАНЕН")
        else:
            banned_users.add(target_id)
            bot.send_message(message.chat.id, f"✅ ПОЛЬЗОВАТЕЛЬ {target_id} ЗАБАНЕН")
        save_user_data()
    except:
        bot.send_message(message.chat.id, "❌ ОШИБКА. ВВЕДИТЕ ID")

def process_user_info(message):
    try:
        target_id = int(message.text.strip())
        stats = get_user_stats()
        if target_id in stats:
            s = stats[target_id]
            text = f"👤 <b>ПОЛЬЗОВАТЕЛЬ {target_id}</b>\n\n📊 ЕЖЕДНЕВНЫХ: {s['daily_used']}/4\n🎁 ДОПОЛНИТЕЛЬНЫХ: {s['extra_total']}\n📈 ВСЕГО ЗАПРОСОВ: {s['total_queries']}\n👑 АДМИН: {'ДА' if s['is_admin'] else 'НЕТ'}"
            bot.send_message(message.chat.id, text, parse_mode="HTML")
        else:
            bot.send_message(message.chat.id, f"❌ ПОЛЬЗОВАТЕЛЬ {target_id} НЕ НАЙДЕН")
    except:
        bot.send_message(message.chat.id, "❌ ОШИБКА. ВВЕДИТЕ ID")

def show_profile(chat_id, user_id, message_id=None):
    left = get_user_requests_left(user_id)
    can, status = can_make_request(user_id)
    total_queries = len(user_request_history.get(user_id, []))
    
    status_icon = "≡" if is_admin(user_id) else "◎"
    
    text = f"⟡ ПРОФИЛЬ {user_id}\n\n{status_icon} СТАТУС: {status.upper()}\n ⌁ ОСТАЛОСЬ: {left}\n▣ ВСЕГО: {total_queries}\n\n¤ ПОКУПКА — @thremorr"
    
    if message_id:
        try:
            bot.edit_message_text(text, chat_id, message_id, reply_markup=get_main_menu(user_id), parse_mode="HTML")
        except:
            bot.send_message(chat_id, text, reply_markup=get_main_menu(user_id), parse_mode="HTML")
    else:
        bot.send_message(chat_id, text, reply_markup=get_main_menu(user_id), parse_mode="HTML")

def show_prices(chat_id, message_id=None):
    text = "¤ ПРАЙС ЗАПРОСОВ ¤\n\n20 ЗАПРОСОВ  → 15 ★\n50 ЗАПРОСОВ → 30 ★\n65 ЗАПРОСОВ → 40 ★\n80 ЗАПРОСОВ → 50 ★\n120 ЗАПРОСОВ → 85 ★\n250 ЗАПРОСОВ → 150 ★\n∞ ЗАПРОСОВ  → 350 ★\n\n¤ ПОКУПКА — @thremorr"
    
    if message_id:
        try:
            bot.edit_message_text(text, chat_id, message_id, reply_markup=get_main_menu(chat_id), parse_mode="HTML")
        except:
            bot.send_message(chat_id, text, reply_markup=get_main_menu(chat_id), parse_mode="HTML")
    else:
        bot.send_message(chat_id, text, reply_markup=get_main_menu(chat_id), parse_mode="HTML")

def show_promo_prompt(chat_id, user_id):
    msg = bot.send_message(chat_id, "⟡ ВВЕДИТЕ ПРОМОКОД:", parse_mode="HTML")
    pending_prompt_msg[chat_id] = msg.message_id
    bot.register_next_step_handler(msg, lambda m: process_activate_promo(m, user_id))

def show_ai_activated(chat_id, message_id=None):
    ai_sessions.add(chat_id)
    if message_id:
        try:
            bot.delete_message(chat_id, message_id)
        except:
            pass
    
    ai_names = {
        "openai": f"GPT-4o",
        "anthropic": "Claude",
        "gemini": "Gemini",
        "ollama": OLLAMA_MODEL.upper(),
        "custom": "CUSTOM AI"
    }
    ai_name = ai_names.get(AI_PROVIDER, "AI")
    
    bot.send_message(
        chat_id, 
        f"⌬ AI ASSISTANT АКТИВИРОВАН\n🤖 МОДЕЛЬ: {ai_name}\n💬 ВОПРОСЫ СЮДА. /exit ДЛЯ ВЫХОДА", 
        parse_mode="HTML"
    )

def process_ai(m):
    uid = m.from_user.id
    if uid not in ai_sessions: return
    text = m.text.strip()
    if text.lower() == '/exit':
        ai_sessions.discard(uid)
        ai_histories.pop(uid, None)
        return send_banner_with_menu(m.chat.id, "⌬ СЕССИЯ ЗАВЕРШЕНА")
    try:
        bot.delete_message(m.chat.id, m.message_id)
    except:
        pass
    wait = bot.send_message(m.chat.id, "💭 ...")
    
    def _do():
        try:
            history = ai_histories.get(uid, [])
            import asyncio
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            reply = loop.run_until_complete(ask_ai(text, history))
            loop.close()
            history.append({"role": "user", "content": text})
            history.append({"role": "assistant", "content": reply})
            ai_histories[uid] = history[-20:]
        except Exception as e:
            reply = f"❌ ОШИБКА: {e}"
        try:
            bot.delete_message(m.chat.id, wait.message_id)
        except:
            pass
        for chunk in [reply[i:i+4000] for i in range(0, len(reply), 4000)]:
            bot.send_message(m.chat.id, chunk, parse_mode="HTML")
        if uid in ai_sessions:
            bot.register_next_step_handler(m, process_ai)
    
    threading.Thread(target=_do, daemon=True).start()

# ============= КОМАНДЫ =============
@bot.message_handler(commands=['start'])
@require_subscription
def start(m):
    uid = m.from_user.id
    captcha = get_random_captcha()
    user_captcha[uid] = captcha["a"]
    bot.send_message(m.chat.id, "⟡ INFO CLEARANCE ⟡\n\n⌕ ДЛЯ ДОСТУПА РЕШИТЕ:\n<b>" + captcha['q'] + "</b>", parse_mode="HTML")

@bot.message_handler(commands=['admin', 'ppnl'])
@require_subscription
def admin_panel(m):
    uid = m.from_user.id
    if is_admin(uid):
        send_admin_panel(m.chat.id)
    else:
        bot.send_message(m.chat.id, "⛔ НЕТ ДОСТУПА")

@bot.message_handler(func=lambda m: m.from_user.id in user_captcha)
def captcha_check(m):
    uid = m.from_user.id
    if uid not in user_captcha: return
    if m.text.strip() == user_captcha[uid]:
        del user_captcha[uid]
        send_banner_with_menu(m.chat.id, "⟡ ДОСТУП ПОЛУЧЕН")
    else:
        captcha = get_random_captcha()
        user_captcha[uid] = captcha["a"]
        bot.send_message(m.chat.id, "❌ НЕВЕРНО! ПОПРОБУЙТЕ:\n<b>" + captcha['q'] + "</b>", parse_mode="HTML")

@bot.message_handler(commands=['exit'])
def exit_cmd(m):
    uid = m.from_user.id
    if uid in ai_sessions:
        ai_sessions.discard(uid)
        ai_histories.pop(uid, None)
        send_banner_with_menu(m.chat.id, "⌬ AI СЕССИЯ ЗАВЕРШЕНА")
    else:
        bot.send_message(m.chat.id, "⌕ НЕТ АКТИВНОЙ AI СЕССИИ")

# ============= CALLBACK =============
@bot.callback_query_handler(func=lambda c: True)
def callback(c):
    uid = c.from_user.id
    if uid in banned_users:
        return bot.answer_callback_query(c.id, "⛔ ВЫ ЗАБАНЕНЫ")
    if uid in user_captcha:
        return bot.answer_callback_query(c.id, "🔒 СНАЧАЛА ПРОЙДИТЕ КАПЧУ")
    
    data = c.data
    chat_id = c.message.chat.id
    msg_id = c.message.message_id
    
    if data == "check_member":
        if is_member(uid):
            bot.answer_callback_query(c.id, "✅ Добро пожаловать! Используйте /start")
            bot.delete_message(chat_id, msg_id)
            send_banner_with_menu(chat_id, "⟡ ДОСТУП ПОЛУЧЕН")
        else:
            bot.answer_callback_query(c.id, "❌ Вы ещё не вступили в канал. Нажмите «ВСТУПИТЬ В КАНАЛ» и подайте заявку", show_alert=True)
        return
    
    if data == "back_main":
        try:
            bot.delete_message(chat_id, msg_id)
        except:
            pass
        send_banner_with_menu(chat_id)
    
    elif data == "admin_panel" and is_admin(uid):
        try:
            bot.delete_message(chat_id, msg_id)
        except:
            pass
        send_admin_panel(chat_id)
    
    elif data == "probitie":
        try:
            bot.delete_message(chat_id, msg_id)
        except:
            pass
        m = bot.send_message(chat_id, "⌕ ПРОБИВ\n⌁ ВЫБЕРИТЕ ТИП:", reply_markup=get_probitie_menu())
        last_menu_msg[chat_id] = m.message_id
    
    elif data == "search_bases":
        try:
            bot.delete_message(chat_id, msg_id)
        except:
            pass
        m = bot.send_message(chat_id, "⌕ ПОИСК ПО БАЗАМ\n⌁ ВЫБЕРИТЕ ТИП:", reply_markup=get_search_bases_menu())
        last_menu_msg[chat_id] = m.message_id
    
    elif data == "profile":
        show_profile(chat_id, uid, msg_id)
    
    elif data == "ai_assistant":
        show_ai_activated(uid, msg_id)
    
    elif data == "prices":
        show_prices(chat_id, msg_id)
    
    elif data == "activate_promo":
        show_promo_prompt(chat_id, uid)
    
    elif data == "admin_give" and is_admin(uid):
        msg = bot.send_message(chat_id, "✚ ВЫДАТЬ ЗАПРОСЫ\n⌁ ВВЕДИТЕ: ID КОЛИЧЕСТВО\nПРИМЕР: <code>123456789 10</code>", parse_mode="HTML")
        pending_prompt_msg[chat_id] = msg.message_id
        bot.register_next_step_handler(msg, process_give_requests)
    
    elif data == "admin_take" and is_admin(uid):
        msg = bot.send_message(chat_id, "⨯ ЗАБРАТЬ ЗАПРОСЫ\n⌁ ВВЕДИТЕ: ID КОЛИЧЕСТВО\nПРИМЕР: <code>123456789 10</code>", parse_mode="HTML")
        pending_prompt_msg[chat_id] = msg.message_id
        bot.register_next_step_handler(msg, process_take_requests)
    
    elif data == "admin_create_promo" and is_admin(uid):
        msg = bot.send_message(chat_id, "⟡ СОЗДАТЬ ПРОМОКОД\n⌁ ВВЕДИТЕ: КОД ЗАПРОСЫ АКТИВАЦИИ\nПРИМЕР: <code>PROMO2024 10 5</code>", parse_mode="HTML")
        pending_prompt_msg[chat_id] = msg.message_id
        bot.register_next_step_handler(msg, process_create_promo)
    
    elif data == "admin_stats" and is_admin(uid):
        stats = get_user_stats()
        total_users = len(stats)
        total_queries = sum(s['total_queries'] for s in stats.values())
        active_today = sum(1 for s in stats.values() if s['daily_used'] > 0)
        
        text = "⟠ СТАТИСТИКА ⟠\n\n"
        text += f"◉ ПОЛЬЗОВАТЕЛЕЙ: {total_users}\n"
        text += f"⇧ ЗАПРОСОВ: {total_queries}\n"
        text += f"★ АКТИВНЫХ СЕГОДНЯ: {active_today}\n"
        
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=get_admin_menu(), parse_mode="HTML")
        except:
            bot.send_message(chat_id, text, reply_markup=get_admin_menu(), parse_mode="HTML")
    
    elif data == "admin_prices" and is_admin(uid):
        text = "¤ ПРАЙС ЗАПРОСОВ ¤\n\n20 → 15★\n50 → 30★\n65 → 40★\n80 → 50★\n120 → 85★\n250 → 150★\n∞ → 350★"
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=get_admin_menu(), parse_mode="HTML")
        except:
            bot.send_message(chat_id, text, reply_markup=get_admin_menu(), parse_mode="HTML")
    
    elif data == "admin_ban" and is_admin(uid):
        msg = bot.send_message(chat_id, "⦸ БАН/РАЗБАН\n⌁ ВВЕДИТЕ ID:", parse_mode="HTML")
        pending_prompt_msg[chat_id] = msg.message_id
        bot.register_next_step_handler(msg, process_ban_user)
    
    elif data == "admin_users" and is_admin(uid):
        stats = get_user_stats()
        
        if not stats:
            try:
                bot.edit_message_text("≡ СПИСОК ПОЛЬЗОВАТЕЛЕЙ\n\n❌ НЕТ ПОЛЬЗОВАТЕЛЕЙ", chat_id, msg_id, reply_markup=get_admin_menu(), parse_mode="HTML")
            except:
                bot.send_message(chat_id, "≡ СПИСОК ПОЛЬЗОВАТЕЛЕЙ\n\n❌ НЕТ ПОЛЬЗОВАТЕЛЕЙ", reply_markup=get_admin_menu(), parse_mode="HTML")
            return
        
        sorted_users = sorted(stats.items(), key=lambda x: x[1]['total_queries'], reverse=True)
        text = "≡ СПИСОК ПОЛЬЗОВАТЕЛЕЙ\n\n"
        
        for uid_user, s in sorted_users[:50]:
            admin_mark = " 👑" if s['is_owner'] else " ⭐" if s['is_admin'] else ""
            text += f"<code>{uid_user}</code> — {s['total_queries']} запросов{admin_mark}\n"
        
        if len(sorted_users) > 50:
            text += f"\n... и ещё {len(sorted_users)-50} пользователей"
        
        markup = get_admin_menu()
        markup.row(types.InlineKeyboardButton("📋 ЭКСПОРТ ВСЕХ", callback_data="export_users"))
        
        try:
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=markup, parse_mode="HTML")
        except:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode="HTML")
    
    elif data == "export_users" and is_admin(uid):
        stats = get_user_stats()
        
        if not stats:
            bot.answer_callback_query(c.id, "❌ НЕТ ПОЛЬЗОВАТЕЛЕЙ")
            return
        
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["ID", "Всего запросов", "Использовано сегодня", "Дополнительные запросы", "Админ", "Владелец"])
        
        for uid_user, s in sorted(stats.items(), key=lambda x: x[1]['total_queries'], reverse=True):
            writer.writerow([
                uid_user,
                s['total_queries'],
                s['daily_used'],
                s['extra_total'],
                "Да" if s['is_admin'] else "Нет",
                "Да" if s['is_owner'] else "Нет"
            ])
        
        output.seek(0)
        
        bot.send_document(
            chat_id,
            ("users.csv", output.getvalue().encode('utf-8')),
            caption=f"📊 ЭКСПОРТ ПОЛЬЗОВАТЕЛЕЙ\nВсего: {len(stats)} пользователей",
            reply_markup=get_admin_menu()
        )
        bot.answer_callback_query(c.id, "✅ Файл отправлен")
    
    elif data == "admin_user_info" and is_admin(uid):
        msg = bot.send_message(chat_id, "◉ ИНФО ПОЛЬЗОВАТЕЛЯ\n⌁ ВВЕДИТЕ ID:", parse_mode="HTML")
        pending_prompt_msg[chat_id] = msg.message_id
        bot.register_next_step_handler(msg, process_user_info)
    
    elif data in ["email","nick","phone","ip","vk","tg","mac","inn","egrul","fio","car","snils","address","passport","password"]:
        prompts = {
            "email":"✉ EMAIL:", "nick":"⌁ НИКНЕЙМ:", "phone":"⌁ НОМЕР:",
            "ip":"⌁ IP:", "vk":"⌁ VK ID:", "tg":"⌁ TG ID:", "mac":"⌁ MAC:",
            "inn":"⌁ ИНН:", "egrul":"⌁ ИНН ДЛЯ ЕГРЮЛ:", "fio":"⌁ ФИО:",
            "car":"⌁ АВТО:", "snils":"⌁ СНИЛС:", "address":"⌁ АДРЕС:",
            "passport":"⌁ ПАСПОРТ:", "password":"⌁ ПАРОЛЬ:"
        }
        handlers = {
            "email":process_email, "nick":process_nick, "phone":process_phone,
            "ip":process_ip, "vk":process_vk, "tg":process_tg, "mac":process_mac,
            "inn":process_inn, "egrul":process_egrul, "fio":process_fio,
            "car":process_car, "snils":process_snils, "address":process_address,
            "passport":process_passport, "password":process_password
        }
        msg = bot.send_message(chat_id, prompts[data])
        pending_prompt_msg[chat_id] = msg.message_id
        bot.register_next_step_handler(msg, handlers[data])
    
    bot.answer_callback_query(c.id)

# ============= ЗАПУСК =============
if __name__ == "__main__":
    print("🚀 INFO CLEARANCE БОТ ЗАПУЩЕН")
    print("👑 АДМИНЫ:", ADMIN_IDS)
    print("⭐ ВЛАДЕЛЕЦ:", OWNER_ID)
    print("✅ ИСПОЛЬЗУЮТСЯ ПРАВИЛЬНЫЕ ПРЕФИКСЫ DEPSEARCH API")
    print("✅ ПОДКЛЮЧЕНО CRYVEN.INFO API")
    print(f"🤖 AI ПРОВАЙДЕР: {AI_PROVIDER}")
    print(f"📢 ТРЕБУЕТСЯ ПОДПИСКА НА КАНАЛ: {REQUIRED_CHANNEL_LINK}")
    print(f"📢 ID КАНАЛА: {REQUIRED_CHANNEL_ID}")
    if AI_PROVIDER == "ollama":
        print(f"🦙 OLLAMA МОДЕЛЬ: {OLLAMA_MODEL}")
        print("📡 OLLAMA URL:", OLLAMA_URL)
    try:
        bot.remove_webhook()
    except:
        pass
    while True:
        try:
            bot.infinity_polling(timeout=30, allowed_updates=["message", "callback_query"])
            break
        except Exception as e:
            print(f"ОШИБКА: {e}")
            time.sleep(5)