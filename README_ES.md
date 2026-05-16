# 🤖 TermuxAI - Agente de IA para Termux

<div align="center">

**Agente de IA Multi-Proveedor con Soporte de Proxy para Cuba**

[![Python 3.8+](https://img.shields.io/badge/Python-3.8%2B-blue)](https://python.org)
[![Termux](https://img.shields.io/badge/Termux-Soportado-green)](https://termux.dev)
[![Licencia: MIT](https://img.shields.io/badge/Licencia-MIT-yellow.svg)](LICENSE)

</div>

## ✨ Características

- 🧠 **Chat Multi-Proveedor** — NVIDIA NIM, OpenRouter, Grok (xAI), Mistral AI
- 🔄 **Cambio Fácil de Modelo** — Navega y selecciona modelos de cualquier proveedor
- 🌐 **Soporte de Proxy para Cuba** — URLs base configurables para regiones con restricciones
- 💬 **Respuestas en Streaming** — Streaming de tokens en tiempo real
- 📝 **Optimizado para Código** — Prompts del sistema optimizados para asistencia de programación
- 💾 **Gestión de Sesiones** — Guarda y carga sesiones de chat
- 📤 **Exportar Chat** — Exporta conversaciones a Markdown
- 🎨 **Interfaz Terminal Bonita** — Salida coloreada con soporte ANSI
- 📦 **Cero Dependencias** — Python puro, usa solo la librería estándar
- 📱 **Optimizado para Termux** — Diseñado para el entorno Android/Termux

## 📋 Requisitos

- **Python 3.8+** (incluido en Termux)
- **Termux** (Android) o cualquier terminal Linux
- **API Key** para al menos un proveedor

## 🚀 Instalación Rápida (Termux)

### Instalación en una línea:

```bash
pkg update && pkg install -y python git && git clone https://github.com/iroennys-admin/termux-ai-agent.git ~/termux-ai-agent && cd ~/termux-ai-agent && bash install.sh
```

### Instalación manual:

```bash
# 1. Instalar dependencias
pkg update && pkg install -y python git

# 2. Clonar el repositorio
git clone https://github.com/iroennys-admin/termux-ai-agent.git
cd termux-ai-agent

# 3. Ejecutar el instalador
bash install.sh

# 4. Iniciar TermuxAI
tai
```

### Sin clonar (descarga directa):

```bash
# Descargar solo el script principal
mkdir -p ~/termux-ai
curl -sL https://raw.githubusercontent.com/iroennys-admin/termux-ai-agent/main/termux_ai.py -o ~/termux-ai/termux_ai.py
python3 ~/termux-ai/termux_ai.py
```

## 🎮 Uso

### Iniciar TermuxAI:

```bash
tai
# o
python3 ~/termux-ai/termux_ai.py
```

### Chat Básico:

Simplemente escribe tu mensaje y presiona Enter:

```
[OPE:deepseek-v4-flash]> ¿Cómo leo un archivo en Python?
```

### Entrada Multilínea:

Escribe `%%` para entrar en modo multilínea, luego `%%` de nuevo para enviar:

```
[OPE:deepseek-v4-flash]> %%
... def hola():
...     print("Hola Mundo")
... %%
```

## ⌨️ Comandos

### Gestión de Proveedores y Modelos

| Comando | Descripción |
|---------|-------------|
| `/provider [nombre]` | Cambiar proveedor (nvidia, openrouter, grok, mistral) |
| `/model [nombre]` | Seleccionar modelo interactivamente o por nombre |
| `/models` | Listar modelos disponibles del proveedor actual |
| `/fetchmodels` | Actualizar lista de modelos desde la API |
| `/providers` | Mostrar todos los proveedores y su estado |

### Configuración

| Comando | Descripción |
|---------|-------------|
| `/setkey <prov> <key>` | Configurar API key para un proveedor |
| `/setbaseurl <prov> <url>` | Configurar URL base personalizada (proxy) |
| `/proxy [on\|off]` | Activar/desactivar modo proxy |
| `/stream [on\|off]` | Activar/desactivar respuestas en streaming |
| `/system [prompt]` | Ver o cambiar el prompt del sistema |
| `/temp [0.0-2.0]` | Cambiar temperatura |

### Sesiones

| Comando | Descripción |
|---------|-------------|
| `/save [nombre]` | Guardar sesión actual |
| `/load [nombre]` | Cargar una sesión guardada |
| `/sessions` | Listar sesiones guardadas |
| `/clear` | Limpiar historial de chat |

### Utilidades

| Comando | Descripción |
|---------|-------------|
| `/status` | Mostrar configuración actual |
| `/export [archivo]` | Exportar chat a Markdown |
| `/copy` | Copiar última respuesta al portapapeles (Termux) |
| `/help` | Mostrar ayuda |
| `/quit` | Salir de TermuxAI |

## 🌐 Configuración de Proxy para Cuba

Si estás en Cuba u otra región con acceso restringido a internet, puedes configurar URLs base personalizadas:

### Método 1: URLs de Proxy Personalizadas

```bash
# Dentro de TermuxAI, usa /setbaseurl para configurar un proxy
/setbaseurl openrouter https://tu-proxy.workers.dev/api/v1
/setbaseurl nvidia https://tu-proxy.workers.dev/nvidia/v1
/setbaseurl grok https://tu-proxy.workers.dev/xai/v1
/setbaseurl mistral https://tu-proxy.workers.dev/mistral/v1
```

### Método 2: Cloudflare Workers como Proxy

Crea un Cloudflare Worker que proxiee las peticiones API:

```javascript
// Cloudflare Worker: api-proxy
export default {
  async fetch(request) {
    const url = new URL(request.url);
    const path = url.pathname;
    
    let targetUrl;
    if (path.startsWith('/openrouter')) {
      targetUrl = 'https://openrouter.ai/api/v1' + path.replace('/openrouter', '');
    } else if (path.startsWith('/nvidia')) {
      targetUrl = 'https://integrate.api.nvidia.com/v1' + path.replace('/nvidia', '');
    } else if (path.startsWith('/xai')) {
      targetUrl = 'https://api.x.ai/v1' + path.replace('/xai', '');
    } else if (path.startsWith('/mistral')) {
      targetUrl = 'https://api.mistral.ai/v1' + path.replace('/mistral', '');
    } else {
      return new Response('Proveedor desconocido', { status: 400 });
    }
    
    const newRequest = new Request(targetUrl + url.search, {
      method: request.method,
      headers: request.headers,
      body: request.body,
    });
    
    return fetch(newRequest);
  }
}
```

### Método 3: Túnel SSH

```bash
# En un VPS con acceso sin restricciones
ssh -D 8080 user@ip-de-tu-vps

# En Termux, establece las variables de entorno
export https_proxy=socks5://127.0.0.1:8080
tai
```

## 🔑 Proveedores de API

### NVIDIA NIM
- **URL Base**: `https://integrate.api.nvidia.com/v1`
- **Obtener API Key**: https://build.nvidia.com/
- **Modelos Populares**: Llama 3.3 70B, Llama 4 Maverick, DeepSeek V4, Qwen3 Coder 480B
- **Total de Modelos**: 128+

### OpenRouter
- **URL Base**: `https://openrouter.ai/api/v1`
- **Obtener API Key**: https://openrouter.ai/keys
- **Modelos Populares**: DeepSeek V4 Flash (¡gratis!), Claude Sonnet, GPT-5.5 Pro, Gemini Flash
- **Total de Modelos**: 356+
- **Nota**: Tiene modelos gratuitos disponibles (marcados con `:free`)

### Grok (xAI)
- **URL Base**: `https://api.x.ai/v1`
- **Obtener API Key**: https://console.x.ai/
- **Modelos Populares**: Grok 3, Grok 3 Mini, Grok 4.3

### Mistral AI
- **URL Base**: `https://api.mistral.ai/v1`
- **Obtener API Key**: https://console.mistral.ai/
- **Modelos Populares**: Codestral, Devstral, Mistral Large, Magistral Medium
- **Total de Modelos**: 70+

## 📁 Estructura de Archivos

```
~/.termux-ai/
├── config.json          # Configuración y API keys
├── chat_history.json    # Historial de chat
└── sessions/            # Sesiones guardadas
    ├── codigo.json
    └── debug.json

~/termux-ai/
├── termux_ai.py         # Script principal del agente
├── install.sh           # Script de instalación
├── uninstall.sh         # Script de desinstalación
└── README.md            # Este archivo
```

## 🔧 Configuración Avanzada

### Prompt del Sistema Personalizado

```
/system Eres un desarrollador Python experto. Siempre proporciona type hints y docstrings.
```

### Control de Temperatura

- **0.0** — Respuestas deterministas y precisas
- **0.7** — Equilibrado (por defecto)
- **1.5** — Respuestas creativas y variadas

```
/temp 0.3
```

### Ubicación del Archivo de Configuración

`~/.termux-ai/config.json`

```json
{
  "api_keys": {
    "nvidia": "nvapi-...",
    "openrouter": "sk-or-...",
    "grok": "gsk_...",
    "mistral": "..."
  },
  "current_provider": "openrouter",
  "current_model": "deepseek/deepseek-v4-flash:free",
  "temperature": 0.7,
  "streaming": true,
  "use_proxy": true,
  "system_prompt": "..."
}
```

## 🛡️ Notas de Seguridad

- Las API keys se almacenan localmente en `~/.termux-ai/config.json`
- **Nunca compartas tu archivo config.json**
- Rota tus API keys si han sido expuestas
- Usa `unset HISTFILE` antes de ingresar comandos sensibles en bash
- El script no envía datos a terceros, solo a los proveedores de API seleccionados

## ❓ Preguntas Frecuentes

### ¿Puedo usar TermuxAI sin internet?
No, necesitas conexión a internet para comunicarte con los proveedores de API.

### ¿Es gratuito?
TermuxAI es gratuito. Sin embargo, los proveedores de API pueden cobrar por el uso. OpenRouter ofrece algunos modelos gratuitos (marcados con `:free`).

### ¿Funciona fuera de Termux?
Sí, funciona en cualquier sistema con Python 3.8+ (Linux, macOS, WSL).

### ¿Cómo cambio el idioma de las respuestas?
El agente responde en el idioma en que le escribas. Si escribes en español, responderá en español.

## 🤝 Contribuir

1. Haz fork del repositorio
2. Crea tu rama de funcionalidad (`git checkout -b feature/nueva-funcionalidad`)
3. Haz commit de tus cambios (`git commit -m 'Agregar nueva funcionalidad'`)
4. Push a la rama (`git push origin feature/nueva-funcionalidad`)
5. Abre un Pull Request

## 📄 Licencia

Licencia MIT — Ver [LICENSE](LICENSE) para más detalles.

---

<div align="center">
Hecho con ❤️ para la comunidad de Termux
</div>
