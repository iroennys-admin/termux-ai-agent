#!/usr/bin/env python3
"""
TermuxAI - Agente de IA para Termux
Multi-proveedor: NVIDIA, OpenRouter, Grok (xAI), Mistral
Soporte de proxy para Cuba
Version: 1.0.0
"""

import os
import sys
import json
import time
import readline
import http.client
import urllib.request
import urllib.error
import ssl
from pathlib import Path

# ============================================================
# Configuracion de rutas
# ============================================================
CONFIG_DIR = Path.home() / ".termux-ai"
CONFIG_FILE = CONFIG_DIR / "config.json"
HISTORY_FILE = CONFIG_DIR / "chat_history.json"
SESSIONS_DIR = CONFIG_DIR / "sessions"

# ============================================================
# Codigos ANSI para terminal
# ============================================================
class C:
    """Colores ANSI para la terminal"""
    R = "\033[0m"       # Reset
    B = "\033[1m"       # Bold
    D = "\033[2m"       # Dim
    I = "\033[3m"       # Italic
    RED = "\033[31m"
    GRN = "\033[32m"
    YLW = "\033[33m"
    BLU = "\033[34m"
    MGN = "\033[35m"
    CYN = "\033[36m"
    WHT = "\033[37m"

# ============================================================
# Configuracion de proveedores
# ============================================================
PROVIDERS = {
    "nvidia": {
        "name": "NVIDIA NIM",
        "base_url": "https://integrate.api.nvidia.com/v1",
        "proxy_url": "https://integrate.api.nvidia.com/v1",
        "api_key": "",
        "models": []
    },
    "openrouter": {
        "name": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "proxy_url": "https://openrouter.ai/api/v1",
        "api_key": "",
        "models": []
    },
    "grok": {
        "name": "Grok (xAI)",
        "base_url": "https://api.x.ai/v1",
        "proxy_url": "https://api.x.ai/v1",
        "api_key": "",
        "models": []
    },
    "mistral": {
        "name": "Mistral AI",
        "base_url": "https://api.mistral.ai/v1",
        "proxy_url": "https://api.mistral.ai/v1",
        "api_key": "",
        "models": []
    }
}

# Modelos recomendados (los mejores para codigo/agentes)
RECOMMENDED_MODELS = {
    "nvidia": [
        "meta/llama-3.3-70b-instruct",
        "meta/llama-4-maverick-17b-128e-instruct",
        "qwen/qwen3-coder-480b-a35b-instruct",
        "deepseek-ai/deepseek-v4-pro",
        "deepseek-ai/deepseek-v4-flash",
        "qwen/qwen3.5-397b-a17b",
        "nvidia/nemotron-4-340b-instruct",
        "google/gemma-4-31b-it",
    ],
    "openrouter": [
        "qwen/qwen3.6-plus",
        "deepseek/deepseek-v4-flash:free",
        "deepseek/deepseek-v4-flash",
        "deepseek/deepseek-v4-pro",
        "deepseek/deepseek-chat",
        "qwen/qwen3.6-max-preview",
        "google/gemma-4-31b-it:free",
        "google/gemma-4-26b-a4b-it:free",
    ],
    "grok": [
        "grok-3",
        "grok-3-mini",
        "grok-4.3",
    ],
    "mistral": [
        "codestral-latest",
        "devstral-latest",
        "devstral-medium-latest",
        "mistral-large-latest",
        "mistral-medium-latest",
        "mistral-small-latest",
        "magistral-medium-latest",
    ]
}

# ============================================================
# Funciones HTTP (sin dependencias externas)
# ============================================================
def api_request(url, headers=None, data=None, method=None, timeout=60):
    """Realiza una peticion HTTP y devuelve (json_data, status_code)"""
    ctx = ssl.create_default_context()
    
    if data is not None:
        data = json.dumps(data).encode("utf-8")
    
    # Si hay data, usar POST por defecto; si no, GET
    if method is None:
        method = "POST" if data is not None else "GET"
    
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    
    if data is not None and "Content-Type" not in req.headers:
        req.add_header("Content-Type", "application/json")
    
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
            body = resp.read().decode("utf-8")
            return json.loads(body), resp.status
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        try:
            return json.loads(body), e.code
        except:
            return {"error": body}, e.code
    except Exception as e:
        return {"error": str(e)}, 0


def stream_request(url, headers, payload, on_chunk=None, timeout=120):
    """Realiza una peticion streaming SSE y llama on_chunk por cada token"""
    ctx = ssl.create_default_context()
    req_data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=req_data, headers=headers, method="POST")
    
    full_content = []
    
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout) as resp:
            buffer = ""
            while True:
                chunk = resp.read(1024)
                if not chunk:
                    break
                buffer += chunk.decode("utf-8", errors="replace")
                
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    
                    if not line or not line.startswith("data: "):
                        continue
                    
                    data_str = line[6:]
                    if data_str == "[DONE]":
                        return "".join(full_content)
                    
                    try:
                        data = json.loads(data_str)
                        delta = data.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            full_content.append(content)
                            if on_chunk:
                                on_chunk(content)
                    except json.JSONDecodeError:
                        continue
    
    except Exception as e:
        # Fallback: intentar sin streaming
        payload["stream"] = False
        result, status = api_request(url, headers=headers, data=payload, timeout=timeout)
        if status == 200 and "choices" in result:
            content = result["choices"][0]["message"]["content"]
            if on_chunk:
                on_chunk(content)
            return content
        else:
            return None
    
    return "".join(full_content)


