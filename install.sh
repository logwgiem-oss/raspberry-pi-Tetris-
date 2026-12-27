#!/bin/bash

APP_DIR="$HOME/pi-touch-tetris"

# 1. Install Pygame only if it isn't already installed
if ! python3 -c "import pygame" &> /dev/null; then
    echo "Installing Pygame..."
    sudo apt update && sudo apt install -y python3-pygame
else
    echo "Pygame is already installed!"
fi

# 2. Generate the custom app icon right away
python3 -c "
import pygame
pygame.init()
surf = pygame.Surface((64, 64))
surf.fill((22, 26, 36))
for bx, by in [(24, 14), (8, 30), (24, 30), (40, 30)]:
    pygame.draw.rect(surf, (170, 30, 250), (bx, by, 15, 15))
    pygame.draw.rect(surf, (220, 140, 255), (bx, by, 15, 15), 1)
pygame.image.save(surf, '$APP_DIR/icon.png')
"

# 3. Add Pi Tetris to Raspberry Pi OS Menu > Games
mkdir -p ~/.local/share/applications
cat << EOF > ~/.local/share/applications/pi-tetris.desktop
[Desktop Entry]
Version=1.0
Name=Pi Tetris
Comment=Touchscreen Tetris Game
Exec=python3 $APP_DIR/tetris_landscape.py
Icon=$APP_DIR/icon.png
Terminal=false
Type=Application
Categories=Game;
EOF

chmod +x ~/.local/share/applications/pi-tetris.desktop
echo "Installed! Open Menu > Games > Pi Tetris to play."
