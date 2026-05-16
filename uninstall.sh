#!/usr/bin/env bash
# ============================================================
# TermuxAI - Script de desinstalacion
# ============================================================

echo "¿Estas seguro de que quieres desinstalar TermuxAI? (s/N)"
read -r confirm

if [ "$confirm" != "s" ] && [ "$confirm" != "S" ] && [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
    echo "Desinstalacion cancelada."
    exit 0
fi

# Eliminar archivos de instalacion
rm -rf "$HOME/termux-ai" 2>/dev/null
rm -f "$HOME/bin/tai" 2>/dev/null

# Eliminar configuracion
echo "¿Eliminar tambien la configuracion y sesiones guardadas? (s/N)"
read -r del_config
if [ "$del_config" = "s" ] || [ "$del_config" = "S" ] || [ "$del_config" = "y" ] || [ "$del_config" = "Y" ]; then
    rm -rf "$HOME/.termux-ai" 2>/dev/null
    echo "Configuracion eliminada."
fi

# Limpiar .bashrc
sed -i '/# TermuxAI/d' "$HOME/.bashrc" 2>/dev/null
sed -i '/alias tai=/d' "$HOME/.bashrc" 2>/dev/null
sed -i '/termux-ai\/termux_ai.py/d' "$HOME/.bashrc" 2>/dev/null

echo "TermuxAI desinstalado exitosamente."