# ============================================================
# Clase principal del agente
# ============================================================
class TermuxAI:
    def __init__(self):
        self.config = self.load_config()
        self.provider = self.config.get("current_provider", "openrouter")
        self.model = self.config.get("current_model", "")
        self.system_prompt = self.config.get("system_prompt", self._default_system_prompt())
        self.messages = []
        self.streaming = self.config.get("streaming", True)
        self.use_proxy = self.config.get("use_proxy", True)
        self.temperature = self.config.get("temperature", 0.7)
        self.max_tokens = self.config.get("max_tokens", 4096)
        self.session_name = None
        self._ensure_dirs()
        self._setup_api_keys()
        self._load_custom_urls()
    
    def _ensure_dirs(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    
    def _setup_api_keys(self):
        keys = self.config.get("api_keys", {})
        for provider in PROVIDERS:
            if provider in keys and keys[provider]:
                PROVIDERS[provider]["api_key"] = keys[provider]
    
    def _load_custom_urls(self):
        custom_urls = self.config.get("custom_base_urls", {})
        for provider, url in custom_urls.items():
            if provider in PROVIDERS:
                PROVIDERS[provider]["proxy_url"] = url
    
    @staticmethod
    def _default_system_prompt():
        return """Eres TermuxAI, un asistente de IA avanzado para programacion y tareas generales.
Eres experto en:
- Escribir, depurar y explicar codigo en cualquier lenguaje de programacion
- Administracion de sistemas Linux/Termux/Android
- Analisis de datos y procesamiento de texto
- Resolucion de problemas tecnicos complejos
- Diseño de software y arquitectura

Siempre responde en el idioma del usuario. Se conciso pero completo.
Cuando escribas codigo, siempre incluye comentarios explicativos.
Formatea el codigo con bloques markdown apropiados.
Si el usuario pide ayuda con Termux, da instrucciones especificas para ese entorno."""

    def load_config(self):
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r") as f:
                    return json.load(f)
            except:
                pass
        return {}
    
    def save_config(self):
        self.config["current_provider"] = self.provider
        self.config["current_model"] = self.model
        self.config["system_prompt"] = self.system_prompt
        self.config["streaming"] = self.streaming
        self.config["use_proxy"] = self.use_proxy
        self.config["temperature"] = self.temperature
        self.config["max_tokens"] = self.max_tokens
        with open(CONFIG_FILE, "w") as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)
    
    def get_base_url(self, provider=None):
        provider = provider or self.provider
        if self.use_proxy and "proxy_url" in PROVIDERS.get(provider, {}):
            return PROVIDERS[provider]["proxy_url"]
        return PROVIDERS.get(provider, {}).get("base_url", "")
    
    def get_api_key(self, provider=None):
        provider = provider or self.provider
        return PROVIDERS.get(provider, {}).get("api_key", "")
    
    # ========================================================
    # Gestion de modelos
    # ========================================================
    def fetch_models(self, provider=None):
        provider = provider or self.provider
        base_url = self.get_base_url(provider)
        api_key = self.get_api_key(provider)
        
        if not api_key:
            return RECOMMENDED_MODELS.get(provider, [])
        
        url = f"{base_url}/models"
        headers = {"Authorization": f"Bearer {api_key}"}
        
        if provider == "openrouter":
            headers["HTTP-Referer"] = "https://termux-ai.agent"
            headers["X-Title"] = "TermuxAI"
        
        data, status = api_request(url, headers=headers, timeout=30)
        
        if status == 200 and "data" in data:
            models = sorted([m["id"] for m in data["data"]])
            PROVIDERS[provider]["models"] = models
            self.config.setdefault("cached_models", {})[provider] = models
            self.save_config()
            return models
        else:
            cached = self.config.get("cached_models", {}).get(provider, [])
            if cached:
                PROVIDERS[provider]["models"] = cached
                return cached
            return RECOMMENDED_MODELS.get(provider, [])
    
    def set_provider(self, provider):
        if provider not in PROVIDERS:
            print(f"{C.RED}Proveedor no valido. Usa: {', '.join(PROVIDERS.keys())}{C.R}")
            return
        
        if not PROVIDERS[provider]["api_key"]:
            key = input(f"{C.YLW}Introduce tu API key para {PROVIDERS[provider]['name']}: {C.R}").strip()
            if key:
                self.config.setdefault("api_keys", {})[provider] = key
                PROVIDERS[provider]["api_key"] = key
                self.save_config()
            else:
                print(f"{C.RED}Se necesita una API key.{C.R}")
                return
        
        self.provider = provider
        self.model = ""
        self.save_config()
        print(f"{C.GRN}Proveedor: {C.B}{PROVIDERS[provider]['name']}{C.R}")
        
        print(f"{C.CYN}Cargando modelos...{C.R}")
        models = self.fetch_models(provider)
        if models:
            rec = RECOMMENDED_MODELS.get(provider, [])
            self.model = rec[0] if rec and rec[0] in models else models[0]
            self.save_config()
            print(f"{C.GRN}Modelo: {C.B}{self.model}{C.R}")
    
    def set_model(self, model_name=None):
        if model_name:
            self.model = model_name
            self.save_config()
            print(f"{C.GRN}Modelo: {C.B}{self.model}{C.R}")
            return
        
        models = PROVIDERS[self.provider].get("models", [])
        if not models:
            models = self.fetch_models()
        
        if not models:
            print(f"{C.RED}No se pudieron cargar modelos. Usa /fetchmodels{C.R}")
            return
        
        recommended = RECOMMENDED_MODELS.get(self.provider, [])
        
        print(f"\n{C.CYN}{C.B}Modelos - {PROVIDERS[self.provider]['name']} ({len(models)}):{C.R}\n")
        
        if recommended:
            print(f"  {C.YLW}{C.B}★ Recomendados:{C.R}")
            for i, m in enumerate(recommended, 1):
                marker = f" {C.GRN}← actual{C.R}" if m == self.model else ""
                print(f"    {C.WHT}{i}. {m}{marker}{C.R}")
            print()
        
        print(f"  {C.BLU}{C.B}Todos ({len(models)}):{C.R}")
        for i, m in enumerate(models, 1):
            marker = f" {C.GRN}← actual{C.R}" if m == self.model else ""
            print(f"    {C.D}{i}. {m}{marker}{C.R}")
        
        print()
        try:
            choice = input(f"{C.YLW}Numero o nombre (Enter=cancelar): {C.R}").strip()
            if not choice:
                return
            
            if choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(models):
                    self.model = models[idx]
                else:
                    print(f"{C.RED}Fuera de rango{C.R}")
                    return
            else:
                matches = [m for m in models if choice.lower() in m.lower()]
                if len(matches) == 1:
                    self.model = matches[0]
                elif len(matches) > 1:
                    print(f"{C.YLW}Multiples coincidencias:{C.R}")
                    for i, m in enumerate(matches, 1):
                        print(f"  {i}. {m}")
                    sub = input(f"{C.YLW}Selecciona: {C.R}").strip()
                    if sub.isdigit() and 0 < int(sub) <= len(matches):
                        self.model = matches[int(sub)-1]
                    else:
                        return
                else:
                    self.model = choice
            
            self.save_config()
            print(f"{C.GRN}Modelo: {C.B}{self.model}{C.R}")
        except (EOFError, KeyboardInterrupt):
            print()
    
    # ========================================================
    # Chat con la API
    # ========================================================
    def chat(self, user_message):
        if not self.model:
            print(f"{C.RED}Sin modelo. Usa /model para elegir.{C.R}")
            return
        
        api_key = self.get_api_key()
        if not api_key:
            print(f"{C.RED}Sin API key para {PROVIDERS[self.provider]['name']}. Usa /setkey{C.R}")
            return
        
        self.messages.append({"role": "user", "content": user_message})
        
        base_url = self.get_base_url()
        url = f"{base_url}/chat/completions"
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        if self.provider == "openrouter":
            headers["HTTP-Referer"] = "https://termux-ai.agent"
            headers["X-Title"] = "TermuxAI"
        
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": self.system_prompt}] + self.messages,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
        }
        
        if self.streaming:
            response_content = self._stream_chat(url, headers, payload)
        else:
            response_content = self._normal_chat(url, headers, payload)
        
        if response_content:
            self.messages.append({"role": "assistant", "content": response_content})
            if self.session_name:
                self._save_session(self.session_name)
        
        return response_content
    
    def _handle_error(self, status, data, provider):
        """Maneja errores de API con mensajes utiles segun el codigo"""
        error = data.get("error", {})
        if isinstance(error, dict):
            msg = error.get("message", str(data))
            code = error.get("code", status)
        else:
            msg = str(error)
            code = status
        
        # Error 403 - Bloqueo geografico (Cuba)
        if status == 403 or code == 403:
            print(f"{C.RED}Error 403: Acceso bloqueado desde tu ubicacion.{C.R}")
            print(f"{C.YLW}{C.B}Solucion:{C.R}")
            print(f"  1. Usa OpenRouter (funciona desde Cuba):")
            print(f"     {C.GRN}/provider openrouter{C.R}")
            print(f"  2. Configura un proxy:")
            print(f"     {C.GRN}/setbaseurl {provider} https://tu-proxy.workers.dev/v1{C.R}")
            print(f"  3. Activa VPN en tu dispositivo")
            print(f"{C.D}Los modelos de {PROVIDERS[provider]['name']} estan disponibles via OpenRouter{C.R}")
            return None
        
        # Error 401 - API key invalida
        if status == 401 or code == 401:
            print(f"{C.RED}Error 401: API key invalida para {PROVIDERS[provider]['name']}.{C.R}")
            print(f"{C.YLW}Usa /setkey {provider} <nueva-key> para actualizarla{C.R}")
            return None
        
        # Error 429 - Rate limit
        if status == 429 or code == 429:
            print(f"{C.RED}Error 429: Demasiadas peticiones. Espera un momento.{C.R}")
            return None
        
        # Error 502/503 - Servicio no disponible
        if status in (502, 503) or code in (502, 503):
            print(f"{C.RED}Error {status}: Proveedor temporalmente no disponible.{C.R}")
            print(f"{C.YLW}Intenta con otro modelo o proveedor.{C.R}")
            return None
        
        # Error generico
        print(f"{C.RED}Error ({code}): {msg}{C.R}")
        return None
    
    def _normal_chat(self, url, headers, payload):
        """Chat sin streaming"""
        payload_copy = dict(payload)
        payload_copy["stream"] = False
        
        print(f"\r{C.CYN}Pensando...{C.R}", end="", flush=True)
        
        data, status = api_request(url, headers=headers, data=payload_copy, timeout=120)
        
        print("\r" + " " * 25 + "\r", end="", flush=True)
        
        if status == 200 and "choices" in data:
            content = data["choices"][0]["message"]["content"]
            usage = data.get("usage", {})
            self._print_response(content, usage)
            return content
        else:
            result = self._handle_error(status, data, self.provider)
            if self.messages:
                self.messages.pop()
            return result
    
    def _stream_chat(self, url, headers, payload):
        """Chat con streaming SSE"""
        payload_copy = dict(payload)
        payload_copy["stream"] = True
        
        print(f"\n{C.GRN}{C.B}TermuxAI{C.R}: ", end="", flush=True)
        
        def on_chunk(text):
            print(text, end="", flush=True)
        
        content = stream_request(url, headers, payload_copy, on_chunk=on_chunk, timeout=120)
        
        if content is None:
            # El streaming fallo - verificar si es error 403
            print()
            test_payload = dict(payload)
            test_payload["stream"] = False
            test_payload["max_tokens"] = 5
            data, status = api_request(url, headers=headers, data=test_payload, timeout=30)
            if status != 200:
                self._handle_error(status, data, self.provider)
                if self.messages:
                    self.messages.pop()
                return None
            # Si no es 403, intentar modo normal
            print(f"{C.YLW}Fallback a modo normal...{C.R}")
            return self._normal_chat(url, headers, payload)
        
        print()  # Nueva linea
        return content
    
    def _print_response(self, content, usage=None):
        print(f"\n{C.GRN}{C.B}TermuxAI{C.R}: {content}")
        if usage:
            pt = usage.get("prompt_tokens", 0)
            ct = usage.get("completion_tokens", 0)
            tt = usage.get("total_tokens", 0)
            print(f"{C.D}[Tokens: {pt}+{ct}={tt}]{C.R}")
    
    # ========================================================
    # Gestion de sesiones
    # ========================================================
    def _save_session(self, name):
        sf = SESSIONS_DIR / f"{name}.json"
        data = {
            "provider": self.provider,
            "model": self.model,
            "messages": self.messages,
            "timestamp": time.time()
        }
        with open(sf, "w") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    def _load_session(self, name):
        sf = SESSIONS_DIR / f"{name}.json"
        if not sf.exists():
            print(f"{C.RED}Sesion '{name}' no encontrada{C.R}")
            return
        with open(sf, "r") as f:
            data = json.load(f)
        self.provider = data.get("provider", self.provider)
        self.model = data.get("model", self.model)
        self.messages = data.get("messages", [])
        self.session_name = name
        print(f"{C.GRN}Sesion '{name}' cargada ({len(self.messages)} mensajes){C.R}")
    
    def list_sessions(self):
        sessions = list(SESSIONS_DIR.glob("*.json"))
        if not sessions:
            print(f"{C.YLW}No hay sesiones guardadas{C.R}")
            return
        print(f"\n{C.CYN}{C.B}Sesiones:{C.R}")
        for sf in sorted(sessions, key=lambda x: x.stat().st_mtime, reverse=True):
            with open(sf) as f:
                data = json.load(f)
            mc = len(data.get("messages", []))
            ts = time.strftime("%Y-%m-%d %H:%M", time.localtime(data.get("timestamp", 0)))
            cur = " ← actual" if sf.stem == self.session_name else ""
            print(f"  {C.WHT}{sf.stem}: {mc} msgs, {ts}{cur}{C.R}")
    
    # ========================================================
    # Comandos del CLI
    # ========================================================
    def show_status(self):
        pn = PROVIDERS[self.provider]["name"]
        hk = f"{C.GRN}✓{C.R}" if self.get_api_key() else f"{C.RED}✗{C.R}"
        ps = f"{C.GRN}ON{C.R}" if self.use_proxy else f"{C.RED}OFF{C.R}"
        ss = f"{C.GRN}ON{C.R}" if self.streaming else f"{C.YLW}OFF{C.R}"
        
        print(f"\n{C.CYN}{C.B}═══ TermuxAI Status ═══{C.R}")
        print(f"  Proveedor:   {C.B}{pn}{C.R} [{self.provider}]")
        print(f"  Modelo:      {C.B}{self.model or 'No seleccionado'}{C.R}")
        print(f"  API Key:     {hk}")
        print(f"  Proxy:       {ps}")
        print(f"  Streaming:   {ss}")
        print(f"  Temperatura: {self.temperature}")
        print(f"  Max Tokens:  {self.max_tokens}")
        print(f"  Sesion:      {self.session_name or 'Ninguna'}")
        print(f"  Mensajes:    {len(self.messages)}")
        print(f"  Base URL:    {self.get_base_url()}")
        
        print(f"\n  {C.CYN}{C.B}Proveedores:{C.R}")
        for pid, pd in PROVIDERS.items():
            h = f"{C.GRN}✓{C.R}" if pd["api_key"] else f"{C.RED}✗{C.R}"
            cur = f" {C.B}← actual{C.R}" if pid == self.provider else ""
            print(f"    {h} {C.WHT}{pd['name']}{C.D} [{pid}]{cur}{C.R}")
        print()
    
    def show_help(self):
        print(f"""
{C.CYN}{C.B}═══════════════════════════════════════════════════
            TermuxAI - Comandos
═══════════════════════════════════════════════════{C.R}

{C.YLW}{C.B}Chat:{C.R}
  Escribe cualquier texto para chatear con la IA
  Usa %% para modo multi-linea (%% de nuevo para terminar)

{C.YLW}{C.B}Proveedores y Modelos:{C.R}
  {C.GRN}/provider{C.R} [nombre]       Cambiar proveedor
  {C.GRN}/model{C.R} [nombre]          Cambiar/seleccionar modelo
  {C.GRN}/models{C.R}                  Listar modelos del proveedor
  {C.GRN}/fetchmodels{C.R}              Actualizar modelos desde API
  {C.GRN}/providers{C.R}                Listar proveedores

{C.YLW}{C.B}Configuracion:{C.R}
  {C.GRN}/setkey{C.R} <prov> <key>     Configurar API key
  {C.GRN}/setbaseurl{C.R} <prov> <url> Configurar URL base (proxy)
  {C.GRN}/proxy{C.R} [on|off]          Activar/desactivar proxy
  {C.GRN}/stream{C.R} [on|off]         Activar/desactivar streaming
  {C.GRN}/system{C.R} [prompt]         Ver/cambiar system prompt
  {C.GRN}/temp{C.R} [0.0-2.0]         Cambiar temperatura
  {C.GRN}/maxtokens{C.R} [N]           Cambiar max tokens

{C.YLW}{C.B}Sesiones:{C.R}
  {C.GRN}/save{C.R} [nombre]            Guardar sesion
  {C.GRN}/load{C.R} [nombre]            Cargar sesion
  {C.GRN}/sessions{C.R}                 Listar sesiones
  {C.GRN}/clear{C.R}                    Limpiar historial

{C.YLW}{C.B}Utilidades:{C.R}
  {C.GRN}/status{C.R}                   Estado actual
  {C.GRN}/export{C.R} [archivo]         Exportar chat a Markdown
  {C.GRN}/copy{C.R}                     Copiar ultima respuesta
  {C.GRN}/cubafix{C.R}                  Solucionar acceso desde Cuba
  {C.GRN}/lowram{C.R}                   Activar modo bajo RAM
  {C.GRN}/help{C.R}                     Esta ayuda
  {C.GRN}/quit{C.R}                     Salir

{C.D}Ctrl+C para cancelar respuesta{C.R}
""")
    
    def export_chat(self, filename=None):
        if not filename:
            filename = f"chat_{time.strftime('%Y%m%d_%H%M%S')}.md"
        fp = Path(filename)
        if not fp.is_absolute():
            fp = Path.cwd() / fp
        with open(fp, "w") as f:
            f.write(f"# Chat Export - TermuxAI\n")
            f.write(f"**Proveedor:** {PROVIDERS[self.provider]['name']}\n")
            f.write(f"**Modelo:** {self.model}\n")
            f.write(f"**Fecha:** {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n---\n\n")
            for msg in self.messages:
                role = msg["role"]
                content = msg["content"]
                if role == "user":
                    f.write(f"## Usuario\n\n{content}\n\n")
                elif role == "assistant":
                    f.write(f"## TermuxAI\n\n{content}\n\n")
        print(f"{C.GRN}Exportado: {fp}{C.R}")
    
    def set_api_key(self, provider, key):
        if provider not in PROVIDERS:
            print(f"{C.RED}Proveedor no valido. Usa: {', '.join(PROVIDERS.keys())}{C.R}")
            return
        PROVIDERS[provider]["api_key"] = key
        self.config.setdefault("api_keys", {})[provider] = key
        self.save_config()
        print(f"{C.GRN}API key configurada para {PROVIDERS[provider]['name']}{C.R}")
    
    def set_base_url(self, provider, url):
        if provider not in PROVIDERS:
            print(f"{C.RED}Proveedor no valido.{C.R}")
            return
        PROVIDERS[provider]["proxy_url"] = url
        self.config.setdefault("custom_base_urls", {})[provider] = url
        self.save_config()
        print(f"{C.GRN}URL de {PROVIDERS[provider]['name']} → {url}{C.R}")
    
    def _cuba_fix(self):
        """Soluciona problemas de acceso desde Cuba"""
        print(f"\n{C.CYN}{C.B}═══ Cuba Fix - Soluciones de acceso ═══{C.R}\n")
        
        print(f"{C.YLW}Desde Cuba, algunos proveedores estan bloqueados (403).{C.R}")
        print(f"Estas son las soluciones disponibles:\n")
        
        print(f"  {C.GRN}1. Usar OpenRouter (RECOMENDADO){C.R}")
        print(f"     OpenRouter funciona desde Cuba y tiene 356+ modelos")
        print(f"     Incluye modelos de NVIDIA, Meta, Google, etc.")
        print(f"     {C.D}Comando: /provider openrouter{C.R}\n")
        
        print(f"  {C.GRN}2. Usar Mistral AI{C.R}")
        print(f"     Mistral funciona desde Cuba con 68 modelos")
        print(f"     Excelente para codigo con Codestral/Devstral")
        print(f"     {C.D}Comando: /provider mistral{C.R}\n")
        
        print(f"  {C.GRN}3. Configurar proxy para NVIDIA/Grok{C.R}")
        print(f"     Necesitas un Cloudflare Worker o VPS como proxy")
        print(f"     {C.D}Comando: /setbaseurl nvidia https://proxy...{C.R}\n")
        
        # Preguntar si quiere cambiar a OpenRouter
        print(f"{C.YLW}¿Cambiar a OpenRouter ahora? (s/n): {C.R}", end="")
        try:
            choice = input().strip().lower()
            if choice in ("s", "si", "sí", "y", "yes"):
                self.set_provider("openrouter")
        except (EOFError, KeyboardInterrupt):
            print()
    
    def _lowram_mode(self):
        """Activa modo de bajo consumo de RAM"""
        print(f"\n{C.CYN}{C.B}═══ Modo Low-RAM ═══{C.R}\n")
        
        # Limitar modelos cacheados
        for pid in PROVIDERS:
            models = PROVIDERS[pid].get("models", [])
            rec = RECOMMENDED_MODELS.get(pid, [])
            if len(models) > 20:
                # Solo guardar recomendados + algunos mas
                keep = list(set(rec + models[:10]))
                PROVIDERS[pid]["models"] = keep
                self.config.setdefault("cached_models", {})[pid] = keep
        
        # Limitar historial a 20 mensajes
        if len(self.messages) > 20:
            self.messages = self.messages[-20:]
            print(f"  Historial recortado a 20 mensajes")
        
        # Max tokens menor
        self.max_tokens = 2048
        self.config["max_tokens"] = 2048
        
        # Guardar
        self.save_config()
        
        print(f"  {C.GRN}✓{C.R} Modelos cacheados limitados")
        print(f"  {C.GRN}✓{C.R} Max tokens: 2048")
        print(f"  {C.GRN}✓{C.R} Historial limitado a 20 mensajes")
        print(f"\n{C.GRN}Modo Low-RAM activado!{C.R}")
    
    def process_command(self, cmd_line):
        parts = cmd_line.strip().split(None, 1)
        cmd = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""
        
        if cmd in ("/quit", "/q", "/exit"):
            self.save_config()
            print(f"{C.CYN}Hasta pronto!{C.R}")
            sys.exit(0)
        
        elif cmd in ("/help", "/h", "/?"):
            self.show_help()
        
        elif cmd == "/provider":
            if arg:
                self.set_provider(arg)
            else:
                print(f"\n{C.CYN}Proveedores:{C.R}")
                for pid, pd in PROVIDERS.items():
                    hk = f"{C.GRN}✓{C.R}" if pd["api_key"] else f"{C.RED}✗{C.R}"
                    cur = f" {C.B}←{C.R}" if pid == self.provider else ""
                    print(f"  {hk} {C.WHT}{pid}{C.D} ({pd['name']}){cur}{C.R}")
                print(f"\n{C.D}Usa: /provider <nombre>{C.R}")
        
        elif cmd == "/model":
            self.set_model(arg if arg else None)
        
        elif cmd == "/models":
            models = PROVIDERS[self.provider].get("models", [])
            if not models:
                models = self.fetch_models()
            if models:
                rec = RECOMMENDED_MODELS.get(self.provider, [])
                print(f"\n{C.CYN}{C.B}{PROVIDERS[self.provider]['name']} ({len(models)} modelos):{C.R}\n")
                for m in models:
                    is_rec = m in rec
                    is_cur = m == self.model
                    pre = f"  {C.YLW}★{C.R}" if is_rec else "  "
                    suf = f" {C.GRN}←{C.R}" if is_cur else ""
                    print(f"{pre}{C.WHT}{m}{suf}{C.R}")
            else:
                print(f"{C.YLW}Sin modelos. Usa /fetchmodels{C.R}")
        
        elif cmd == "/fetchmodels":
            print(f"{C.CYN}Obteniendo modelos de {PROVIDERS[self.provider]['name']}...{C.R}")
            models = self.fetch_models()
            if models:
                print(f"{C.GRN}{len(models)} modelos encontrados{C.R}")
            else:
                print(f"{C.RED}Error. Verifica tu API key.{C.R}")
        
        elif cmd == "/providers":
            print(f"\n{C.CYN}{C.B}Proveedores:{C.R}\n")
            for pid, pd in PROVIDERS.items():
                hk = f"{C.GRN}✓{C.R}" if pd["api_key"] else f"{C.RED}✗{C.R}"
                mc = len(pd.get("models", []))
                cur = f" {C.B}← actual{C.R}" if pid == self.provider else ""
                print(f"  {hk} {C.WHT}{C.B}{pd['name']}{C.R} [{pid}]")
                print(f"     URL: {pd['base_url']}")
                print(f"     Modelos: {mc}{cur}")
        
        elif cmd == "/setkey":
            kp = arg.split(None, 1)
            if len(kp) < 2:
                print(f"{C.YLW}Usa: /setkey <proveedor> <api_key>{C.R}")
                return
            self.set_api_key(kp[0], kp[1])
        
        elif cmd == "/setbaseurl":
            up = arg.split(None, 1)
            if len(up) < 2:
                print(f"{C.YLW}Usa: /setbaseurl <proveedor> <url>{C.R}")
                return
            self.set_base_url(up[0], up[1])
        
        elif cmd == "/proxy":
            if arg.lower() in ("on", "true", "1", "si", "sí"):
                self.use_proxy = True
            elif arg.lower() in ("off", "false", "0", "no"):
                self.use_proxy = False
            else:
                self.use_proxy = not self.use_proxy
            self.save_config()
            s = f"{C.GRN}ON" if self.use_proxy else f"{C.RED}OFF"
            print(f"Proxy: {s}{C.R}")
        
        elif cmd == "/stream":
            if arg.lower() in ("on", "true", "1", "si", "sí"):
                self.streaming = True
            elif arg.lower() in ("off", "false", "0", "no"):
                self.streaming = False
            else:
                self.streaming = not self.streaming
            self.save_config()
            s = f"{C.GRN}ON" if self.streaming else f"{C.YLW}OFF"
            print(f"Streaming: {s}{C.R}")
        
        elif cmd == "/system":
            if arg:
                self.system_prompt = arg
                self.save_config()
                print(f"{C.GRN}System prompt actualizado{C.R}")
            else:
                print(f"\n{C.CYN}System prompt:{C.R}\n{self.system_prompt}\n")
        
        elif cmd == "/temp":
            if arg:
                try:
                    t = float(arg)
                    if 0.0 <= t <= 2.0:
                        self.temperature = t
                        self.save_config()
                        print(f"{C.GRN}Temperatura: {t}{C.R}")
                    else:
                        print(f"{C.RED}Rango: 0.0 - 2.0{C.R}")
                except ValueError:
                    print(f"{C.RED}Valor invalido{C.R}")
            else:
                print(f"Temperatura: {self.temperature}")
        
        elif cmd == "/maxtokens":
            if arg:
                try:
                    mt = int(arg)
                    self.max_tokens = mt
                    self.save_config()
                    print(f"{C.GRN}Max tokens: {mt}{C.R}")
                except ValueError:
                    print(f"{C.RED}Valor invalido{C.R}")
            else:
                print(f"Max tokens: {self.max_tokens}")
        
        elif cmd == "/save":
            name = arg or self.session_name or f"session_{time.strftime('%Y%m%d_%H%M%S')}"
            self.session_name = name
            self._save_session(name)
            print(f"{C.GRN}Sesion guardada: {name}{C.R}")
        
        elif cmd == "/load":
            if arg:
                self._load_session(arg)
            else:
                self.list_sessions()
        
        elif cmd == "/sessions":
            self.list_sessions()
        
        elif cmd == "/clear":
            self.messages = []
            print(f"{C.GRN}Historial limpiado{C.R}")
        
        elif cmd == "/status":
            self.show_status()
        
        elif cmd == "/export":
            self.export_chat(arg if arg else None)
        
        elif cmd == "/copy":
            if self.messages and self.messages[-1]["role"] == "assistant":
                try:
                    import subprocess
                    subprocess.run(["termux-clipboard-set"], input=self.messages[-1]["content"], text=True)
                    print(f"{C.GRN}Copiado al portapapeles{C.R}")
                except:
                    print(f"{C.YLW}termux-clipboard-set no disponible{C.R}")
            else:
                print(f"{C.YLW}No hay respuesta para copiar{C.R}")
        
        elif cmd == "/cubafix":
            self._cuba_fix()
        
        elif cmd == "/lowram":
            self._lowram_mode()
        
        else:
            print(f"{C.RED}Comando no reconocido: {cmd}. Usa /help{C.R}")

    # ========================================================
    # Loop principal
    # ========================================================
    def run(self):
        self._print_banner()
        
        if not self.config.get("initialized"):
            self._first_run_setup()
        
        # Cargar modelos si no estan en cache
        if not PROVIDERS[self.provider].get("models"):
            if self.get_api_key():
                print(f"{C.D}Cargando modelos...{C.R}")
                self.fetch_models()
        
        if not self.model and self.get_api_key():
            models = PROVIDERS[self.provider].get("models", [])
            rec = RECOMMENDED_MODELS.get(self.provider, [])
            if rec and rec[0] in models:
                self.model = rec[0]
            elif models:
                self.model = models[0]
            self.save_config()
        
        if self.model:
            print(f"{C.D}Activo: {C.B}{self.model}{C.D} en {PROVIDERS[self.provider]['name']}{C.R}")
        
        print(f"{C.D}Escribe /help para comandos{C.R}\n")
        
        while True:
            try:
                ps = self.provider[:3].upper()
                ms = self.model.split("/")[-1][:20] if self.model else "none"
                prompt = f"{C.BLU}{C.B}[{ps}:{ms}]>{C.R} "
                
                user_input = input(prompt).strip()
                
                if not user_input:
                    continue
                
                if user_input == "%%":
                    lines = []
                    print(f"{C.D}Multi-linea. %% para terminar:{C.R}")
                    while True:
                        try:
                            line = input("... ")
                            if line.strip() == "%%":
                                break
                            lines.append(line)
                        except EOFError:
                            break
                    user_input = "\n".join(lines)
                    if not user_input.strip():
                        continue
                
                if user_input.startswith("/"):
                    self.process_command(user_input)
                else:
                    self.chat(user_input)
                
            except KeyboardInterrupt:
                print(f"\n{C.YLW}/quit para salir{C.R}")
            except EOFError:
                print(f"\n{C.CYN}Hasta pronto!{C.R}")
                self.save_config()
                break
    
    def _print_banner(self):
        print(f"""{C.CYN}{C.B}
╔══════════════════════════════════════════════════╗
║                                                  ║
║    ████████╗███████╗██╗  ██╗██╗   ██╗███████╗    ║
║    ╚══██╔══╝██╔════╝██║ ██╔╝██║   ██║██╔════╝    ║
║       ██║   █████╗  █████╔╝ ██║   ██║███████╗    ║
║       ██║   ██╔══╝  ██╔═██╗ ██║   ██║╚════██║    ║
║       ██║   ███████╗██║  ██╗╚██████╔╝███████║    ║
║       ╚═╝   ╚══════╝╚═╝  ╚═╝ ╚═════╝ ╚══════╝    ║
║                                                  ║
║          AI Agent for Termux v1.0.0               ║
║   Multi-Provider | Cuba Proxy | Code AI          ║
╚══════════════════════════════════════════════════╝{C.R}
""")
    
    def _first_run_setup(self):
        print(f"{C.YLW}{C.B}Bienvenido a TermuxAI!{C.R}")
        print(f"{C.YLW}Configuracion inicial...{C.R}\n")
        
        # Intentar cargar keys desde archivo externo
        keys_file = Path(__file__).parent / "api_keys.json"
        if not keys_file.exists():
            keys_file = CONFIG_DIR / "api_keys.json"
        
        default_keys = {}
        if keys_file.exists():
            try:
                with open(keys_file) as f:
                    default_keys = json.load(f)
            except:
                pass
        
        # Si no hay keys preconfiguradas, pedir al usuario
        if not default_keys:
            print("Configura tus API keys (Enter para saltar):\n")
            for pid, pdata in PROVIDERS.items():
                key = input(f"  {C.CYN}{pdata['name']}{C.R} API key: ").strip()
                if key:
                    default_keys[pid] = key
            print()
        
        for provider, key in default_keys.items():
            if provider in PROVIDERS and key:
                PROVIDERS[provider]["api_key"] = key
                self.config.setdefault("api_keys", {})[provider] = key
                print(f"  {C.GRN}✓{C.R} {PROVIDERS[provider]['name']}")
        
        self.provider = "openrouter"
        self.config["initialized"] = True
        self.config["use_proxy"] = True
        self.config["streaming"] = True
        self.config["temperature"] = 0.7
        self.config["max_tokens"] = 4096
        self.save_config()
        
        print(f"\n{C.GRN}Configuracion completada!{C.R}\n")


# ============================================================
# Punto de entrada
# ============================================================
def main():
    try:
        readline.set_completer_delims(" \t\n;")
        readline.parse_and_bind("tab: complete")
    except:
        pass
    
    agent = TermuxAI()
    agent.run()


if __name__ == "__main__":
    main()
