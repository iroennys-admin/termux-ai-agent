#!/usr/bin/env bash
# ============================================================
# TermuxAI - Script de instalacion para Termux
# ============================================================

set -e

# Colores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
BOLD='\033[1m'
DIM='\033[2m'
RESET='\033[0m'

echo -e "${CYAN}${BOLD}"
echo "╔══════════════════════════════════════════════════╗"
echo "║         TermuxAI - Instalador para Termux        ║"
echo "║     Multi-Provider AI Agent • Cuba Proxy         ║"
echo "╚══════════════════════════════════════════════════╝"
echo -e "${RESET}"

# Verificar que estamos en Termux o Linux
if ! command -v pkg &> /dev/null && ! command -v apt &> /dev/null; then
    echo -e "${RED}Este script esta disenado para Termux o Debian/Ubuntu.${RESET}"
    echo -e "${YELLOW}En otros sistemas, instala Python 3.8+ y ejecuta manualmente.${RESET}"
    exit 1
fi

# Funcion para instalar paquetes
install_package() {
    if command -v pkg &> /dev/null; then
        pkg install -y "$1" 2>/dev/null || echo -e "${YELLOW}No se pudo instalar $1 con pkg${RESET}"
    elif command -v apt &> /dev/null; then
        apt install -y "$1" 2>/dev/null || echo -e "${YELLOW}No se pudo instalar $1 con apt${RESET}"
    fi
}

# Paso 1: Actualizar paquetes
echo -e "${CYAN}[1/7] Actualizando paquetes...${RESET}"
if command -v pkg &> /dev/null; then
    pkg update -y 2>/dev/null || true
    pkg upgrade -y 2>/dev/null || true
fi

# Paso 2: Instalar Python
echo -e "${CYAN}[2/7] Instalando Python...${RESET}"
if ! command -v python3 &> /dev/null; then
    install_package python
fi

# Verificar version de Python
PYTHON_VERSION=$(python3 --version 2>&1 | grep -oP '\d+\.\d+')
echo -e "${GREEN}Python version: ${PYTHON_VERSION}${RESET}"

# Paso 3: Instalar dependencias del sistema
echo -e "${CYAN}[3/7] Instalando dependencias del sistema...${RESET}"
if command -v pkg &> /dev/null; then
    pkg install -y python-pip readline termux-api clang 2>/dev/null || true
fi

# Paso 4: Instalar dependencias de Python
echo -e "${CYAN}[4/7] Instalando dependencias de Python...${RESET}"
# TermuxAI no requiere dependencias externas! Solo usa la libreria estandar
# Pero instalamos algunas opcionales para mejorar la experiencia
pip3 install --upgrade pip 2>/dev/null || true

# Dependencias opcionales
for pkg_name in "rich" "prompt_toolkit"; do
    pip3 install "$pkg_name" 2>/dev/null && echo -e "${GREEN}  ✓ $pkg_name instalado${RESET}" || echo -e "${DIM}  ~ $pkg_name no disponible (opcional)${RESET}"
done

# Paso 5: Crear directorio de instalacion
echo -e "${CYAN}[5/7] Creando directorio de instalacion...${RESET}"
INSTALL_DIR="$HOME/termux-ai"
mkdir -p "$INSTALL_DIR"
mkdir -p "$HOME/.termux-ai"

# Paso 6: Copiar archivos
echo -e "${CYAN}[6/7] Copiando archivos...${RESET}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Copiar archivos del proyecto
cp -f "$SCRIPT_DIR/termux_ai.py" "$INSTALL_DIR/" 2>/dev/null || true
cp -f "$SCRIPT_DIR/README.md" "$INSTALL_DIR/" 2>/dev/null || true
cp -f "$SCRIPT_DIR/README_ES.md" "$INSTALL_DIR/" 2>/dev/null || true

# Si los archivos no existen en SCRIPT_DIR, buscar en directorio actual
if [ ! -f "$INSTALL_DIR/termux_ai.py" ]; then
    cp -f "$(pwd)/termux_ai.py" "$INSTALL_DIR/" 2>/dev/null || true
fi

# Crear enlace simbolico
echo -e "${CYAN}[7/7] Creando comando 'tai'...${RESET}"
BIN_DIR="$HOME/bin"
mkdir -p "$BIN_DIR"

# Crear wrapper script
cat > "$BIN_DIR/tai" << 'WRAPPER'
#!/usr/bin/env bash
# TermuxAI wrapper
python3 "$HOME/termux-ai/termux_ai.py" "$@"
WRAPPER
chmod +x "$BIN_DIR/tai"

# Agregar bin al PATH si no esta
if ! echo "$PATH" | grep -q "$HOME/bin"; then
    echo "" >> "$HOME/.bashrc"
    echo "# TermuxAI" >> "$HOME/.bashrc"
    echo 'export PATH="$HOME/bin:$PATH"' >> "$HOME/.bashrc"
    export PATH="$HOME/bin:$PATH"
fi

# Tambien crear alias
if ! grep -q "alias tai=" "$HOME/.bashrc" 2>/dev/null; then
    echo 'alias tai="python3 $HOME/termux-ai/termux_ai.py"' >> "$HOME/.bashrc"
fi

# Verificar instalacion
echo ""
echo -e "${GREEN}${BOLD}═══════════════════════════════════════════════════${RESET}"
echo -e "${GREEN}${BOLD}  ✓ TermuxAI instalado exitosamente!${RESET}"
echo -e "${GREEN}${BOLD}═══════════════════════════════════════════════════${RESET}"
echo ""
echo -e "  ${CYAN}Ubicacion:${RESET}    $INSTALL_DIR"
echo -e "  ${CYAN}Comando:${RESET}      tai"
echo -e "  ${CYAN}Config:${RESET}       $HOME/.termux-ai/"
echo ""
echo -e "  ${YELLOW}Para empezar, ejecuta:${RESET}"
echo -e "  ${BOLD}  tai${RESET}"
echo ""
echo -e "  ${DIM}Recarga tu shell con: source ~/.bashrc${RESET}"
echo -e "  ${DIM}O abre una nueva terminal${RESET}"
echo ""
